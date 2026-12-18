"""Slice 05: strict storyboard parsing and local asset binding.

This module validates a provider-free storyboard and resolves its one primary
image/video asset per shot. It does not render, call providers, or mutate Core.
"""
from __future__ import annotations

import hashlib
import json
import math
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from dataclasses import dataclass
from pathlib import Path
from typing import Any

RATIO_SIZES = {
    "16:9": (1920, 1080),
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
}
class CameraMotion(str, Enum):
    NONE = "none"
    ZOOM_IN = "zoom-in"
    ZOOM_OUT = "zoom-out"
    PAN_LEFT = "pan-left"
    PAN_RIGHT = "pan-right"


CAMERA_MOTIONS = {item.value for item in CameraMotion}
TRANSITIONS = {"cut", "fade"}
ASSET_TYPES = {"image", "video", "audio"}


class StoryboardError(ValueError):
    """Invalid storyboard contract or unsafe/missing asset."""


@dataclass(frozen=True)
class BoundAsset:
    asset_type: str
    path: str
    sha256: str
    size_bytes: int


@dataclass(frozen=True)
class BoundShot:
    shot_id: str
    duration_seconds: float
    num_frames: int
    effective_duration_seconds: float
    narration: str
    caption: str
    primary_asset: BoundAsset
    camera_motion: CameraMotion
    audio_asset: BoundAsset | None
    transition_out: str


@dataclass(frozen=True)
class BoundStoryboard:
    project_id: str
    aspect_ratio: str
    width: int
    height: int
    fps: int
    video_codec: str
    audio_codec: str
    shots: tuple[BoundShot, ...]
    timeline_duration_seconds: float
    audio_required: bool


def _positive_number(value: Any, field: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
        or value <= 0
    ):
        raise StoryboardError(f"{field} must be a finite positive number")
    return float(value)


