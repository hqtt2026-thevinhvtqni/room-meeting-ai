"""Quality gate — fail closed; never invent PASS."""
from __future__ import annotations
import json
import shutil
import subprocess
from pathlib import Path
from .models import JobState, VideoProject
from .process_runner import COMMAND_TIMEOUT_SECONDS, CommandTimeoutError, run_command

def ffprobe_json(path: Path) -> dict:
    if not shutil.which("ffprobe"):
        raise RuntimeError("ffprobe not available")
    proc = run_command(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        timeout_seconds=COMMAND_TIMEOUT_SECONDS,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {proc.stderr[-400:]}")
    return json.loads(proc.stdout)

def run_qc(project: VideoProject, tolerance_seconds: float = 1.5) -> VideoProject:
    if project.state != JobState.QC_PENDING:
        raise ValueError(f"QC requires QC_PENDING, got {project.state.value}")
    final = project.artifacts.get("final_video")
    if not final:
        project.state = JobState.BLOCKED
        project.evidence.append({"event": "qc_blocked", "reason": "missing final_video artifact"})
        raise RuntimeError("QC blocked: no final_video")
    path = Path(final)
    if not path.is_file() or path.stat().st_size < 100:
        project.state = JobState.FAILED
        project.evidence.append({"event": "qc_failed", "reason": "artifact missing or too small"})
        raise RuntimeError("QC failed: artifact invalid")
    try:
        meta = ffprobe_json(path)
    except Exception as exc:
        project.state = JobState.FAILED
        project.evidence.append({"event": "qc_failed", "reason": "ffprobe_error", "error_type": type(exc).__name__})
        raise
    duration = float(meta.get("format", {}).get("duration") or 0)
    expected = float(project.brief.duration_seconds)
    streams = meta.get("streams") or []
    has_video = any(s.get("codec_type") == "video" for s in streams)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    ok = has_video and abs(duration - expected) <= tolerance_seconds
    project.evidence.append({
        "event": "qc_result",
        "duration": duration,
        "expected": expected,
        "has_video": has_video,
        "has_audio": has_audio,
        "pass": ok,
    })
    if not ok:
        project.state = JobState.FAILED
        raise RuntimeError(f"QC failed: duration={duration} expected={expected} video={has_video}")
    project.state = JobState.READY_FOR_REVIEW
    return project


# Slice 05B-4: storyboard QC with structured, fail-closed evidence.
from typing import Any

SLICE_05B_DURATION_TOLERANCE_SECONDS = 0.5


def _fmt_seconds(value: float) -> str:
    return f"{value:.4f}s"


def _failure(criterion: str, reason: str, actual: Any, expected: Any) -> dict[str, Any]:
    return {
        "criterion": criterion,
        "reason": reason,
        "actual": actual,
        "expected": expected,
    }


def _duration_measurement(actual: float, expected: float) -> dict[str, str]:
    """Return measured duration and signed deviation from the normalized timeline."""
    return {
        "measured": _fmt_seconds(actual),
        "deviation": _fmt_seconds(actual - expected),
        "absolute_deviation": _fmt_seconds(abs(actual - expected)),
    }


def _duration_expectation(expected: float, tolerance: float) -> dict[str, str]:
    return {
        "timeline_duration": _fmt_seconds(expected),
        "tolerance": f"+/-{_fmt_seconds(tolerance)}",
    }


def _run_probe_for_storyboard(path: Path, ffprobe: str) -> tuple[dict[str, Any] | None, str | None]:
    try:
        proc = run_command(
            [
                ffprobe, "-v", "error", "-count_frames",
                "-show_entries",
                "format=duration:stream=index,codec_type,codec_name,width,height,"
                "sample_aspect_ratio,pix_fmt,duration,nb_read_frames",
                "-of", "json", str(path),
            ],
            timeout_seconds=COMMAND_TIMEOUT_SECONDS,
        )
    except CommandTimeoutError as exc:
        return None, f"ffprobe_timeout: {exc}"
    except OSError as exc:
        return None, f"{type(exc).__name__}: {exc}"
    if proc.returncode != 0:
        return None, f"ffprobe_exit_code={proc.returncode}: {(proc.stderr or proc.stdout)[-800:]}"
    try:
        payload = json.loads(proc.stdout)
    except (TypeError, json.JSONDecodeError) as exc:
        return None, f"ffprobe_invalid_json: {type(exc).__name__}: {exc}"
    if not isinstance(payload, dict) or not isinstance(payload.get("streams"), list):
        return None, "ffprobe_missing_format_or_stream_metadata"
    return payload, None


def _run_decode_for_storyboard(path: Path, ffmpeg: str) -> tuple[int, str]:
    try:
        proc = run_command(
            [ffmpeg, "-v", "error", "-i", str(path), "-f", "null", "-"],
            timeout_seconds=COMMAND_TIMEOUT_SECONDS,
        )
    except CommandTimeoutError as exc:
        return -2, f"ffmpeg_decode_timeout: {exc}"
    except OSError as exc:
        return -1, f"{type(exc).__name__}: {exc}"
    return proc.returncode, (proc.stderr or proc.stdout or "")[-800:]


def run_storyboard_qc(
    project: VideoProject,
    storyboard: Any,
    *,
    ffprobe_path: str | None = None,
    ffmpeg_path: str | None = None,
    duration_tolerance_seconds: float = SLICE_05B_DURATION_TOLERANCE_SECONDS,
) -> VideoProject:
    """Run the five Slice-05B QC criteria and persist complete structured evidence.

    This entrypoint does not infer storyboard mode from project fields. The
    caller must supply the exact BoundStoryboard that governed rendering.
    """
    if project.state != JobState.QC_PENDING:
        raise ValueError(f"QC requires QC_PENDING, got {project.state.value}")
    final = project.artifacts.get("final_video")
    if not final:
        project.state = JobState.FAILED
        project.evidence.append({
            "event": "qc_result", "mode": "slice_05b", "qc_passed": False,
            "failures": [
                _failure("codec", "missing_final_video", None, "final_video_artifact"),
                _failure("dimensions_sar", "missing_final_video", None, "bound_dimensions_and_sar_1_1"),
                _failure("duration", "missing_final_video", None, "timeline_duration"),
                _failure("pixel_format", "missing_final_video", None, "yuv420p"),
                _failure("decode_frames", "missing_final_video", None, "ffmpeg_decode_exit_0_and_expected_frames"),
            ],
        })
        return project

    path = Path(final)
    failures: list[dict[str, Any]] = []
    expected_frames = sum(shot.num_frames for shot in storyboard.shots)
    expected_duration = float(storyboard.timeline_duration_seconds)
    expected_dimensions = f"{storyboard.width}x{storyboard.height}"
    expected_fps = int(storyboard.fps)

    if not path.is_file():
        for criterion, reason, expected in (
            ("codec", "missing_final_video", "h264_and_required_aac"),
            ("dimensions_sar", "missing_final_video", f"{expected_dimensions},SAR=1:1"),
            ("duration", "missing_final_video", _fmt_seconds(expected_duration)),
            ("pixel_format", "missing_final_video", "yuv420p"),
            ("decode_frames", "missing_final_video", expected_frames),
        ):
            failures.append(_failure(criterion, reason, None, expected))
        project.state = JobState.FAILED
        project.evidence.append({
            "event": "qc_result", "mode": "slice_05b", "qc_passed": False,
            "expected_frames": expected_frames,
            "timeline_duration_seconds": _fmt_seconds(expected_duration),
            "failures": failures,
        })
        return project

    ffprobe = ffprobe_path or shutil.which("ffprobe")
    ffmpeg = ffmpeg_path or shutil.which("ffmpeg")
    metadata: dict[str, Any] | None = None
    probe_error: str | None = None
    if not ffprobe:
        probe_error = "ffprobe_unavailable"
    else:
        metadata, probe_error = _run_probe_for_storyboard(path, ffprobe)

    streams = metadata.get("streams", []) if metadata else []
    video_streams = [s for s in streams if s.get("codec_type") == "video"]
    audio_streams = [s for s in streams if s.get("codec_type") == "audio"]

    # 1. Codec: H.264 is mandatory; AAC is mandatory only when requested.
    if metadata is None:
        failures.append(_failure("codec", "metadata_probe_failed", probe_error, "h264_and_required_aac" if storyboard.audio_required else "h264"))
    elif not video_streams:
        failures.append(_failure("codec", "missing_video_stream", None, "at_least_1_video_stream"))
    else:
        for stream in video_streams:
            codec = stream.get("codec_name")
            if codec is None:
                failures.append(_failure("codec", "missing_video_codec", None, "h264"))
            elif codec != "h264":
                failures.append(_failure("codec", "video_codec_mismatch", codec, "h264"))
        if storyboard.audio_required:
            if not audio_streams:
                failures.append(_failure("codec", "missing_required_audio_stream", None, "aac"))
            else:
                for stream in audio_streams:
                    codec = stream.get("codec_name")
                    if codec is None:
                        failures.append(_failure("codec", "missing_audio_codec", None, "aac"))
                    elif codec != "aac":
                        failures.append(_failure("codec", "audio_codec_mismatch", codec, "aac"))

    # 2. Dimensions and sample aspect ratio.
    if metadata is None:
        failures.append(_failure("dimensions_sar", "metadata_probe_failed", probe_error, f"{expected_dimensions},SAR=1:1"))
    elif not video_streams:
        failures.append(_failure("dimensions_sar", "missing_video_stream", None, f"{expected_dimensions},SAR=1:1"))
    else:
        for stream in video_streams:
            width, height = stream.get("width"), stream.get("height")
            actual_size = f"{width}x{height}" if isinstance(width, int) and isinstance(height, int) else None
            if actual_size is None:
                failures.append(_failure("dimensions_sar", "missing_or_invalid_dimensions", actual_size, expected_dimensions))
            elif actual_size != expected_dimensions:
                failures.append(_failure("dimensions_sar", "resolution_mismatch", actual_size, expected_dimensions))
            sar = stream.get("sample_aspect_ratio")
            if not isinstance(sar, str) or sar in {"", "N/A", "0:1"}:
                failures.append(_failure("dimensions_sar", "missing_or_invalid_sar", sar, "1:1"))
            elif sar != "1:1":
                failures.append(_failure("dimensions_sar", "sar_mismatch", sar, "1:1"))

    # 3. Container and video stream duration, both against the normalized timeline.
    if metadata is None:
        failures.append(_failure("duration", "metadata_probe_failed", probe_error, _fmt_seconds(expected_duration)))
    else:
        fmt_raw = (metadata.get("format") or {}).get("duration")
        try:
            container_duration = float(fmt_raw)
            if not (container_duration >= 0 and container_duration < float("inf")):
                raise ValueError("non-finite")
        except (TypeError, ValueError):
            container_duration = None
            failures.append(_failure("duration", "missing_or_invalid_container_duration", fmt_raw, _fmt_seconds(expected_duration)))
        video_duration = None
        if not video_streams:
            failures.append(_failure("duration", "missing_video_stream_duration", None, _fmt_seconds(expected_duration)))
        else:
            raw_video_duration = video_streams[0].get("duration")
            try:
                video_duration = float(raw_video_duration)
                if not (video_duration >= 0 and video_duration < float("inf")):
                    raise ValueError("non-finite")
            except (TypeError, ValueError):
                failures.append(_failure("duration", "missing_or_invalid_video_duration", raw_video_duration, _fmt_seconds(expected_duration)))
        if container_duration is not None and video_duration is not None:
            if abs(container_duration - video_duration) > duration_tolerance_seconds:
                failures.append(_failure(
                    "duration", "container_stream_duration_drift",
                    {
                        "container": _fmt_seconds(container_duration),
                        "video_stream": _fmt_seconds(video_duration),
                        "absolute_drift": _fmt_seconds(abs(container_duration - video_duration)),
                    },
                    {"maximum_container_stream_drift": _fmt_seconds(duration_tolerance_seconds)},
                ))
        if container_duration is not None and abs(container_duration - expected_duration) > duration_tolerance_seconds:
            failures.append(_failure(
                "duration", "duration_mismatch",
                _duration_measurement(container_duration, expected_duration),
                _duration_expectation(expected_duration, duration_tolerance_seconds),
            ))
        if video_duration is not None and abs(video_duration - expected_duration) > duration_tolerance_seconds:
            failures.append(_failure(
                "duration", "duration_mismatch",
                _duration_measurement(video_duration, expected_duration),
                _duration_expectation(expected_duration, duration_tolerance_seconds),
            ))

    # 4. Pixel format.
    if metadata is None:
        failures.append(_failure("pixel_format", "metadata_probe_failed", probe_error, "yuv420p"))
    elif not video_streams:
        failures.append(_failure("pixel_format", "missing_video_stream", None, "yuv420p"))
    else:
        for stream in video_streams:
            pix_fmt = stream.get("pix_fmt")
            if not isinstance(pix_fmt, str) or pix_fmt in {"", "N/A"}:
                failures.append(_failure("pixel_format", "missing_pixel_format", pix_fmt, "yuv420p"))
            elif pix_fmt != "yuv420p":
                failures.append(_failure("pixel_format", "pixel_format_mismatch", pix_fmt, "yuv420p"))

    # 5. Decode return code and decoded frame count.
    if not ffmpeg:
        failures.append(_failure("decode_frames", "ffmpeg_decode_failed", "unavailable", "exit_code=0"))
    else:
        decode_code, decode_detail = _run_decode_for_storyboard(path, ffmpeg)
        if decode_code != 0:
            failures.append(_failure(
                "decode_frames", "ffmpeg_decode_failed",
                f"exit_code={decode_code}; stderr={decode_detail or 'unavailable'}",
                "exit_code=0",
            ))
        if metadata is None:
            failures.append(_failure("decode_frames", "decoded_frame_count_unavailable", "unavailable", expected_frames))
        elif not video_streams:
            failures.append(_failure("decode_frames", "decoded_frame_count_unavailable", None, expected_frames))
        else:
            raw_count = video_streams[0].get("nb_read_frames")
            try:
                actual_frames = int(raw_count)
            except (TypeError, ValueError):
                actual_frames = None
            if actual_frames is None:
                failures.append(_failure("decode_frames", "decoded_frame_count_unavailable", raw_count, expected_frames))
            elif actual_frames != expected_frames:
                failures.append(_failure("decode_frames", "decoded_frame_count_mismatch", actual_frames, expected_frames))

    # Optional audio is not required, but an existing audio stream is decoded
    # by ffmpeg above; corrupt audio therefore fails the decode criterion.
    pass_value = not failures
    evidence = {
        "event": "qc_result",
        "mode": "slice_05b",
        "qc_passed": pass_value,
        "pass": pass_value,
        "expected_frames": expected_frames,
        "timeline_duration_seconds": _fmt_seconds(expected_duration),
        "audio_required": storyboard.audio_required,
        "verified": {
            "video_codec": "h264" if pass_value else None,
            "dimensions": expected_dimensions if pass_value else None,
            "sar": "1:1" if pass_value else None,
            "pixel_format": "yuv420p" if pass_value else None,
            "fps": expected_fps,
            "container_duration": _fmt_seconds(container_duration) if metadata and 'container_duration' in locals() and container_duration is not None else None,
            "container_duration_deviation": _duration_measurement(container_duration, expected_duration) if metadata and 'container_duration' in locals() and container_duration is not None else None,
            "video_duration": _fmt_seconds(video_duration) if metadata and 'video_duration' in locals() and video_duration is not None else None,
            "video_duration_deviation": _duration_measurement(video_duration, expected_duration) if metadata and 'video_duration' in locals() and video_duration is not None else None,
            "container_video_duration_drift": _fmt_seconds(abs(container_duration - video_duration)) if metadata and 'container_duration' in locals() and 'video_duration' in locals() and container_duration is not None and video_duration is not None else None,
            "duration_tolerance": _fmt_seconds(duration_tolerance_seconds),
            "audio_codec": "aac" if pass_value and storyboard.audio_required else None,
            "decoded_frames": actual_frames if metadata and 'actual_frames' in locals() else None,
        },
        "failures": failures,
    }
    project.evidence.append(evidence)
    if pass_value:
        project.state = JobState.READY_FOR_REVIEW
    else:
        project.state = JobState.FAILED
    return project
