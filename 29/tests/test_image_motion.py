import pytest

from video_studio.image_motion import (
    ImageMotionError,
    OUTPUT_SIZES,
    build_zoompan_filter,
    select_video_encoder,
)


def test_encoder_prefers_h264_when_available():
    assert select_video_encoder({"mpeg4", "libx264"}) == "libx264"


def test_encoder_falls_back_to_mpeg4():
    assert select_video_encoder({"mpeg4"}) == "mpeg4"


def test_encoder_fails_closed_without_supported_encoder():
    with pytest.raises(ImageMotionError, match="No supported video encoder"):
        select_video_encoder({"aac", "png"})


@pytest.mark.parametrize("ratio,size", list(OUTPUT_SIZES.items()))
def test_output_ratios_are_explicit(ratio, size):
    assert len(size) == 2
    assert all(value > 0 for value in size)


@pytest.mark.parametrize("camera", ["zoom_in", "zoom_out", "pan_left", "pan_right", "static"])
def test_camera_motion_filter_is_generated(camera):
    vf = build_zoompan_filter(720, 1280, 10, 24, camera)
    assert "zoompan=" in vf
    assert "s=720x1280" in vf
    assert "format=yuv420p" in vf


def test_unsupported_camera_rejected():
    with pytest.raises(ValueError, match="unsupported camera"):
        build_zoompan_filter(720, 1280, 10, 24, "orbit")
