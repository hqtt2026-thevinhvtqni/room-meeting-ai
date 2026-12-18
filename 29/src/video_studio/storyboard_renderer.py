"""Slice 05B-3 renderer for real, locally bound storyboard assets.

This entrypoint is intentionally separate from the legacy fixture renderer.
It performs a pre-render asset integrity gate, renders one normalized clip per
shot, validates stream compatibility, then concatenates only compatible clips.
No provider, Core, MCP, network, or paid-generation calls are made here.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import Any

from .image_motion import ImageMotionPreflightError, render_image_motion
from .process_runner import COMMAND_TIMEOUT_SECONDS, CommandTimeoutError, run_command
from .models import JobState, VideoProject
from .storyboard import BoundShot, BoundStoryboard, StoryboardError, verify_bound_assets

AUDIO_SAMPLE_RATE = 48_000
AUDIO_CHANNELS = 2
AUDIO_LAYOUT = "stereo"
AAC_PACKET_SECONDS = 1024 / AUDIO_SAMPLE_RATE


class StoryboardRenderError(RuntimeError):
    """Stable fail-closed error for storyboard rendering."""


def _sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _run(
    args: list[str], *, timeout_seconds: float = COMMAND_TIMEOUT_SECONDS
) -> subprocess.CompletedProcess[str]:
    try:
        proc = run_command(args, timeout_seconds=timeout_seconds)
    except CommandTimeoutError as exc:
        detail = (exc.stderr_text or exc.stdout_text or "no process output")[-1200:]
        raise StoryboardRenderError(
            f"subprocess_timeout timeout_seconds={exc.timeout_seconds:g} "
            f"command={exc.args_command!r}: {detail}"
        ) from exc
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "no process output")[-1200:]
        raise StoryboardRenderError(
            f"command_failed exit_code={proc.returncode}: {detail}"
        )
    return proc


def _probe(ffprobe: str, path: Path) -> dict[str, Any]:
    proc = _run([
        ffprobe, "-v", "error", "-count_frames", "-show_entries",
        "format=duration:stream=index,codec_type,codec_name,width,height,"
        "avg_frame_rate,sample_aspect_ratio,pix_fmt,nb_read_frames,"
        "sample_rate,channels,channel_layout,duration",
        "-of", "json", str(path),
    ])
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise StoryboardRenderError("ffprobe_invalid_json") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("streams"), list):
        raise StoryboardRenderError("ffprobe_missing_stream_metadata")
    return payload


def _fraction(value: Any) -> float | None:
    if not isinstance(value, str) or "/" not in value:
        return None
    try:
        numerator, denominator = value.split("/", 1)
        denominator_value = float(denominator)
        if denominator_value == 0:
            return None
        return float(numerator) / denominator_value
    except (TypeError, ValueError):
        return None


def _stream_signature(metadata: dict[str, Any], *, audio_required: bool) -> tuple:
    streams = metadata["streams"]
    video = [s for s in streams if s.get("codec_type") == "video"]
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    if len(video) != 1:
        raise StoryboardRenderError(
            f"concat_preflight_video_stream_count actual={len(video)} expected=1"
        )
    v = video[0]
    fps = _fraction(v.get("avg_frame_rate"))
    if (
        v.get("codec_name") != "h264"
        or v.get("sample_aspect_ratio") != "1:1"
        or v.get("pix_fmt") != "yuv420p"
        or fps is None
    ):
        raise StoryboardRenderError(
            "concat_preflight_video_parameters_invalid "
            f"actual={{'codec':{v.get('codec_name')!r},'sar':{v.get('sample_aspect_ratio')!r},"
            f"'pix_fmt':{v.get('pix_fmt')!r},'fps':{v.get('avg_frame_rate')!r}}}"
        )
    audio_signature: tuple | None = None
    if audio_required:
        if len(audio) != 1:
            raise StoryboardRenderError(
                f"concat_preflight_audio_stream_count actual={len(audio)} expected=1"
            )
        a = audio[0]
        if (
            a.get("codec_name") != "aac"
            or str(a.get("sample_rate")) != str(AUDIO_SAMPLE_RATE)
            or a.get("channels") != AUDIO_CHANNELS
            or a.get("channel_layout") != AUDIO_LAYOUT
        ):
            raise StoryboardRenderError(
                "concat_preflight_audio_parameters_invalid "
                f"actual={{'codec':{a.get('codec_name')!r},'sample_rate':{a.get('sample_rate')!r},"
                f"'channels':{a.get('channels')!r},'layout':{a.get('channel_layout')!r}}}"
            )
        audio_signature = (
            a.get("codec_name"), str(a.get("sample_rate")),
            a.get("channels"), a.get("channel_layout"),
        )
    elif audio:
        # Audio is optional in this mode, but any present audio stream must be
        # structurally readable and consistent across all shots.
        if len(audio) != 1:
            raise StoryboardRenderError(
                f"concat_preflight_optional_audio_stream_count actual={len(audio)} expected=0_or_1"
            )
        a = audio[0]
        audio_signature = (
            a.get("codec_name"), str(a.get("sample_rate")),
            a.get("channels"), a.get("channel_layout"),
        )
    return (
        v.get("codec_name"), v.get("width"), v.get("height"),
        v.get("sample_aspect_ratio"), v.get("pix_fmt"), round(fps, 8),
        audio_signature,
    )


def _audio_input_and_filter(shot: BoundShot, duration: float) -> tuple[list[str], str]:
    if shot.audio_asset is None:
        args = [
            "-f", "lavfi", "-t", f"{duration:.9f}",
            "-i", f"anullsrc=r={AUDIO_SAMPLE_RATE}:cl={AUDIO_LAYOUT}",
        ]
    else:
        args = ["-i", shot.audio_asset.path]
    # Pad short supplied tracks with silence and trim long tracks. This gives
    # every shot its own AAC stream and prevents unbounded anullsrc input.
    filt = (
        f"[1:a:0]aresample={AUDIO_SAMPLE_RATE},"
        f"aformat=sample_fmts=fltp:channel_layouts={AUDIO_LAYOUT},"
        f"apad,atrim=duration={duration:.9f}[shot_audio]"
    )
    return args, filt


def _render_one_shot(
    ffmpeg: str,
    ffprobe: str,
    storyboard: BoundStoryboard,
    shot: BoundShot,
    work_dir: Path,
) -> tuple[Path, dict[str, Any]]:
    duration = shot.effective_duration_seconds
    silent_or_source_audio, audio_filter = _audio_input_and_filter(shot, duration)
    # shot_id is user-controlled manifest data; never use it as a filesystem path.
    shot_key = hashlib.sha256(shot.shot_id.encode("utf-8")).hexdigest()[:16]
    clip = work_dir / f"shot-{shot_key}.mp4"
    video_only = work_dir / f"shot-{shot_key}.video-only.mp4"

    if shot.primary_asset.asset_type == "image":
        render_image_motion(
            shot.primary_asset.path, video_only,
            width=storyboard.width, height=storyboard.height,
            fps=storyboard.fps, num_frames=shot.num_frames,
            camera_motion=shot.camera_motion,
        )
        video_input = ["-i", str(video_only)]
        video_filter = None
    elif shot.primary_asset.asset_type == "video":
        video_input = ["-i", shot.primary_asset.path]
        video_filter = (
            f"fps={storyboard.fps},"
            f"scale={storyboard.width}:{storyboard.height}:force_original_aspect_ratio=increase,"
            f"crop={storyboard.width}:{storyboard.height},setsar=1,format=yuv420p"
        )
    else:
        raise StoryboardRenderError(
            f"unsupported_primary_asset_type shot={shot.shot_id} type={shot.primary_asset.asset_type}"
        )

    # Image adapter already produces exact H.264 frames; copy its video stream
    # while adding per-shot AAC. Video assets are normalized/re-encoded here.
    cmd = [ffmpeg, "-y", *video_input, *silent_or_source_audio]
    if video_filter:
        cmd += ["-vf", video_filter]
    cmd += [
        "-map", "0:v:0", "-map", "[shot_audio]",
        "-filter_complex", audio_filter,
        "-frames:v", str(shot.num_frames),
        "-t", f"{duration:.9f}",
        "-c:v", "copy" if video_filter is None else "libx264",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-ar", str(AUDIO_SAMPLE_RATE), "-ac", str(AUDIO_CHANNELS),
        "-movflags", "+faststart", str(clip),
    ] if storyboard.audio_required else [
        "-map", "0:v:0",
        "-frames:v", str(shot.num_frames),
        "-t", f"{duration:.9f}",
        "-c:v", "copy" if video_filter is None else "libx264",
        "-pix_fmt", "yuv420p",
        "-an", "-movflags", "+faststart", str(clip),
    ]
    # In audio-disabled mode, do not even construct an audio input or filter.
    if not storyboard.audio_required:
        cmd = [ffmpeg, "-y", *video_input]
        if video_filter:
            cmd += ["-vf", video_filter]
        cmd += [
            "-map", "0:v:0", "-frames:v", str(shot.num_frames),
            "-t", f"{duration:.9f}",
            "-c:v", "copy" if video_filter is None else "libx264",
            "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", str(clip),
        ]
    _run(cmd)
    if not clip.is_file() or clip.stat().st_size == 0:
        raise StoryboardRenderError(f"shot_output_missing shot={shot.shot_id}")
    metadata = _probe(ffprobe, clip)
    streams = metadata["streams"]
    videos = [s for s in streams if s.get("codec_type") == "video"]
    audios = [s for s in streams if s.get("codec_type") == "audio"]
    if len(videos) != 1:
        raise StoryboardRenderError(
            f"shot_video_stream_invalid shot={shot.shot_id} actual={len(videos)} expected=1"
        )
    video = videos[0]
    actual_fps = _fraction(video.get("avg_frame_rate"))
    try:
        actual_frames = int(video.get("nb_read_frames"))
    except (TypeError, ValueError):
        actual_frames = None
    expected_video = {
        "codec": "h264", "width": storyboard.width, "height": storyboard.height,
        "sar": "1:1", "pix_fmt": "yuv420p", "fps": float(storyboard.fps),
        "frames": shot.num_frames,
    }
    actual_video = {
        "codec": video.get("codec_name"), "width": video.get("width"),
        "height": video.get("height"), "sar": video.get("sample_aspect_ratio"),
        "pix_fmt": video.get("pix_fmt"), "fps": actual_fps, "frames": actual_frames,
    }
    for key, expected in expected_video.items():
        actual = actual_video[key]
        if actual is None or (
            abs(actual - expected) > 1e-8 if isinstance(expected, float) else actual != expected
        ):
            raise StoryboardRenderError(
                f"shot_video_contract_mismatch shot={shot.shot_id} field={key} "
                f"actual={actual!r} expected={expected!r}"
            )
    if storyboard.audio_required:
        if len(audios) != 1:
            raise StoryboardRenderError(
                f"shot_required_audio_missing shot={shot.shot_id} actual={len(audios)} expected=1"
            )
        audio = audios[0]
        audio_duration = audio.get("duration")
        try:
            audio_duration_value = float(audio_duration)
        except (TypeError, ValueError):
            audio_duration_value = None
        if (
            audio.get("codec_name") != "aac"
            or str(audio.get("sample_rate")) != str(AUDIO_SAMPLE_RATE)
            or audio.get("channels") != AUDIO_CHANNELS
            or audio.get("channel_layout") != AUDIO_LAYOUT
            or audio_duration_value is None
            or abs(audio_duration_value - duration) > AAC_PACKET_SECONDS + 0.001
        ):
            raise StoryboardRenderError(
                f"shot_audio_contract_mismatch shot={shot.shot_id} "
                f"actual={{'codec':{audio.get('codec_name')!r},'sample_rate':{audio.get('sample_rate')!r},"
                f"'channels':{audio.get('channels')!r},'layout':{audio.get('channel_layout')!r},"
                f"'duration':{audio_duration_value!r}}} expected={{'codec':'aac',"
                f"'sample_rate':{AUDIO_SAMPLE_RATE},'channels':2,'layout':'stereo',"
                f"'duration':{duration:.9f} +/- {AAC_PACKET_SECONDS:.9f}}}"
            )
    elif audios:
        raise StoryboardRenderError(
            f"shot_audio_present_when_disabled shot={shot.shot_id} actual={len(audios)} expected=0"
        )
    return clip, metadata


def render_storyboard(
    project: VideoProject,
    storyboard: BoundStoryboard,
    output_dir: str | Path,
) -> Path:
    """Render one isolated run; retain only a successful final MP4."""
    run_id = uuid.uuid4().hex
    destination = Path(output_dir)
    final = destination / f"render-{run_id}.mp4"
    # A failed new run must never leave a prior run's artifact pointer eligible
    # for QC or export. The previous file, if any, is not deleted.
    project.artifacts.pop("final_video", None)

    try:
        # This integrity check is deliberately the first filesystem/tool action.
        verify_bound_assets(storyboard)
    except Exception as exc:
        project.state = JobState.FAILED
        project.evidence.append({
            "event": "render_failed",
            "stage": "asset_integrity_preflight",
            "run_id": run_id,
            "output_dir": str(destination),
            "temp_policy": "cleanup_on_exit; incomplete_outputs_removed",
            "criterion": "asset_integrity",
            "reason": "bound_asset_missing_or_hash_mismatch",
            "actual": str(exc),
            "expected": "all_bound_assets_exist_and_match_sha256",
        })
        raise StoryboardRenderError(f"asset_integrity_preflight_failed: {exc}") from exc

    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        project.state = JobState.BLOCKED
        project.evidence.append({
            "event": "render_blocked",
            "stage": "tool_preflight",
            "run_id": run_id,
            "output_dir": str(destination),
            "temp_policy": "cleanup_on_exit; incomplete_outputs_removed",
            "reason": "ffmpeg_or_ffprobe_unavailable",
            "actual": {"ffmpeg": ffmpeg, "ffprobe": ffprobe},
            "expected": "both_ffmpeg_and_ffprobe_available",
        })
        raise StoryboardRenderError("ffmpeg and ffprobe are required")

    project.state = JobState.RENDERING
    signatures: list[tuple] = []
    clip_names: list[str] = []
    try:
        destination.mkdir(parents=True, exist_ok=True)
        # TemporaryDirectory is unique per invocation and removed on both
        # success and failure. No shot_id or project_id is used as a path.
        with tempfile.TemporaryDirectory(prefix=".work29-", dir=destination) as temporary:
            work_dir = Path(temporary)
            for shot in storyboard.shots:
                clip, metadata = _render_one_shot(
                    ffmpeg, ffprobe, storyboard, shot, work_dir
                )
                signature = _stream_signature(
                    metadata, audio_required=storyboard.audio_required
                )
                if signatures and signature != signatures[0]:
                    raise StoryboardRenderError(
                        f"concat_stream_parameters_mismatch shot={shot.shot_id} "
                        f"actual={signature!r} expected={signatures[0]!r}"
                    )
                signatures.append(signature)
                clip_names.append(clip.name)

            if not clip_names:
                raise StoryboardRenderError("storyboard_has_no_shots")

            concat_list = work_dir / "concat.txt"
            concat_list.write_text(
                "".join(f"file '{name}'\n" for name in clip_names),
                encoding="utf-8",
            )
            _run([
                ffmpeg, "-y", "-f", "concat", "-safe", "0",
                "-i", str(concat_list), "-c", "copy",
                "-movflags", "+faststart", str(final),
            ])

        if not final.is_file() or final.stat().st_size == 0:
            raise StoryboardRenderError("concat_output_missing")
        digest = _sha256_file(final)
        expected_frames = sum(shot.num_frames for shot in storyboard.shots)
        project.artifacts["final_video"] = str(final)
        project.evidence.append({
            "event": "render_complete_pending_qc",
            "mode": "slice_05b",
            "run_id": run_id,
            "output_dir": str(destination),
            "path": str(final),
            "sha256": digest,
            "bytes": final.stat().st_size,
            "expected_frames": expected_frames,
            "timeline_duration_seconds": storyboard.timeline_duration_seconds,
            "audio_required": storyboard.audio_required,
            "concat_stream_signature": repr(signatures[0]),
            "temp_policy": "cleanup_on_exit; successful_final_retained",
            "temp_dir_removed": True,
            "qc_status": "NOT_RUN",
        })
        project.state = JobState.QC_PENDING
        return final
    except Exception as exc:
        # Remove a partial final from this run; never leave it available to QC.
        try:
            final.unlink(missing_ok=True)
        except OSError:
            pass
        preflight_blocked = isinstance(exc, ImageMotionPreflightError)
        project.state = JobState.BLOCKED if preflight_blocked else JobState.FAILED
        project.evidence.append({
            "event": "render_blocked" if preflight_blocked else "render_failed",
            "stage": "image_motion_tool_preflight" if preflight_blocked else "shot_render_or_concat",
            "run_id": run_id,
            "output_dir": str(destination),
            "temp_policy": "cleanup_on_exit; incomplete_outputs_removed",
            "temp_dir_removed": True,
            "criterion": "tool_preflight_timeout" if preflight_blocked else ("render_timeout" if "subprocess_timeout" in str(exc) else "render"),
            "reason": "image_motion_preflight_timeout" if preflight_blocked else ("subprocess_timeout" if "subprocess_timeout" in str(exc) else "storyboard_render_or_concat_failed"),
            "actual": f"{type(exc).__name__}: {exc}",
            "expected": "local_tool_capability_preflight_completes_within_timeout" if preflight_blocked else "all_shots_normalized_and_concat_completed_within_timeout",
        })
        raise
