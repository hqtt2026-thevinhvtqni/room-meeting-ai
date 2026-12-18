"""Offline FFmpeg camera-motion adapter aligned to the Work 29 Binder.

The adapter consumes explicit dimensions, fps and frame count from BoundStoryboard
and BoundShot. It animates camera framing over a still image, not the subject.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .storyboard import CameraMotion
from .process_runner import COMMAND_TIMEOUT_SECONDS, CommandTimeoutError, run_command

ENCODER = "libx264"


class ImageMotionError(RuntimeError):
    """Stable local-render failure."""


class ImageMotionPreflightError(ImageMotionError):
    """Local tool-capability preflight could not complete safely."""


@dataclass(frozen=True)
class ImageMotionResult:
    output_path: str
    sha256: str
    bytes: int
    duration_seconds: float
    width: int
    height: int
    fps: int
    num_frames: int
    camera_motion: str
    encoder: str
    pixel_format: str = "yuv420p"
    sample_aspect_ratio: str = "1:1"
    subject_motion: bool = False
    provider: str = "ffmpeg-local"


def _run(
    args: list[str], *, timeout_seconds: float = COMMAND_TIMEOUT_SECONDS
) -> subprocess.CompletedProcess[str]:
    try:
        proc = run_command(args, timeout_seconds=timeout_seconds)
    except CommandTimeoutError as exc:
        detail = (exc.stderr_text or exc.stdout_text or "no process output")[-1200:]
        raise ImageMotionError(
            f"subprocess_timeout timeout_seconds={exc.timeout_seconds:g} "
            f"command={exc.args_command!r}: {detail}"
        ) from exc
    if proc.returncode:
        detail = (proc.stderr or proc.stdout or "unknown FFmpeg error")[-1200:]
        raise ImageMotionError(detail)
    return proc


def select_video_encoder(available: set[str]) -> str:
    # Binder/QC contract requires H.264; MPEG-4 Part 2 is not a valid fallback.
    if ENCODER not in available:
        raise ImageMotionError("H.264 encoder libx264 unavailable; refusing non-H.264 fallback")
    return ENCODER


def _normalize_camera(camera: CameraMotion | str) -> CameraMotion:
    try:
        return camera if isinstance(camera, CameraMotion) else CameraMotion(camera)
    except (ValueError, TypeError):
        raise ImageMotionError(f"unsupported camera motion: {camera!r}") from None


def build_zoompan_filter(
    width: int, height: int, num_frames: int, fps: int,
    camera: CameraMotion | str,
) -> str:
    if isinstance(width, bool) or not isinstance(width, int) or width <= 0 or width % 2:
        raise ValueError("width must be a positive even integer")
    if isinstance(height, bool) or not isinstance(height, int) or height <= 0 or height % 2:
        raise ValueError("height must be a positive even integer")
    if isinstance(num_frames, bool) or not isinstance(num_frames, int) or num_frames < 1:
        raise ValueError("num_frames must be a positive integer")
    if isinstance(fps, bool) or not isinstance(fps, int) or not 12 <= fps <= 30:
        raise ValueError("fps must be an integer from 12 to 30")
    motion = _normalize_camera(camera)
    span = max(num_frames - 1, 1)
    source_w, source_h = width * 2, height * 2

    if motion is CameraMotion.ZOOM_OUT:
        zoom = f"max(1.0\\,1.5-0.5*on/{span})"
    elif motion is CameraMotion.NONE:
        zoom = "1.0"
    elif motion in {CameraMotion.PAN_LEFT, CameraMotion.PAN_RIGHT}:
        zoom = "1.2"
    elif num_frames == 1:
        zoom = "1.0"
    else:
        zoom = f"min(1.0+0.5*on/{span}\\,1.5)"

    if motion is CameraMotion.PAN_LEFT:
        x = f"(iw-iw/zoom)*(1-on/{span})"
    elif motion is CameraMotion.PAN_RIGHT:
        x = f"(iw-iw/zoom)*on/{span}"
    else:
        x = "iw/2-(iw/zoom/2)"
    y = "ih/2-(ih/zoom/2)"

    return (
        f"scale={source_w}:{source_h}:force_original_aspect_ratio=increase,"
        f"crop={source_w}:{source_h},"
        f"zoompan=z='{zoom}':x='max(0\\,min(iw-iw/zoom\\,{x}))':"
        f"y='max(0\\,min(ih-ih/zoom\\,{y}))':d=1:s={width}x{height}:fps={fps},"
        "setsar=1,format=yuv420p"
    )


def _probe(ffprobe: str, output: Path) -> dict[str, Any]:
    proc = _run([
        ffprobe, "-v", "error", "-count_frames", "-show_entries",
        "format=duration,size:stream=codec_type,codec_name,width,height,"
        "avg_frame_rate,sample_aspect_ratio,pix_fmt,nb_read_frames",
        "-of", "json", str(output),
    ])
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise ImageMotionError("ffprobe returned invalid JSON") from exc


def _sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def render_image_motion(
    image_path: str | Path,
    output_path: str | Path,
    *,
    width: int,
    height: int,
    fps: int,
    num_frames: int,
    camera_motion: CameraMotion | str,
) -> ImageMotionResult:
    """Render exactly num_frames using Binder dimensions and frame clock."""
    source, output = Path(image_path), Path(output_path)
    if not source.is_file():
        raise FileNotFoundError(f"input image not found: {source}")
    motion = _normalize_camera(camera_motion)
    vf = build_zoompan_filter(width, height, num_frames, fps, motion)
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise ImageMotionError("ffmpeg and ffprobe are both required")
    encoder = select_video_encoder(_available_encoders(ffmpeg))
    output.parent.mkdir(parents=True, exist_ok=True)

    _run([
        ffmpeg, "-y", "-loop", "1", "-i", str(source),
        "-vf", vf, "-frames:v", str(num_frames), "-an",
        "-c:v", encoder, "-pix_fmt", "yuv420p",
        "-fps_mode", "cfr", "-r", str(fps),
        "-movflags", "+faststart", str(output),
    ])
    if not output.is_file() or output.stat().st_size < 100:
        raise ImageMotionError("FFmpeg completed without a valid output file")

    metadata = _probe(ffprobe, output)
    streams = metadata.get("streams") or []
    video = next((item for item in streams if item.get("codec_type") == "video"), None)
    if video is None:
        raise ImageMotionError("rendered artifact has no video stream")
    actual_frames = video.get("nb_read_frames")
    actual = {
        "codec": video.get("codec_name"),
        "width": video.get("width"),
        "height": video.get("height"),
        "fps": video.get("avg_frame_rate"),
        "frames": int(actual_frames) if actual_frames not in (None, "N/A") else None,
        "sar": video.get("sample_aspect_ratio"),
        "pix_fmt": video.get("pix_fmt"),
    }
    expected = {
        "codec": "h264", "width": width, "height": height,
        "fps": f"{fps}/1", "frames": num_frames,
        "sar": "1:1", "pix_fmt": "yuv420p",
    }
    for key, expected_value in expected.items():
        if actual[key] != expected_value:
            raise ImageMotionError(
                f"adapter output mismatch {key}: expected={expected_value}, actual={actual[key]}"
            )

    duration = num_frames / fps
    digest = _sha256_file(output)
    result = ImageMotionResult(
        output_path=str(output.resolve()), sha256=digest,
        bytes=output.stat().st_size, duration_seconds=duration,
        width=width, height=height, fps=fps, num_frames=num_frames,
        camera_motion=motion.value, encoder=encoder,
    )
    manifest = output.with_suffix(output.suffix + ".manifest.json")
    manifest.write_text(
        json.dumps(asdict(result), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return result


def _available_encoders(ffmpeg: str) -> set[str]:
    try:
        proc = _run([ffmpeg, "-hide_banner", "-encoders"])
    except ImageMotionError as exc:
        if "subprocess_timeout" in str(exc):
            raise ImageMotionPreflightError(f"image_motion_preflight_timeout: {exc}") from exc
        raise
    encoders: set[str] = set()
    for line in proc.stdout.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[0].startswith(("V", "A", "S", ".")):
            encoders.add(fields[1])
    return encoders
