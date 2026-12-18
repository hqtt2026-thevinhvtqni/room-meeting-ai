from pathlib import Path

import pytest

from video_studio.models import JobState, VideoBrief, VideoProject
from video_studio.storyboard import BoundAsset, BoundShot, BoundStoryboard, CameraMotion
import video_studio.pipeline as pipeline


def _bound_storyboard(tmp_path: Path, *, audio_required: bool) -> BoundStoryboard:
    asset = tmp_path / "still.jpg"
    asset.write_bytes(b"bound local image fixture")
    import hashlib
    digest = hashlib.sha256(asset.read_bytes()).hexdigest()
    shot = BoundShot(
        shot_id="shot-01",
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
    return BoundStoryboard(
        project_id="pipeline-test",
        aspect_ratio="16:9",
        width=1920,
        height=1080,
        fps=24,
        video_codec="h264",
        audio_codec="aac",
        shots=(shot,),
        timeline_duration_seconds=1.0,
        audio_required=audio_required,
    )


@pytest.mark.parametrize("audio_required", [True, False])
def test_bound_storyboard_pipeline_passes_same_contract_to_renderer_and_qc(
    tmp_path: Path, monkeypatch, audio_required: bool
):
    storyboard = _bound_storyboard(tmp_path, audio_required=audio_required)
    project = VideoProject(
        project_id=storyboard.project_id,
        brief=VideoBrief("Pipeline test", "Offline storyboard", duration_seconds=5),
    )
    calls = []

    def fake_render(received_project, received_storyboard, output_dir):
        calls.append(("render", received_storyboard))
        assert received_project is project
        assert received_storyboard is storyboard
        assert Path(output_dir) == tmp_path / "render"
        received_project.artifacts["final_video"] = str(tmp_path / "final.mp4")
        received_project.evidence.append({
            "event": "render_complete_pending_qc",
            "run_id": "test-run",
            "output_dir": str(output_dir),
            "path": str(tmp_path / "final.mp4"),
            "temp_policy": "cleanup_on_exit; successful_final_retained",
        })
        received_project.state = JobState.QC_PENDING
        return Path(received_project.artifacts["final_video"])

    def fake_qc(received_project, received_storyboard):
        calls.append(("qc", received_storyboard))
        assert received_project is project
        assert received_storyboard is storyboard
        assert received_storyboard.audio_required is audio_required
        received_project.evidence.append({
            "event": "qc_result",
            "mode": "slice_05b",
            "qc_passed": True,
            "pass": True,
            "verified": {"video_codec": "h264", "decoded_frames": 24},
            "failures": [],
        })
        received_project.state = JobState.READY_FOR_REVIEW
        return received_project

    monkeypatch.setattr(pipeline, "render_storyboard", fake_render)
    monkeypatch.setattr(pipeline, "run_storyboard_qc", fake_qc)

    result = pipeline.run_bound_storyboard_pipeline(
        project, storyboard, tmp_path / "render"
    )

    assert result is project
    assert [name for name, _ in calls] == ["render", "qc"]
    assert calls[0][1] is calls[1][1] is storyboard
    assert project.state == JobState.READY_FOR_REVIEW
    assert project.evidence[-2]["qc_passed"] is True
    summary = project.evidence[-1]
    assert summary["event"] == "bound_storyboard_pipeline_result"
    assert summary["binding"]["status"] == "BOUND"
    assert summary["binding"]["audio_required"] is audio_required
    assert summary["render"]["run_id"] == "test-run"
    assert summary["render"]["status"] == "COMPLETED"
    assert summary["qc"]["status"] == "PASSED"
    assert summary["qc"]["actual"]["decoded_frames"] == 24
    assert summary["qc"]["failures"] == []


def test_bound_storyboard_pipeline_rejects_project_id_mismatch(tmp_path: Path):
    storyboard = _bound_storyboard(tmp_path, audio_required=True)
    project = VideoProject(
        project_id="different-project",
        brief=VideoBrief("Pipeline test", "Offline storyboard", duration_seconds=5),
    )
    with pytest.raises(ValueError, match="project_id must match"):
        pipeline.run_bound_storyboard_pipeline(project, storyboard, tmp_path / "render")


def test_bound_storyboard_pipeline_does_not_call_qc_after_render_failure(
    tmp_path: Path, monkeypatch
):
    storyboard = _bound_storyboard(tmp_path, audio_required=True)
    project = VideoProject(
        project_id=storyboard.project_id,
        brief=VideoBrief("Pipeline test", "Offline storyboard", duration_seconds=5),
    )

    def fail_render(received_project, received_storyboard, output_dir):
        received_project.state = JobState.FAILED
        received_project.evidence.append({
            "event": "render_failed",
            "criterion": "asset_integrity",
            "reason": "bound_asset_missing_or_hash_mismatch",
            "actual": "HASH_MISMATCH",
            "expected": "all_bound_assets_exist_and_match_sha256",
        })
        raise RuntimeError("render blocked by asset integrity")

    monkeypatch.setattr(pipeline, "render_storyboard", fail_render)
    monkeypatch.setattr(
        pipeline, "run_storyboard_qc",
        lambda *_: pytest.fail("QC must not run after render failure"),
    )

    with pytest.raises(RuntimeError, match="asset integrity"):
        pipeline.run_bound_storyboard_pipeline(project, storyboard, tmp_path / "render")
    assert project.state == JobState.FAILED
    assert project.evidence[-1]["criterion"] == "asset_integrity"



def test_pipeline_asset_hash_failure_stops_before_tool_lookup_and_qc(tmp_path: Path, monkeypatch):
    import video_studio.storyboard_renderer as renderer

    storyboard = _bound_storyboard(tmp_path, audio_required=True)
    Path(storyboard.shots[0].primary_asset.path).write_bytes(b"mutated after bind")
    project = VideoProject(
        project_id=storyboard.project_id,
        brief=VideoBrief("Pipeline test", "Offline storyboard", duration_seconds=5),
    )
    prior_final = tmp_path / "prior-run.mp4"
    prior_final.write_bytes(b"prior successful output")
    project.artifacts["final_video"] = str(prior_final)
    monkeypatch.setattr(
        renderer.shutil, "which",
        lambda name: pytest.fail("FFmpeg/FFprobe lookup must not occur after hash failure"),
    )
    monkeypatch.setattr(
        pipeline, "run_storyboard_qc",
        lambda *_: pytest.fail("QC must not run after asset-integrity failure"),
    )

    with pytest.raises(Exception, match="asset_integrity_preflight_failed"):
        pipeline.run_bound_storyboard_pipeline(project, storyboard, tmp_path / "render")

    assert project.state == JobState.FAILED
    assert not (tmp_path / "render").exists()
    assert "final_video" not in project.artifacts
    assert prior_final.is_file()  # historical output is retained but not eligible for this run
    render_failure = next(
        item for item in project.evidence if item.get("stage") == "asset_integrity_preflight"
    )
    assert {key: render_failure[key] for key in ("criterion", "reason", "actual", "expected")} == {
        "criterion": "asset_integrity",
        "reason": "bound_asset_missing_or_hash_mismatch",
        "actual": render_failure["actual"],
        "expected": "all_bound_assets_exist_and_match_sha256",
    }
    summary = project.evidence[-1]
    assert summary["event"] == "bound_storyboard_pipeline_result"
    assert summary["render"]["status"] == "FAILED"
    assert summary["qc"]["status"] == "NOT_RUN"
    assert summary["qc"]["failures"] == []


def test_legacy_pipeline_entrypoints_keep_old_signatures_and_evidence_shape(
    tmp_path: Path, monkeypatch
):
    project = VideoProject(
        project_id="legacy-project",
        brief=VideoBrief("Legacy", "Legacy flow", duration_seconds=17),
    )
    calls = []

    def fake_render(received_project, output_dir):
        calls.append(("render", received_project, output_dir))
        received_project.evidence.append({"event": "legacy_render", "duration": 17})
        return None

    def fake_qc(received_project):
        calls.append(("qc", received_project))
        received_project.evidence.append({
            "event": "legacy_qc",
            "expected_duration": received_project.brief.duration_seconds,
        })
        return received_project

    monkeypatch.setattr(pipeline, "render_project", fake_render)
    monkeypatch.setattr(pipeline, "run_qc", fake_qc)

    assert pipeline.run_render(project, tmp_path / "legacy") is project
    assert pipeline.run_quality_gate(project) is project
    assert [item[0] for item in calls] == ["render", "qc"]
    assert project.evidence == [
        {"event": "legacy_render", "duration": 17},
        {"event": "legacy_qc", "expected_duration": 17},
    ]
    assert all("binding" not in item and "qc_passed" not in item for item in project.evidence)


def test_legacy_qc_uses_brief_duration_not_slice_05b_timeline(tmp_path: Path, monkeypatch):
    import video_studio.qc as qc

    final = tmp_path / "legacy-final.mp4"
    final.write_bytes(b"x" * 256)
    project = VideoProject(
        project_id="legacy-qc",
        brief=VideoBrief("Legacy", "Legacy QC", duration_seconds=17),
    )
    project.artifacts["final_video"] = str(final)
    project.state = JobState.QC_PENDING
    monkeypatch.setattr(qc, "ffprobe_json", lambda path: {
        "format": {"duration": "17.0"},
        "streams": [{"codec_type": "video"}],
    })

    qc.run_qc(project)

    assert project.state == JobState.READY_FOR_REVIEW
    assert project.evidence[-1]["expected"] == 17.0
    assert project.evidence[-1]["duration"] == 17.0



def test_pipeline_qc_failure_is_recorded_separately_from_render_failure(
    tmp_path: Path, monkeypatch
):
    storyboard = _bound_storyboard(tmp_path, audio_required=True)
    project = VideoProject(
        project_id=storyboard.project_id,
        brief=VideoBrief("Pipeline test", "Offline storyboard", duration_seconds=5),
    )

    def fake_render(received_project, received_storyboard, output_dir):
        received_project.artifacts["final_video"] = str(tmp_path / "rendered.mp4")
        received_project.evidence.append({
            "event": "render_complete_pending_qc",
            "run_id": "qc-failure-run",
            "output_dir": str(output_dir),
            "path": str(tmp_path / "rendered.mp4"),
            "temp_policy": "cleanup_on_exit; successful_final_retained",
        })
        received_project.state = JobState.QC_PENDING

    def fake_qc(received_project, received_storyboard):
        assert received_storyboard is storyboard
        received_project.evidence.append({
            "event": "qc_result",
            "mode": "slice_05b",
            "qc_passed": False,
            "verified": {"video_codec": None},
            "failures": [{
                "criterion": "codec",
                "reason": "video_codec_mismatch",
                "actual": "hevc",
                "expected": "h264",
            }],
        })
        received_project.state = JobState.FAILED
        return received_project

    monkeypatch.setattr(pipeline, "render_storyboard", fake_render)
    monkeypatch.setattr(pipeline, "run_storyboard_qc", fake_qc)

    result = pipeline.run_bound_storyboard_pipeline(
        project, storyboard, tmp_path / "render"
    )

    assert result.state == JobState.FAILED
    summary = project.evidence[-1]
    assert summary["render"]["status"] == "COMPLETED"
    assert summary["qc"]["status"] == "FAILED"
    assert summary["qc"]["qc_passed"] is False
    assert summary["qc"]["failures"] == [{
        "criterion": "codec",
        "reason": "video_codec_mismatch",
        "actual": "hevc",
        "expected": "h264",
    }]