def _frames_for_duration(duration_seconds: float, fps: int) -> int:
    """Normalize seconds to frames using Decimal ROUND_HALF_UP."""
    frames = int(
        (Decimal(str(duration_seconds)) * Decimal(fps)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )
    if frames < 1:
        raise StoryboardError("duration_seconds/fps produces no frames")
    return frames


def _sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_bound_assets(storyboard: BoundStoryboard, chunk_size: int = 1024 * 1024) -> None:
    """Re-hash every bound asset immediately before rendering; fail on drift."""
    for shot in storyboard.shots:
        assets = [("primary_asset", shot.primary_asset)]
        if shot.audio_asset is not None:
            assets.append(("audio_asset", shot.audio_asset))
        for field, asset in assets:
            path = Path(asset.path)
            if not path.is_file():
                raise StoryboardError(
                    f"{shot.shot_id}.{field}: bound asset is missing before render"
                )
            actual = _sha256_file(path, chunk_size=chunk_size)
            if actual != asset.sha256:
                raise StoryboardError(
                    f"{shot.shot_id}.{field}: HASH_MISMATCH before render "
                    f"(expected={asset.sha256}, actual={actual})"
                )


def _bind_asset(raw: Any, asset_root: Path, *, field: str) -> BoundAsset:
    if not isinstance(raw, dict):
        raise StoryboardError(f"{field} must be an asset object")
    asset_type = raw.get("type")
    if asset_type not in ASSET_TYPES:
        raise StoryboardError(f"{field}.type must be image, video, or audio")
    raw_path = raw.get("path")
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise StoryboardError(f"{field}.path is required")
    candidate = (asset_root / raw_path).resolve()
    root = asset_root.resolve()
    if candidate != root and root not in candidate.parents:
        raise StoryboardError(f"{field}.path escapes asset root")
    if not candidate.is_file():
        raise StoryboardError(f"{field}.path does not exist: {raw_path}")
    digest = _sha256_file(candidate)
    declared = raw.get("sha256")
    if declared is not None and declared != digest:
        raise StoryboardError(f"{field}.sha256 mismatch")
    return BoundAsset(
        asset_type=asset_type,
        path=str(candidate),
        sha256=digest,
        size_bytes=candidate.stat().st_size,
    )


def bind_storyboard(data: dict[str, Any], asset_root: str | Path) -> BoundStoryboard:
    """Validate schema v1.0 and bind all local assets with SHA-256 evidence."""
    if not isinstance(data, dict) or data.get("schema_version") != "1.0":
        raise StoryboardError("schema_version must be 1.0")
    project_id = data.get("project_id")
    if not isinstance(project_id, str) or not project_id.strip():
        raise StoryboardError("project_id is required")

    brief = data.get("brief")
    render = data.get("render")
    raw_shots = data.get("storyboard")
    if not isinstance(brief, dict) or not isinstance(render, dict):
        raise StoryboardError("brief and render objects are required")
    if not isinstance(raw_shots, list) or not raw_shots:
        raise StoryboardError("storyboard must contain at least one shot")

    ratio = brief.get("aspect_ratio")
    if ratio not in RATIO_SIZES:
        raise StoryboardError("unsupported aspect_ratio")
    expected_size = RATIO_SIZES[ratio]
    width, height = render.get("width"), render.get("height")
    if (width, height) != expected_size:
        raise StoryboardError(
            f"render dimensions must be {expected_size[0]}x{expected_size[1]} for {ratio}"
        )
    fps = render.get("fps")
    if isinstance(fps, bool) or not isinstance(fps, int) or not 12 <= fps <= 30:
        raise StoryboardError("render.fps must be an integer from 12 to 30")
    if render.get("video_codec") != "h264":
        raise StoryboardError("render.video_codec must be h264")
    if render.get("audio_codec") != "aac":
        raise StoryboardError("render.audio_codec must be aac")
    audio_required = render.get("audio_required", True)
    if not isinstance(audio_required, bool):
        raise StoryboardError("render.audio_required must be a boolean")

    root = Path(asset_root)
    shots: list[BoundShot] = []
    seen: set[str] = set()
    durations: list[float] = []
    for index, raw in enumerate(raw_shots):
        if not isinstance(raw, dict):
            raise StoryboardError(f"storyboard[{index}] must be an object")
        shot_id = raw.get("shot_id")
        if not isinstance(shot_id, str) or not shot_id.strip() or shot_id in seen:
            raise StoryboardError(f"storyboard[{index}].shot_id missing or duplicated")
        seen.add(shot_id)
        duration = _positive_number(raw.get("duration_seconds"), f"{shot_id}.duration_seconds")
        primary = _bind_asset(raw.get("primary_asset"), root, field=f"{shot_id}.primary_asset")
        if primary.asset_type not in {"image", "video"}:
            raise StoryboardError(f"{shot_id}.primary_asset.type must be image or video")
        camera_raw = raw.get("camera_motion", "none")
        try:
            camera = CameraMotion(camera_raw)
        except (ValueError, TypeError):
            raise StoryboardError(f"{shot_id}.camera_motion is unsupported") from None
        if primary.asset_type == "video" and camera is not CameraMotion.NONE:
            raise StoryboardError(f"{shot_id}: video assets require camera_motion=none")
        num_frames = _frames_for_duration(duration, fps)
        effective_duration = num_frames / fps

        transition = raw.get("transition_out", "cut")
        if transition not in TRANSITIONS:
            raise StoryboardError(f"{shot_id}.transition_out is unsupported")
        if transition == "fade" and index == len(raw_shots) - 1:
            raise StoryboardError("last shot cannot transition out with fade")
        narration = raw.get("narration", "")
        caption = raw.get("caption", "")
        if not isinstance(narration, str) or not isinstance(caption, str):
            raise StoryboardError(f"{shot_id}: narration and caption must be strings")
        audio_raw = raw.get("audio_asset")
        audio = None if audio_raw is None else _bind_asset(
            audio_raw, root, field=f"{shot_id}.audio_asset"
        )
        if audio is not None:
            if audio.asset_type != "audio":
                raise StoryboardError(f"{shot_id}.audio_asset.type must be audio")
            if Path(audio.path).suffix.lower() not in {".wav", ".mp3", ".m4a", ".aac", ".flac"}:
                raise StoryboardError(f"{shot_id}.audio_asset must be a supported audio file")

        shots.append(BoundShot(
            shot_id=shot_id,
            duration_seconds=duration,
            num_frames=num_frames,
            effective_duration_seconds=effective_duration,
            narration=narration,
            caption=caption,
            primary_asset=primary,
            camera_motion=camera,
            audio_asset=audio,
            transition_out=transition,
        ))
        durations.append(duration)

    # v1.0 uses cut-only timeline accounting; fade is reserved but not rendered
    # until an overlap-aware timeline compositor is implemented.
    if any(shot.transition_out == "fade" for shot in shots):
        raise StoryboardError("fade transition is reserved; Slice 06 must add overlap-aware rendering")
    timeline_duration = sum(shot.effective_duration_seconds for shot in shots)
    expected_duration = brief.get("duration_seconds")
    declared_timeline_duration = sum(durations)
    if expected_duration is not None and (
        not isinstance(expected_duration, (int, float))
        or isinstance(expected_duration, bool)
        or not math.isfinite(float(expected_duration))
        or abs(float(expected_duration) - declared_timeline_duration) > 0.001
    ):
        raise StoryboardError("brief duration must equal sum of shot durations for cut transitions")

    return BoundStoryboard(
        project_id=project_id,
        aspect_ratio=ratio,
        width=width,
        height=height,
        fps=fps,
        video_codec="h264",
        audio_codec="aac",
        shots=tuple(shots),
        timeline_duration_seconds=timeline_duration,
        audio_required=audio_required,
    )


def load_and_bind_storyboard(path: str | Path, asset_root: str | Path) -> BoundStoryboard:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise StoryboardError(f"cannot read storyboard JSON: {type(exc).__name__}") from exc
    return bind_storyboard(data, asset_root)
