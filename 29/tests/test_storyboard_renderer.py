from pathlib import Path

import pytest

from video_studio.models import JobState, VideoBrief, VideoProject
from video_studio.storyboard import BoundAsset, BoundShot, BoundStoryboard, CameraMotion, verify_bound_assets
from video_studio.storyboard_renderer import (
    AUDIO_SAMPLE_RATE,
    _audio_input_and_filter,
    _stream_signature,
    render_storyboard,
    StoryboardRenderError,
)


def _bound_storyboard(tmp_path: Path, *, audio_required=True, shot_count=1):
    asset = tmp_path / "still.jpg"
    asset.write_bytes(b"still-image-fixture")
    import hashlib
    digest = hashlib.sha256(asset.read_bytes()).hexdigest()
    shots = tuple(
        BoundShot(
            shot_id=f"shot-{i + 1}",
            duration_seconds=1.0,
            num_frames=24,
            effective_duration_seconds=1.0,
            narration="",
            caption="",
            primary_asset=BoundAsset("image", str(asset), digest, asset.stat().st_size),
            camera_motion=CameraMotion.NONE,
            audio_asset=None,
            transition_out="cut",
        )
        for i in range(shot_count)
    )
    return BoundStoryboard(
        project_id="unit-test",
        aspect_ratio="16:9",
        width=1920,
        height=1080,
        fps=24,
        video_codec="h264",
        audio_codec="aac",
        shots=shots,
        timeline_duration_seconds=float(shot_count),
        audio_required=audio_required,
    )


def _metadata(*, audio=True, width=1920):
    streams = [{
        "codec_type": "video",
        "codec_name": "h264",
        "width": width,
        "height": 1080,
        "sample_aspect_ratio": "1:1",
        "pix_fmt": "yuv420p",
        "avg_frame_rate": "24/1",
        "nb_read_frames": "24",
    }]
    if audio:
        streams.append({
            "codec_type": "audio",
            "codec_name": "aac",
            "sample_rate": str(AUDIO_SAMPLE_RATE),
            "channels": 2,
            "channel_layout": "stereo",
        })
    return {"streams": streams}


def test_stream_signature_accepts_matching_h264_and_aac():
    signature = _stream_signature(_metadata(), audio_required=True)
    assert signature[:6] == ("h264", 1920, 1080, "1:1", "yuv420p", 24.0)
    assert signature[6] == ("aac", "48000", 2, "stereo")


def test_stream_signature_rejects_missing_required_audio():
    with pytest.raises(StoryboardRenderError, match="audio_stream_count"):
        _stream_signature(_metadata(audio=False), audio_required=True)


def test_stream_signature_rejects_mismatched_video_contract():
    with pytest.raises(StoryboardRenderError, match="video_parameters_invalid"):
        _stream_signature(_metadata(width=1280), audio_required=True)


def test_audio_input_is_finite_silent_aac_source_per_shot(tmp_path: Path):
    storyboard = _bound_storyboard(tmp_path)
    args, filt = _audio_input_and_filter(storyboard.shots[0], 1.0)
    assert args[:4] == ["-f", "lavfi", "-t", "1.000000000"]
    assert f"anullsrc=r={AUDIO_SAMPLE_RATE}:cl=stereo" in args
    assert "apad,atrim=duration=1.000000000" in filt


def test_audio_input_uses_bound_audio_asset_when_present(tmp_path: Path):
    storyboard = _bound_storyboard(tmp_path)
    shot = storyboard.shots[0]
    audio_path = tmp_path / "voice.wav"
    audio_path.write_bytes(b"audio")
    from dataclasses import replace
    shot = replace(
        shot,
        audio_asset=BoundAsset("audio", str(audio_path), "0" * 64, 5),
    )
    args, filt = _audio_input_and_filter(shot, shot.effective_duration_seconds)
    assert args == ["-i", str(audio_path)]
    assert "aresample=48000" in filt


def test_asset_integrity_failure_stops_before_tool_lookup_or_render(tmp_path: Path, monkeypatch):
    import video_studio.storyboard_renderer as renderer
    storyboard = _bound_storyboard(tmp_path)
    Path(storyboard.shots[0].primary_asset.path).write_bytes(b"changed")
    project = VideoProject("unit-test", VideoBrief("title", "goal", 5))
    monkeypatch.setattr(renderer.shutil, "which", lambda name: pytest.fail("tool lookup must not occur"))
    with pytest.raises(StoryboardRenderError, match="asset_integrity_preflight_failed"):
        render_storyboard(project, storyboard, tmp_path / "out")
    assert project.state == JobState.FAILED
    assert project.evidence[-1]["stage"] == "asset_integrity_preflight"
    assert project.evidence[-1]["criterion"] == "asset_integrity"
    assert project.evidence[-1]["reason"] == "bound_asset_missing_or_hash_mismatch"
    assert project.evidence[-1]["actual"]
    assert project.evidence[-1]["expected"] == "all_bound_assets_exist_and_match_sha256"
    assert not (tmp_path / "out").exists()


