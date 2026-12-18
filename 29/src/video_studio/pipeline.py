from __future__ import annotations
import json
from pathlib import Path
from .models import JobState, VideoBrief, VideoProject
from .planner import plan_shots
from .renderer import render_project
from .qc import run_qc, run_storyboard_qc
from .storyboard import BoundStoryboard
from .storyboard_renderer import render_storyboard

class MockProvider:
    """Deterministic test provider. Never spends credits or calls external services."""
    name = "mock"

    def generate_shot(self, project: VideoProject, shot_id: str, output_dir: Path) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / f"{shot_id}.mock.json"
        path.write_text(json.dumps({
            "provider": self.name,
            "project_id": project.project_id,
            "shot_id": shot_id,
            "note": "fixture only; not a video file"
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

class FailingProvider:
    name = "failing"
    def generate_shot(self, project: VideoProject, shot_id: str, output_dir: Path) -> Path:
        raise RuntimeError("simulated provider error")

def create_project(project_id: str, brief: VideoBrief) -> VideoProject:
    brief.validate()
    if brief.allow_paid_generation and brief.spend_limit_credits <= 0:
        raise ValueError("paid generation blocked: spend ceiling required")
    return VideoProject(project_id=project_id, brief=brief)

def plan_project(project: VideoProject) -> VideoProject:
    if project.state != JobState.DRAFT:
        raise ValueError(f"cannot plan project from state {project.state.value}")
    project.shots = plan_shots(project.brief)
    if sum(s.duration_seconds for s in project.shots) != project.brief.duration_seconds:
        raise RuntimeError("storyboard duration does not match brief")
    project.state = JobState.PLANNED
    project.evidence.append({"event": "planned", "shot_count": len(project.shots), "provider": "none"})
    return project

def run_mock_generation(project: VideoProject, output_dir: Path, provider=None) -> VideoProject:
    if project.state != JobState.PLANNED:
        raise ValueError(f"generation requires PLANNED state, got {project.state.value}")
    if project.brief.allow_paid_generation:
        raise RuntimeError("MVP mock runner refuses to enable paid provider calls")
    provider = provider or MockProvider()
    project.state = JobState.GENERATING
    try:
        for shot in project.shots:
            artifact = provider.generate_shot(project, shot.shot_id, output_dir)
            project.artifacts[shot.shot_id] = str(artifact)
        project.state = JobState.QC_PENDING
        project.evidence.append({"event": "mock_generation_complete", "artifact_count": len(project.artifacts)})
    except Exception as exc:
        project.state = JobState.FAILED
        project.evidence.append({"event": "generation_failed", "error_type": type(exc).__name__})
        raise
    return project

def run_render(project: VideoProject, output_dir: Path) -> VideoProject:
    render_project(project, output_dir)
    return project

def run_quality_gate(project: VideoProject) -> VideoProject:
    return run_qc(project)

def run_offline_e2e(project_id: str, brief: VideoBrief, output_dir: Path) -> VideoProject:
    """Brief -> plan -> mock gen -> ffmpeg render -> QC. No paid providers."""
    project = create_project(project_id, brief)
    plan_project(project)
    run_mock_generation(project, output_dir / "shots")
    run_render(project, output_dir / "render")
    run_quality_gate(project)
    return project


def _append_bound_pipeline_evidence(
    project: VideoProject,
    storyboard: BoundStoryboard,
    evidence_start: int,
) -> None:
    """Append a namespaced 05B summary without changing the legacy evidence list."""
    run_events = project.evidence[evidence_start:]
    render_event = next(
        (item for item in reversed(run_events)
         if item.get("event") in {"render_complete_pending_qc", "render_failed", "render_blocked"}),
        {},
    )
    qc_event = next(
        (item for item in reversed(run_events)
         if item.get("event") == "qc_result" and item.get("mode") == "slice_05b"),
        {},
    )
    render_status = (
        "COMPLETED" if render_event.get("event") == "render_complete_pending_qc"
        else "BLOCKED" if render_event.get("event") == "render_blocked"
        else "FAILED" if render_event.get("event") == "render_failed"
        else "NOT_STARTED"
    )
    qc_status = (
        "PASSED" if qc_event.get("qc_passed") is True
        else "FAILED" if qc_event.get("qc_passed") is False
        else "NOT_RUN"
    )
    expected = {
        "video_codec": storyboard.video_codec,
        "audio_codec": storyboard.audio_codec if storyboard.audio_required else None,
        "dimensions": f"{storyboard.width}x{storyboard.height}",
        "sar": "1:1",
        "timeline_duration_seconds": storyboard.timeline_duration_seconds,
        "duration_tolerance_seconds": 0.5,
        "pixel_format": "yuv420p",
        "decoded_frames": sum(shot.num_frames for shot in storyboard.shots),
    }
    project.evidence.append({
        "event": "bound_storyboard_pipeline_result",
        "mode": "slice_05b",
        "binding": {
            "status": "BOUND",
            "project_id": storyboard.project_id,
            "timeline_duration_seconds": storyboard.timeline_duration_seconds,
            "expected_frames": expected["decoded_frames"],
            "audio_required": storyboard.audio_required,
            "asset_count": sum(
                1 + (shot.audio_asset is not None) for shot in storyboard.shots
            ),
        },
        "render": {
            "status": render_status,
            "run_id": render_event.get("run_id"),
            "output_dir": render_event.get("output_dir"),
            "output_path": render_event.get("path"),
            "temp_policy": render_event.get("temp_policy", "cleanup_on_exit"),
            "error": render_event.get("actual") or render_event.get("reason"),
        },
        "qc": {
            "status": qc_status,
            "qc_passed": qc_event.get("qc_passed"),
            "actual": qc_event.get("verified", {}),
            "expected": expected,
            "failures": qc_event.get("failures", []),
        },
    })


def run_bound_storyboard_pipeline(
    project: VideoProject,
    storyboard: BoundStoryboard,
    output_dir: str | Path,
) -> VideoProject:
    """Run Slice-05B with one immutable bound contract shared by render and QC.

    Legacy run_render/run_quality_gate/run_offline_e2e remain separate and
    unchanged. The namespaced summary is appended as an additional evidence
    event, preserving the historical list-shaped evidence contract.
    """
    if project.project_id != storyboard.project_id:
        raise ValueError("project_id must match the bound storyboard project_id")
    if project.state not in {JobState.DRAFT, JobState.PLANNED}:
        raise ValueError(
            f"bound storyboard pipeline requires DRAFT or PLANNED, got {project.state.value}"
        )

    evidence_start = len(project.evidence)
    try:
        # Renderer verifies every bound hash before tool lookup, output/temp
        # creation, or FFmpeg. A failure short-circuits QC.
        render_storyboard(project, storyboard, output_dir)
    except Exception:
        if project.state not in {JobState.BLOCKED, JobState.FAILED}:
            project.state = JobState.FAILED
        _append_bound_pipeline_evidence(project, storyboard, evidence_start)
        raise

    try:
        # Pass the exact same immutable BoundStoryboard instance used for render.
        run_storyboard_qc(project, storyboard)
    except Exception:
        if project.state not in {JobState.BLOCKED, JobState.FAILED}:
            project.state = JobState.FAILED
        _append_bound_pipeline_evidence(project, storyboard, evidence_start)
        raise

    _append_bound_pipeline_evidence(project, storyboard, evidence_start)
    return project
