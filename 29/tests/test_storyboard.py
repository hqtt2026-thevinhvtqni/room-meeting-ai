import hashlib
from pathlib import Path

import pytest

from video_studio.storyboard import (
    StoryboardError,
    _sha256_file,
    bind_storyboard,
    verify_bound_assets,
)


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



@pytest.mark.parametrize("duration", [float("nan"), float("inf"), float("-inf"), 0, -3])
def test_binder_rejects_non_finite_or_non_positive_duration(tmp_path: Path, duration):
    (tmp_path / "hero.jpg").write_bytes(b"x")
    data = make_storyboard()
    data["storyboard"][0]["duration_seconds"] = duration
    with pytest.raises(StoryboardError, match="finite positive"):
        bind_storyboard(data, tmp_path)


@pytest.mark.parametrize("fps", [0, -1, float("nan"), float("inf"), 31])
def test_binder_rejects_invalid_fps(tmp_path: Path, fps):
    (tmp_path / "hero.jpg").write_bytes(b"x")
    data = make_storyboard()
    data["render"]["fps"] = fps
    with pytest.raises(StoryboardError, match="render.fps"):
        bind_storyboard(data, tmp_path)


def test_binder_normalizes_frame_count_and_effective_timeline(tmp_path: Path):
    (tmp_path / "hero.jpg").write_bytes(b"x")
    data = make_storyboard()
    data["brief"]["duration_seconds"] = 16.5
    data["storyboard"] = [
        {
            "shot_id": "shot-06", "duration_seconds": 6,
            "primary_asset": {"type": "image", "path": "hero.jpg"},
            "camera_motion": "none", "transition_out": "cut",
        },
        {
            "shot_id": "shot-08", "duration_seconds": 8,
            "primary_asset": {"type": "image", "path": "hero.jpg"},
            "camera_motion": "none", "transition_out": "cut",
        },
        {
            "shot_id": "shot-025", "duration_seconds": 2.5,
            "primary_asset": {"type": "image", "path": "hero.jpg"},
            "camera_motion": "none", "transition_out": "cut",
        },
    ]
    bound = bind_storyboard(data, tmp_path)
    assert [shot.num_frames for shot in bound.shots] == [144, 192, 60]
    assert [shot.effective_duration_seconds for shot in bound.shots] == [6, 8, 2.5]
    assert bound.timeline_duration_seconds == sum(
        shot.num_frames for shot in bound.shots
    ) / bound.fps


def test_binder_computes_chunked_sha256(tmp_path: Path):
    asset = tmp_path / "large.bin"
    payload = bytes(range(256)) * 37
    asset.write_bytes(payload)
    assert _sha256_file(asset, chunk_size=64) == hashlib.sha256(payload).hexdigest()


def test_pre_render_recheck_detects_asset_modified_after_bind(tmp_path: Path):
    asset = tmp_path / "hero.jpg"
    asset.write_bytes(b"original asset")
    bound = bind_storyboard(make_storyboard(), tmp_path)
    asset.write_bytes(b"modified asset")
    with pytest.raises(StoryboardError, match="HASH_MISMATCH before render"):
        verify_bound_assets(bound, chunk_size=4)


def test_audio_required_must_be_explicit_boolean_when_supplied(tmp_path: Path):
    (tmp_path / "hero.jpg").write_bytes(b"x")
    data = make_storyboard()
    data["render"]["audio_required"] = "yes"
    with pytest.raises(StoryboardError, match="audio_required"):
        bind_storyboard(data, tmp_path)


def test_audio_required_can_be_disabled(tmp_path: Path):
    (tmp_path / "hero.jpg").write_bytes(b"x")
    data = make_storyboard()
    data["render"]["audio_required"] = False
    bound = bind_storyboard(data, tmp_path)
    assert bound.audio_required is False



def test_brief_duration_contract_uses_declared_seconds_not_rounded_timeline(tmp_path: Path):
    (tmp_path / "hero.jpg").write_bytes(b"x")
    data = make_storyboard()
    data["brief"]["duration_seconds"] = 2.51
    data["storyboard"][0]["duration_seconds"] = 2.51
    bound = bind_storyboard(data, tmp_path)
    assert bound.shots[0].num_frames == 60
    assert bound.shots[0].effective_duration_seconds == 2.5
    assert bound.timeline_duration_seconds == 2.5



def test_audio_required_defaults_to_true_for_legacy_manifests(tmp_path: Path):
    (tmp_path / "hero.jpg").write_bytes(b"x")
    data = make_storyboard()
    assert "audio_required" not in data["render"]
    bound = bind_storyboard(data, tmp_path)
    assert bound.audio_required is True