def test_render_storyboard_checks_each_clip_then_concat_and_records_pending_qc(
    tmp_path: Path, monkeypatch
):
    import video_studio.storyboard_renderer as renderer
    storyboard = _bound_storyboard(tmp_path, shot_count=2)
    project = VideoProject("unit-test", VideoBrief("title", "goal", 5))
    monkeypatch.setattr(renderer.shutil, "which", lambda name: f"/fake/{name}")

    def fake_render_one(ffmpeg, ffprobe, bound, shot, work_dir):
        clip = work_dir / f"{shot.shot_id}.mp4"
        clip.write_bytes(b"clip")
        return clip, _metadata()

    def fake_run(args):
        # Only concat is expected to be run by this unit test: shot rendering
        # is mocked, while the final output existence/hash path remains real.
        assert "-f" in args and "concat" in args
        Path(args[-1]).write_bytes(b"final-mp4-fixture")
        class Result:
            returncode = 0
            stdout = ""
            stderr = ""
        return Result()

    monkeypatch.setattr(renderer, "_render_one_shot", fake_render_one)
    monkeypatch.setattr(renderer, "_run", fake_run)
    result = render_storyboard(project, storyboard, tmp_path / "out")
    assert result.is_file()
    assert project.state == JobState.QC_PENDING
    assert project.artifacts["final_video"] == str(result)
    assert project.evidence[-1]["event"] == "render_complete_pending_qc"
    assert project.evidence[-1]["expected_frames"] == 48
    assert project.evidence[-1]["qc_status"] == "NOT_RUN"
    assert not list((tmp_path / "out").glob(".work29-*"))


def test_render_storyboard_fails_closed_when_clip_streams_differ(tmp_path: Path, monkeypatch):
    import video_studio.storyboard_renderer as renderer
    storyboard = _bound_storyboard(tmp_path, shot_count=2)
    project = VideoProject("unit-test", VideoBrief("title", "goal", 5))
    monkeypatch.setattr(renderer.shutil, "which", lambda name: f"/fake/{name}")
    calls = {"count": 0}

    def fake_render_one(ffmpeg, ffprobe, bound, shot, work_dir):
        calls["count"] += 1
        clip = work_dir / f"{shot.shot_id}.mp4"
        clip.write_bytes(b"clip")
        return clip, _metadata(width=1920 if calls["count"] == 1 else 1280)

    monkeypatch.setattr(renderer, "_render_one_shot", fake_render_one)
    monkeypatch.setattr(renderer, "_run", lambda args: pytest.fail("concat must not run"))
    with pytest.raises(StoryboardRenderError, match="concat_stream_parameters_mismatch"):
        render_storyboard(project, storyboard, tmp_path / "out")
    assert project.state == JobState.FAILED
    assert project.evidence[-1]["stage"] == "shot_render_or_concat"



def test_each_render_uses_unique_final_path_and_cleans_temp_files(tmp_path: Path, monkeypatch):
    import video_studio.storyboard_renderer as renderer
    from dataclasses import replace

    storyboard = replace(_bound_storyboard(tmp_path), project_id="../../unsafe-project-id")
    project = VideoProject(storyboard.project_id, VideoBrief("title", "goal", 5))
    output_dir = tmp_path / "isolated-output"
    monkeypatch.setattr(renderer.shutil, "which", lambda name: f"/fake/{name}")

    def fake_render_one(ffmpeg, ffprobe, bound, shot, work_dir):
        clip = work_dir / "safe-clip.mp4"
        clip.write_bytes(b"clip")
        return clip, _metadata()

    def fake_run(args):
        Path(args[-1]).write_bytes(b"final-" + str(len(list(output_dir.glob("render-*.mp4")))).encode())
        class Result:
            returncode = 0
            stdout = ""
            stderr = ""
        return Result()

    monkeypatch.setattr(renderer, "_render_one_shot", fake_render_one)
    monkeypatch.setattr(renderer, "_run", fake_run)

    first = render_storyboard(project, storyboard, output_dir)
    first_bytes = first.read_bytes()
    second = render_storyboard(project, storyboard, output_dir)

    assert first != second
    assert first.parent == output_dir.resolve()
    assert second.parent == output_dir.resolve()
    assert first.is_file() and second.is_file()
    assert first.read_bytes() == first_bytes
    assert project.artifacts["final_video"] == str(second)
    render_events = [
        item for item in project.evidence
        if item.get("event") == "render_complete_pending_qc"
    ]
    assert len(render_events) == 2
    assert render_events[0]["run_id"] != render_events[1]["run_id"]
    assert all(item["temp_dir_removed"] is True for item in render_events)
    assert all(item["temp_policy"] == "cleanup_on_exit; successful_final_retained" for item in render_events)
    assert not list(output_dir.glob(".work29-*"))


