"""Offline FFmpeg image-to-video adapter.

This adapter animates the camera over a still image; it does not synthesize
subject motion. It never calls a hosted provider and never requires credentials.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

OUTPUT_SIZES = {
    "9:16": (720, 1280),
    "16:9": (1280, 720),
    "1:1": (1080, 1080),
    "4:5": (864, 1080),
}
CAMERAS = {"zoom_in", "zoom_out", "pan_left", "pan_right", "static"}
ENCODER_PREFERENCE = ("libx264", "mpeg4")


class ImageMotionError(RuntimeError):
    """Stable local-render failure."""


@dataclass(frozen=True)
class ImageMotionResult:
    output_path: str
    sha256: str
    bytes: int
    duration_seconds: float
    width: int
    height: int
    fps: int
    camera_motion: str
    encoder: str
    subject_motion: bool = False
    provider: str = "ffmpeg-local"


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(args, capture_output=True, text=True)
    if proc.returncode:
        detail = (proc.stderr or proc.stdout or "unknown FFmpeg error")[-1200:]
        raise ImageMotionError(detail)
    return proc


def _available_encoders(ffmpeg: str) -> set[str]:
    proc = _run([ffmpeg, "-hide_banner", "-encoders"])
    encoders: set[str] = set()
    for line in proc.stdout.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[0].startswith(("V", "A", "S", ".")):
            encoders.add(fields[1])
    return encoders


def select_video_encoder(available: set[str]) -> str:
    for candidate in ENCODER_PREFERENCE:
        if candidate in available:
            return candidate
    raise ImageMotionError(
        "No supported video encoder found; need libx264 or mpeg4. "
        "Install an FFmpeg build with a video encoder."
    )


def build_zoompan_filter(
    width: int, height: int, duration_seconds: float, fps: int, camera: str
) -> str:
    if camera not in CAMERAS:
        raise ValueError(f"unsupported camera motion: {camera}")
    frames = max(1, round(duration_seconds * fps))
    source_w, source_h = width * 2, height * 2
    if camera == "zoom_out":
        zoom = f"max(1.0\,1.5-0.5*on/{frames})"
    elif camera == "static":
        zoom = "1.0"
    elif camera in {"pan_left", "pan_right"}:
        zoom = "1.2"
    else:
        zoom = f"min(1.0+0.5*on/{frames}\,1.5)"

    if camera == "pan_left":
        x = f"(iw-iw/zoom)*(1-on/{frames})"
    elif camera == "pan_right":
        x = f"(iw-iw/zoom)*on/{frames}"
    else:
        x = "iw/2-(iw/zoom/2)"
    y = "ih/2-(ih/zoom/2)"
    return (
        f"scale={source_w}:{source_h}:force_original_aspect_ratio=increase,"
        f"crop={source_w}:{source_h},"
        f"zoompan=z='{zoom}':x='{x}':y='{y}':d=1:s={width}x{height}:fps={fps},"
        "format=yuv420p"
    )


def _probe(ffprobe: str, output: Path) -> dict[str, Any]:
    proc = _run([
        ffprobe, "-v", "error", "-show_entries",
        "format=duration,size:stream=codec_type,width,height,avg_frame_rate",
        "-of", "json", str(output),
    ])
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise ImageMotionError("ffprobe returned invalid JSON") from exc


def render_image_motion(
    image_path: str | Path,
    output_path: str | Path,
    *,
    duration_seconds: float = 10,
    aspect_ratio: str = "9:16",
    camera: str = "zoom_in",
    fps: int = 24,
) -> ImageMotionResult:
    """Render a still image with camera motion and verify the resulting MP4."""
    source = Path(image_path)
    output = Path(output_path)
    if not source.is_file():
        raise FileNotFoundError(f"input image not found: {source}")
    if aspect_ratio not in OUTPUT_SIZES:
        raise ValueError(f"unsupported aspect ratio: {aspect_ratio}")
    if camera not in CAMERAS:
        raise ValueError(f"unsupported camera motion: {camera}")
    if not 1 <= duration_seconds <= 60:
        raise ValueError("duration_seconds must be between 1 and 60")
    if not 12 <= fps <= 30:
        raise ValueError("fps must be between 12 and 30")
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise ImageMotionError("ffmpeg and ffprobe are both required")

    width, height = OUTPUT_SIZES[aspect_ratio]
    encoder = select_video_encoder(_available_encoders(ffmpeg))
    output.parent.mkdir(parents=True, exist_ok=True)
    vf = build_zoompan_filter(width, height, duration_seconds, fps, camera)
    _run([
        ffmpeg, "-y", "-loop", "1", "-i", str(source),
        "-vf", vf, "-t", str(duration_seconds), "-r", str(fps),
        "-an", "-c:v", encoder, "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(output),
    ])
    if not output.is_file() or output.stat().st_size < 100:
        raise ImageMotionError("FFmpeg completed without a valid output file")

    metadata = _probe(ffprobe, output)
    streams = metadata.get("streams") or []
    video = next((item for item in streams if item.get("codec_type") == "video"), None)
    actual_duration = float((metadata.get("format") or {}).get("duration") or 0)
    if not video:
        raise ImageMotionError("rendered artifact has no video stream")
    if abs(actual_duration - duration_seconds) > 1.0:
        raise ImageMotionError(
            f"rendered duration mismatch: expected {duration_seconds}, got {actual_duration}"
        )
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    result = ImageMotionResult(
        output_path=str(output.resolve()),
        sha256=digest,
        bytes=output.stat().st_size,
        duration_seconds=actual_duration,
        width=int(video.get("width") or width),
        height=int(video.get("height") or height),
        fps=fps,
        camera_motion=camera,
        encoder=encoder,
    )
    manifest = output.with_suffix(output.suffix + ".manifest.json")
    manifest.write_text(
        json.dumps(asdict(result), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return result
