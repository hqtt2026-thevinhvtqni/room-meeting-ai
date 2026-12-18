import hashlib
from pathlib import Path

import pytest

from video_studio.storyboard import StoryboardError, bind_storyboard


def make_storyboard(asset_name="hero.jpg", asset_type="image", camera="zoom-in"):
    return {
        "schema_version": "1.0",
        "project_id": "packing-sop-001",
        "brief": {"duration_seconds": 10, "aspect_ratio": "16:9"},
        "render": {"width": 1920, "height": 1080, "fps": 24,
                   "video_codec": "h264", "audio_codec": "aac"},
        "storyboard": [{
            "shot_id": "shot-01", "duration_seconds": 10,
            "narration": "Check the order.", "caption": "ORDER CHECK",
            "primary_asset": {"type": asset_type, "path": asset_name},
            "camera_motion": camera, "audio_asset": None,
            "transition_out": "cut"
        }]
    }


def test_binds_local_asset_and_calculates_sha256(tmp_path: Path):
    asset = tmp_path / "hero.jpg"
    asset.write_bytes(b"local-image-fixture")
    bound = bind_storyboard(make_storyboard(), tmp_path)
    assert bound.timeline_duration_seconds == 10
    assert bound.shots[0].primary_asset.sha256 == hashlib.sha256(asset.read_bytes()).hexdigest()
    assert bound.width == 1920 and bound.height == 1080


def test_rejects_dimensions_that_disagree_with_ratio(tmp_path: Path):
    (tmp_path / "hero.jpg").write_bytes(b"x")
    data = make_storyboard()
    data["render"]["width"] = 1080
    with pytest.raises(StoryboardError, match="dimensions"):
        bind_storyboard(data, tmp_path)


def test_rejects_video_with_camera_motion(tmp_path: Path):
    (tmp_path / "clip.mp4").write_bytes(b"video")
    data = make_storyboard("clip.mp4", "video", "pan-left")
    with pytest.raises(StoryboardError, match="video assets require"):
        bind_storyboard(data, tmp_path)


def test_rejects_path_traversal(tmp_path: Path):
    (tmp_path.parent / "outside.jpg").write_bytes(b"x")
    data = make_storyboard("../outside.jpg")
    with pytest.raises(StoryboardError, match="escapes asset root"):
        bind_storyboard(data, tmp_path)


def test_rejects_missing_asset(tmp_path: Path):
    with pytest.raises(StoryboardError, match="does not exist"):
        bind_storyboard(make_storyboard(), tmp_path)


def test_rejects_declared_hash_mismatch(tmp_path: Path):
    (tmp_path / "hero.jpg").write_bytes(b"x")
    data = make_storyboard()
    data["storyboard"][0]["primary_asset"]["sha256"] = "0" * 64
    with pytest.raises(StoryboardError, match="sha256 mismatch"):
        bind_storyboard(data, tmp_path)


def test_rejects_fade_until_overlap_renderer_exists(tmp_path: Path):
    (tmp_path / "hero.jpg").write_bytes(b"x")
    data = make_storyboard()
    data["storyboard"][0]["transition_out"] = "fade"
    with pytest.raises(StoryboardError, match="reserved"):
        bind_storyboard(data, tmp_path)


def test_rejects_duration_mismatch(tmp_path: Path):
    (tmp_path / "hero.jpg").write_bytes(b"x")
    data = make_storyboard()
    data["brief"]["duration_seconds"] = 11
    with pytest.raises(StoryboardError, match="sum of shot durations"):
        bind_storyboard(data, tmp_path)


def test_binds_audio_asset_with_audio_type(tmp_path: Path):
    (tmp_path / "hero.jpg").write_bytes(b"image")
    (tmp_path / "voice.wav").write_bytes(b"audio")
    data = make_storyboard()
    data["storyboard"][0]["audio_asset"] = {"type": "audio", "path": "voice.wav"}
    bound = bind_storyboard(data, tmp_path)
    assert bound.shots[0].audio_asset is not None
    assert bound.shots[0].audio_asset.asset_type == "audio"


def test_rejects_non_audio_asset_in_audio_slot(tmp_path: Path):
    (tmp_path / "hero.jpg").write_bytes(b"image")
    (tmp_path / "voice.mp3").write_bytes(b"audio")
    data = make_storyboard()
    data["storyboard"][0]["audio_asset"] = {"type": "image", "path": "voice.mp3"}
    with pytest.raises(StoryboardError, match="type must be audio"):
        bind_storyboard(data, tmp_path)


def test_accepts_video_only_with_none_camera_motion(tmp_path: Path):
    (tmp_path / "clip.mp4").write_bytes(b"video")
    data = make_storyboard("clip.mp4", "video", "none")
    bound = bind_storyboard(data, tmp_path)
    assert bound.shots[0].primary_asset.asset_type == "video"
    assert bound.shots[0].camera_motion == "none"