def test_failed_render_records_cleanup_policy_and_removes_partial_final(
    tmp_path: Path, monkeypatch
):
    import video_studio.storyboard_renderer as renderer
    storyboard = _bound_storyboard(tmp_path)
    project = VideoProject("unit-test", VideoBrief("title", "goal", 5))
    monkeypatch.setattr(renderer.shutil, "which", lambda name: f"/fake/{name}")

    def fake_render_one(ffmpeg, ffprobe, bound, shot, work_dir):
        clip = work_dir / "clip.mp4"
        clip.write_bytes(b"clip")
        return clip, _metadata()

    def fail_concat(args):
        Path(args[-1]).write_bytes(b"partial-output")
        raise StoryboardRenderError("simulated concat failure")

    monkeypatch.setattr(renderer, "_render_one_shot", fake_render_one)
    monkeypatch.setattr(renderer, "_run", fail_concat)

    with pytest.raises(StoryboardRenderError, match="simulated concat failure"):
        render_storyboard(project, storyboard, tmp_path / "failed-output")

    failure = project.evidence[-1]
    assert project.state == JobState.FAILED
    assert failure["run_id"]
    assert failure["temp_dir_removed"] is True
    assert failure["temp_policy"] == "cleanup_on_exit; incomplete_outputs_removed"
    assert not list((tmp_path / "failed-output").glob("render-*.mp4"))
    assert not list((tmp_path / "failed-output").glob(".work29-*"))



def test_output_directory_creation_error_is_structured_render_failure(tmp_path: Path, monkeypatch):
    import video_studio.storyboard_renderer as renderer

    storyboard = _bound_storyboard(tmp_path)
    project = VideoProject("unit-test", VideoBrief("title", "goal", 5))
    output_blocker = tmp_path / "not-a-directory"
    output_blocker.write_text("blocker", encoding="utf-8")
    monkeypatch.setattr(renderer.shutil, "which", lambda name: f"/fake/{name}")

    with pytest.raises(FileExistsError):
        render_storyboard(project, storyboard, output_blocker)

    failure = project.evidence[-1]
    assert project.state == JobState.FAILED
    assert failure["event"] == "render_failed"
    assert failure["run_id"]
    assert failure["output_dir"] == str(output_blocker)
    assert failure["temp_policy"] == "cleanup_on_exit; incomplete_outputs_removed"

def test_renderer_run_converts_command_timeout_to_structured_error(monkeypatch):
    import video_studio.storyboard_renderer as renderer
    from video_studio.process_runner import CommandTimeoutError

    def timeout(*args, **kwargs):
        raise CommandTimeoutError(["ffmpeg", "-version"], 4.0, stderr="hung")

    monkeypatch.setattr(renderer, "run_command", timeout)
    with pytest.raises(StoryboardRenderError, match="subprocess_timeout"):
        renderer._run(["ffmpeg", "-version"], timeout_seconds=4.0)

def test_image_motion_preflight_timeout_is_recorded_as_blocked(tmp_path: Path, monkeypatch):
    import video_studio.storyboard_renderer as renderer
    from video_studio.image_motion import ImageMotionPreflightError

    storyboard = _bound_storyboard(tmp_path)
    project = VideoProject("unit-test", VideoBrief("title", "goal", 5))
    monkeypatch.setattr(renderer.shutil, "which", lambda name: f"/fake/{name}")
    monkeypatch.setattr(
        renderer, "_render_one_shot",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            ImageMotionPreflightError("image_motion_preflight_timeout")
        ),
    )

    with pytest.raises(ImageMotionPreflightError):
        render_storyboard(project, storyboard, tmp_path / "blocked-output")

    assert project.state == JobState.BLOCKED
    event = project.evidence[-1]
    assert event["event"] == "render_blocked"
    assert event["stage"] == "image_motion_tool_preflight"
    assert event["criterion"] == "tool_preflight_timeout"
    assert event["reason"] == "image_motion_preflight_timeout"
    assert event["actual"]
    assert event["expected"] == "local_tool_capability_preflight_completes_within_timeout"

def test_render_subprocess_timeout_is_failed_with_exact_evidence(tmp_path: Path, monkeypatch):
    import video_studio.storyboard_renderer as renderer

    storyboard = _bound_storyboard(tmp_path)
    project = VideoProject("unit-test", VideoBrief("title", "goal", 5))
    monkeypatch.setattr(renderer.shutil, "which", lambda name: f"/fake/{name}")
    monkeypatch.setattr(
        renderer, "_render_one_shot",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            StoryboardRenderError("subprocess_timeout timeout_seconds=300 command=ffmpeg")
        ),
    )

    with pytest.raises(StoryboardRenderError, match="subprocess_timeout"):
        render_storyboard(project, storyboard, tmp_path / "timeout-output")

    failure = project.evidence[-1]
    assert project.state == JobState.FAILED
    assert failure["event"] == "render_failed"
    assert failure["stage"] == "shot_render_or_concat"
    assert failure["criterion"] == "render_timeout"
    assert failure["reason"] == "subprocess_timeout"
    assert failure["actual"]
    assert failure["expected"] == "all_shots_normalized_and_concat_completed_within_timeout"
