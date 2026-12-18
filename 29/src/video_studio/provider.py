"""Provider-neutral contracts for Work 29.

This module defines the boundary only. It does not call a provider, read secrets,
or enable paid generation. Existing synchronous mock providers remain compatible.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Protocol

SUPPORTED_RATIOS = frozenset({"9:16", "16:9", "1:1", "4:5"})


class ProviderTaskState(str, Enum):
    """Normalized lifecycle shared by provider adapters."""

    SUBMITTED = "SUBMITTED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELED = "CANCELED"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class ProviderCapabilities:
    """Declarative capabilities; values must come from adapter documentation/config."""

    text_to_video: bool = False
    image_to_video: bool = False
    camera_motion: bool = False
    subject_motion: bool = False
    supported_ratios: frozenset[str] = field(default_factory=lambda: SUPPORTED_RATIOS)
    max_duration_seconds: int = 0
    requires_credentials: bool = False
    paid: bool = False
    supports_task_polling: bool = False

    def __post_init__(self) -> None:
        if self.max_duration_seconds < 0:
            raise ValueError("max_duration_seconds cannot be negative")
        unsupported = set(self.supported_ratios) - SUPPORTED_RATIOS
        if unsupported:
            raise ValueError(f"unsupported aspect ratios: {sorted(unsupported)}")


@dataclass(frozen=True)
class GenerationRequest:
    """Validated, provider-neutral request for one generated shot."""

    project_id: str
    shot_id: str
    prompt: str
    duration_seconds: int
    aspect_ratio: str
    mode: str = "image_to_video"
    source_image: str | None = None
    seed: int | None = None
    allow_paid: bool = False
    spend_limit_credits: float = 0.0

    def validate(self) -> None:
        if not self.project_id.strip() or not self.shot_id.strip():
            raise ValueError("project_id and shot_id are required")
        if not self.prompt.strip():
            raise ValueError("prompt is required")
        if not 1 <= self.duration_seconds <= 180:
            raise ValueError("duration_seconds must be between 1 and 180")
        if self.aspect_ratio not in SUPPORTED_RATIOS:
            raise ValueError("unsupported aspect_ratio")
        if self.mode not in {"text_to_video", "image_to_video"}:
            raise ValueError("unsupported generation mode")
        if self.mode == "image_to_video" and not self.source_image:
            raise ValueError("image_to_video requires source_image")
        if self.spend_limit_credits < 0:
            raise ValueError("spend_limit_credits cannot be negative")
        if self.allow_paid and self.spend_limit_credits <= 0:
            raise ValueError("paid generation requires a positive spend limit")


@dataclass(frozen=True)
class GenerationEstimate:
    provider: str
    estimated_credits: float
    currency: str = "credits"
    assumptions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.provider.strip():
            raise ValueError("provider is required")
        if self.estimated_credits < 0:
            raise ValueError("estimated_credits cannot be negative")


@dataclass(frozen=True)
class ProviderTask:
    provider: str
    task_id: str
    state: ProviderTaskState
    output_uri: str | None = None
    error_code: str | None = None
    retryable: bool = False
    estimated_credits: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class VideoProvider(Protocol):
    """Legacy synchronous shot interface used by the offline mock pipeline."""

    name: str

    def generate_shot(self, project: Any, shot_id: str, output_dir: Path) -> Path:
        """Return path to a shot artifact (fixture JSON or media file)."""
        ...


class ProviderError(RuntimeError):
    """Stable provider failure; never include credentials or raw secret-bearing payloads."""

    def __init__(self, message: str, *, code: str = "PROVIDER_ERROR", retryable: bool = False):
        super().__init__(message)
        self.code = code
        self.retryable = retryable
