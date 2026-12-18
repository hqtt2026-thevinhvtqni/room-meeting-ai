import pytest

from video_studio.image_motion import (
    ImageMotionError,
    build_zoompan_filter,
    select_video_encoder,
)
from video_studio.storyboard import CameraMotion


def test_encoder_requires_h264_and_refuses_mpeg4_fallback():
    assert select_video_encoder({"mpeg4", "libx264"}) == "libx264"
    with pytest.raises(ImageMotionError, match="H.264 encoder"):
        select_video_encoder({"mpeg4", "aac"})


@pytest.mark.parametrize("camera", list(CameraMotion))
def test_camera_motion_filter_uses_explicit_binder_geometry_and_frames(camera):
    vf = build_zoompan_filter(1920, 1080, 61, 24, camera)
    assert "s=1920x1080" in vf
    assert "fps=24" in vf
    assert "setsar=1" in vf
    assert "format=yuv420p" in vf


@pytest.mark.parametrize(
    "width,height,num_frames,fps",
    [
        (0, 1080, 24, 24),
        (1921, 1080, 24, 24),
        (1920, 0, 24, 24),
        (1920, 1081, 24, 24),
        (1920, 1080, 0, 24),
        (1920, 1080, 24, 0),
        (1920, 1080, 24, 31),
    ],
)
def test_adapter_rejects_invalid_geometry_or_frame_contract(width, height, num_frames, fps):
    with pytest.raises(ValueError):
        build_zoompan_filter(width, height, num_frames, fps, CameraMotion.NONE)


@pytest.mark.parametrize("camera", ["zoom-in", "ZOOM-IN", "zoom_in", "", None, "orbit"])
def test_adapter_fails_closed_on_unknown_camera_motion(camera):
    with pytest.raises(ImageMotionError, match="unsupported camera motion"):
        build_zoompan_filter(1920, 1080, 24, 24, camera)


def test_single_frame_zoom_in_is_safe_and_exactly_one_frame_requested():
    vf = build_zoompan_filter(1080, 1920, 1, 24, CameraMotion.ZOOM_IN)
    assert "s=1080x1920" in vf
    assert "fps=24" in vf


def test_adapter_has_no_independent_aspect_ratio_preset():
    import video_studio.image_motion as adapter
    assert not hasattr(adapter, "OUTPUT_SIZES")

def test_image_motion_run_converts_command_timeout_to_structured_error(monkeypatch):
    import video_studio.image_motion as adapter
    from video_studio.process_runner import CommandTimeoutError

    def timeout(*args, **kwargs):
        raise CommandTimeoutError(["ffmpeg", "-version"], 3.0, stderr="hung")

    monkeypatch.setattr(adapter, "run_command", timeout)
    with pytest.raises(ImageMotionError, match="subprocess_timeout"):
        adapter._run(["ffmpeg", "-version"], timeout_seconds=3.0)

def test_encoder_discovery_timeout_is_classified_as_preflight_blocked(monkeypatch):
    import video_studio.image_motion as adapter

    monkeypatch.setattr(
        adapter, "_run",
        lambda *args, **kwargs: (_ for _ in ()).throw(ImageMotionError("subprocess_timeout")),
    )
    with pytest.raises(adapter.ImageMotionPreflightError, match="image_motion_tool_preflight_failed"):
        adapter._available_encoders("ffmpeg")


def test_missing_h264_encoder_is_a_preflight_blocker():
    import video_studio.image_motion as adapter
    with pytest.raises(adapter.ImageMotionPreflightError, match="libx264 unavailable"):
        select_video_encoder({"mpeg4", "aac"})
