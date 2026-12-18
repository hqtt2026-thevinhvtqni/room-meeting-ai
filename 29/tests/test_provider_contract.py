from pathlib import Path

import pytest

from video_studio.provider import (
    GenerationEstimate,
    GenerationRequest,
    ProviderCapabilities,
    ProviderError,
    ProviderTask,
    ProviderTaskState,
)


def valid_request(**overrides):
    values = {
        "project_id": "project-01",
        "shot_id": "shot-01",
        "prompt": "A product on a clean studio table, slow camera push-in",
        "duration_seconds": 8,
        "aspect_ratio": "9:16",
        "mode": "image_to_video",
        "source_image": "assets/product.png",
    }
    values.update(overrides)
    return GenerationRequest(**values)


def test_valid_image_to_video_request():
    valid_request().validate()


@pytest.mark.parametrize(
    "overrides",
    [
        {"project_id": ""},
        {"prompt": "  "},
        {"duration_seconds": 0},
        {"duration_seconds": 181},
        {"aspect_ratio": "2:3"},
        {"mode": "image_to_video", "source_image": None},
        {"mode": "unsupported"},
    ],
)
def test_invalid_generation_request_rejected(overrides):
    with pytest.raises(ValueError):
        valid_request(**overrides).validate()


def test_paid_request_requires_explicit_positive_ceiling():
    with pytest.raises(ValueError, match="positive spend limit"):
        valid_request(allow_paid=True).validate()

    valid_request(allow_paid=True, spend_limit_credits=12).validate()


def test_capabilities_are_declarative_and_validate_constraints():
    capabilities = ProviderCapabilities(
        image_to_video=True,
        camera_motion=True,
        subject_motion=False,
        supported_ratios=frozenset({"9:16", "16:9"}),
        max_duration_seconds=10,
        paid=True,
        requires_credentials=True,
        supports_task_polling=True,
    )
    assert capabilities.image_to_video is True
    assert capabilities.subject_motion is False
    assert capabilities.max_duration_seconds == 10

    with pytest.raises(ValueError, match="max_duration_seconds"):
        ProviderCapabilities(max_duration_seconds=-1)


def test_estimate_and_task_normalize_provider_metadata():
    estimate = GenerationEstimate(
        provider="example",
        estimated_credits=2.5,
        assumptions=("8-second clip", "720p"),
    )
    task = ProviderTask(
        provider="example",
        task_id="task-123",
        state=ProviderTaskState.SUBMITTED,
        estimated_credits=estimate.estimated_credits,
    )
    assert task.state == ProviderTaskState.SUBMITTED
    assert task.estimated_credits == 2.5


def test_provider_error_exposes_stable_retry_metadata():
    error = ProviderError("temporary provider outage", code="TEMP_UNAVAILABLE", retryable=True)
    assert str(error) == "temporary provider outage"
    assert error.code == "TEMP_UNAVAILABLE"
    assert error.retryable is True
