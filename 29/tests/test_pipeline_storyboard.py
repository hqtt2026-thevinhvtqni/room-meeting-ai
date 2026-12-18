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
    assert project.evidence[-1]["qc_passed"] is True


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
