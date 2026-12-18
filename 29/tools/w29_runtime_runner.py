"""Offline Work29 runtime runner for the Slice-05B smoke matrix.

This script is source-only until separately authorized on the target machine.
It never calls paid providers, Core, MCP, or network APIs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import sys
sys.dont_write_bytecode = True
from datetime import datetime, timedelta, timezone
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from video_studio.models import JobState, VideoBrief
from video_studio.pipeline import create_project, run_bound_storyboard_pipeline
from video_studio.process_runner import run_command
from video_studio.storyboard import load_and_bind_storyboard
from runtime_path_safety import SymlinkPathError, assert_no_symlink_in_chain

UTC7 = timezone(timedelta(hours=7))
MODES = {"smoke-a": True, "smoke-b": False, "negative-sha256": True}


def _timestamp() -> str:
    return datetime.now(UTC7).isoformat(timespec="seconds")


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_ppm(path: Path, width: int = 320, height: int = 180) -> None:
    header = f"P6\n{width} {height}\n255\n".encode("ascii")
    pixels = bytearray()
    for y in range(height):
        for x in range(width):
            pixels.extend(((x * 255 // max(width - 1, 1)), (y * 255 // max(height - 1, 1)), 96))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(header + pixels)


def _validate_git_checkout(
    checkout: Path, expected_head: str, expected_main_snapshot: dict | None = None
) -> dict:
    branch = run_command(
        ["git", "-C", str(checkout), "symbolic-ref", "--quiet", "--short", "HEAD"],
        timeout_seconds=30,
    )
    head = run_command(["git", "-C", str(checkout), "rev-parse", "HEAD"], timeout_seconds=30)
    work_ref = run_command(
        ["git", "-C", str(checkout), "rev-parse", "--verify", "refs/heads/work/29-hqtt-ai-video-studio"],
        timeout_seconds=30,
    )
    status = run_command(
        ["git", "-C", str(checkout), "status", "--porcelain=v1", "--untracked-files=all"],
        timeout_seconds=30,
    )
    main_snapshot = None
    if expected_main_snapshot is not None:
        local_main = run_command(
            ["git", "-C", str(checkout), "rev-parse", "--verify", "refs/heads/main"],
            timeout_seconds=30,
        )
        origin_main = run_command(
            ["git", "-C", str(checkout), "rev-parse", "--verify", "refs/remotes/origin/main"],
            timeout_seconds=30,
        )
        main_snapshot = {
            "refs_heads_main": local_main.stdout.strip() if local_main.returncode == 0 else None,
            "refs_remotes_origin_main": origin_main.stdout.strip() if origin_main.returncode == 0 else None,
        }
        if (
            local_main.returncode != 0 or origin_main.returncode != 0
            or main_snapshot != expected_main_snapshot
        ):
            raise PermissionError("main refs changed or became unavailable since preflight")
    branch_name = branch.stdout.strip() if branch.returncode == 0 else None
    head_sha = head.stdout.strip()
    if branch_name != "work/29-hqtt-ai-video-studio":
        raise PermissionError("runtime checkout is not on the authorized Work29 branch")
    if head.returncode != 0 or work_ref.returncode != 0 or head_sha != expected_head or work_ref.stdout.strip() != expected_head:
        raise PermissionError("runtime checkout HEAD does not match the approved HEAD")
    if status.returncode != 0 or status.stdout.strip():
        raise PermissionError("runtime checkout working tree is not clean")
    return {
        "branch": branch_name, "head_sha": head_sha, "dirty_working_tree": False,
        "main_snapshot": main_snapshot,
    }


def _validate_authorization(
    path: Path, head_sha: str, mode: str, evidence_root: Path, checkout: Path
) -> dict:
    if path.is_symlink() or not path.is_file():
        raise PermissionError("authorization file must be a regular non-symlink file")
    digest_before = _sha256(path)
    raw = path.read_text(encoding="utf-8")
    digest_after = _sha256(path)
    if digest_before != digest_after:
        raise PermissionError("authorization file changed while being read")
    authorization = json.loads(raw)
    preflight_input = Path(authorization.get("preflight_json", "")).expanduser()
    assert_no_symlink_in_chain(preflight_input, role="preflight_evidence")
    preflight_path = preflight_input.resolve()
    if not preflight_path.is_file() or checkout == preflight_path or checkout in preflight_path.parents:
        raise PermissionError("preflight evidence must be a regular file outside the Git checkout")
    preflight_hash_before = _sha256(preflight_path)
    preflight_raw = preflight_path.read_text(encoding="utf-8")
    preflight_hash_after = _sha256(preflight_path)
    if preflight_hash_before != preflight_hash_after or preflight_hash_before != authorization.get("preflight_json_sha256"):
        raise PermissionError("preflight evidence hash mismatch or file changed")
    preflight = json.loads(preflight_raw)
    preflight_refs = preflight.get("main_snapshot", {})
    if (
        preflight.get("verdict") != "PREFLIGHT_READY_CANDIDATE"
        or preflight.get("head_sha") != head_sha
        or preflight.get("branch") != "work/29-hqtt-ai-video-studio"
        or preflight.get("dirty_working_tree") != "CLEAN"
        or preflight.get("target_machine") != platform.node()
        or preflight.get("evidence_root") != str(evidence_root)
        or not preflight_refs.get("refs_heads_main")
        or not preflight_refs.get("refs_remotes_origin_main")
        or preflight.get("behind") != 0
        or preflight.get("ahead") is None
        or preflight.get("baseline_sha") != "2f9f28c7e46efff3fe51ef44964ddbeb83ae2ae5"
        or preflight.get("local_work_branch_head_sha") != head_sha
        or preflight.get("branch_mode") != "BRANCH"
        or preflight.get("missing_required_files") != []
        or any(not preflight.get("tool_versions", {}).get(name, {}).get("version")
               for name in ("pytest", "ffmpeg", "ffprobe"))
    ):
        raise PermissionError("preflight evidence does not authorize this branch/HEAD/machine/evidence root")
    required_actions = {"pytest", "synthetic_local_assets", "local_ffmpeg_render", "local_ffprobe_qc"}
    required_denials = {"paid_provider_calls", "core_mcp_calls", "main_branch_changes", "merge_or_release"}
    allowed_actions = set(authorization.get("allowlist", []))
    denied_actions = set(authorization.get("denylist", []))
    if authorization.get("code") != "AUTH-W29-05B-RT-002":
        raise PermissionError("authorization code must be AUTH-W29-05B-RT-002")
    if authorization.get("owner") != "Vinh" or authorization.get("owner_decision") != "APPROVED":
        raise PermissionError("Owner approval is not APPROVED")
    if not authorization.get("owner_signature"):
        raise PermissionError("Owner approval attestation is missing")
    if authorization.get("branch") != "work/29-hqtt-ai-video-studio":
        raise PermissionError("authorization branch mismatch")
    if authorization.get("head_sha") != head_sha:
        raise PermissionError("authorization HEAD mismatch")
    if authorization.get("target_machine") != platform.node():
        raise PermissionError("authorization target machine mismatch")
    if Path(authorization.get("evidence_root", "")).expanduser().resolve() != evidence_root:
        raise PermissionError("authorization evidence root mismatch")
    if mode not in authorization.get("allowed_modes", []):
        raise PermissionError("requested runtime mode is not allow-listed")
    if not required_actions.issubset(allowed_actions):
        raise PermissionError("authorization allowlist is incomplete")
    if not required_denials.issubset(denied_actions):
        raise PermissionError("authorization denylist is incomplete")
    try:
        starts = datetime.fromisoformat(authorization["valid_from_utc7"])
        ends = datetime.fromisoformat(authorization["valid_until_utc7"])
    except (KeyError, TypeError, ValueError) as exc:
        raise PermissionError("authorization validity window is invalid") from exc
    now = datetime.now(UTC7)
    if (starts.utcoffset() != timedelta(hours=7) or ends.utcoffset() != timedelta(hours=7)
            or not starts <= now <= ends):
        raise PermissionError("authorization is outside its validity window")
    authorization["_file_sha256"] = digest_before
    authorization["_preflight_path"] = str(preflight_path)
    authorization["_preflight_sha256"] = preflight_hash_before
    authorization["_main_snapshot"] = preflight_refs
    return authorization


def _tool_version(name: str, process_log: Path) -> dict:
    executable = shutil.which(name)
    if not executable:
        return {"path": None, "version": None, "status": "UNAVAILABLE"}
    from video_studio.process_runner import run_command
    os.environ["W29_PROCESS_LOG"] = str(process_log)
    try:
        result = run_command([executable, "-version"], timeout_seconds=30)
        first = (result.stdout or result.stderr).splitlines()
        return {"path": executable, "version": first[0] if first else None, "exit_code": result.returncode}
    except Exception as exc:
        return {"path": executable, "version": None, "status": type(exc).__name__, "detail": str(exc)}


def run(args: argparse.Namespace) -> int:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", args.run_id):
        raise ValueError("run_id contains unsupported characters")
    if not re.fullmatch(r"[0-9a-f]{40}", args.head_sha):
        raise ValueError("head_sha must be a full 40-character lowercase commit SHA")
    evidence_root_input = Path(args.evidence_root).expanduser()
    assert_no_symlink_in_chain(evidence_root_input, role="evidence_root")
    evidence_root = evidence_root_input.resolve()
    checkout = Path(__file__).resolve().parents[2]
    if evidence_root == checkout or checkout in evidence_root.parents:
        raise ValueError("evidence_root must be outside the Git checkout")
    authorization_input = Path(args.authorization_file).expanduser()
    assert_no_symlink_in_chain(authorization_input, role="authorization_file")
    authorization_path = authorization_input.resolve()
    if authorization_path == checkout or checkout in authorization_path.parents:
        raise ValueError("authorization file must be outside the Git checkout")
    authorization = _validate_authorization(authorization_path, args.head_sha, args.mode, evidence_root, checkout)
    os.environ.pop("W29_PROCESS_LOG", None)
    git_context = _validate_git_checkout(
        checkout, args.head_sha, authorization.get("_main_snapshot")
    )
    run_root = evidence_root / args.run_id
    assert_no_symlink_in_chain(run_root, role="run_dir")
    if run_root.exists():
        raise FileExistsError(f"run evidence directory already exists: {run_root}")

    input_dir = run_root / "input"
    assets_dir = input_dir / "assets"
    logs_dir = run_root / "logs"
    output_dir = run_root / "output"
    assert_no_symlink_in_chain(logs_dir, role="run_logs")
    assert_no_symlink_in_chain(output_dir, role="run_output")
    assets_dir.mkdir(parents=True)
    logs_dir.mkdir(parents=True)
    process_log = logs_dir / "processes.jsonl"
    source = assets_dir / "source.ppm"
    storyboard_path = input_dir / "storyboard.json"
    _write_ppm(source)
    audio_required = MODES[args.mode]
    storyboard_data = {
        "schema_version": "1.0",
        "project_id": f"w29-{args.run_id}",
        "brief": {
            "duration_seconds": 5,
            "aspect_ratio": "16:9",
        },
        "render": {
            "width": 1920,
            "height": 1080,
            "fps": int(args.fps),
            "video_codec": "h264",
            "audio_codec": "aac",
            "audio_required": audio_required,
        },
        "storyboard": [{
            "shot_id": "smoke-shot-01",
            "duration_seconds": 5,
            "primary_asset": {"type": "image", "path": "source.ppm"},
            "camera_motion": "none",
            "transition_out": "cut",
            "narration": "",
            "caption": "",
        }],
    }
    _write_json(storyboard_path, storyboard_data)

    bound = load_and_bind_storyboard(storyboard_path, assets_dir)
    bound_summary = {
        "project_id": bound.project_id,
        "width": bound.width,
        "height": bound.height,
        "fps": bound.fps,
        "audio_required": bound.audio_required,
        "brief_duration_seconds": storyboard_data["brief"]["duration_seconds"],
        "declared_shot_duration_seconds": sum(shot.duration_seconds for shot in bound.shots),
        "timeline_duration_seconds": bound.timeline_duration_seconds,
        "expected_frames": sum(shot.num_frames for shot in bound.shots),
        "shots": [{
            "shot_id": shot.shot_id,
            "declared_duration_seconds": shot.duration_seconds,
            "effective_duration_seconds": shot.effective_duration_seconds,
            "num_frames": shot.num_frames,
            "primary_asset_sha256": shot.primary_asset.sha256,
            "primary_asset_size_bytes": shot.primary_asset.size_bytes,
        } for shot in bound.shots],
    }
    _write_json(input_dir / "bound-storyboard.json", bound_summary)

    project = create_project(
        bound.project_id,
        VideoBrief(
            title="Work29 offline smoke",
            goal="Validate local storyboard render and QC only",
            duration_seconds=5,
            aspect_ratio="16:9",
            allow_paid_generation=False,
            spend_limit_credits=0,
        ),
    )
    # The asset-integrity negative must fail before any FFmpeg/FFprobe lookup
    # or invocation. Do not run even "-version" here: that would weaken the
    # preflight-order proof this negative case is designed to establish.
    if args.mode == "negative-sha256":
        tools = {
            "ffmpeg": {"path": None, "version": None, "status": "NOT_APPLICABLE_ASSET_PREFLIGHT_NEGATIVE"},
            "ffprobe": {"path": None, "version": None, "status": "NOT_APPLICABLE_ASSET_PREFLIGHT_NEGATIVE"},
        }
    else:
        tools = {
            "ffmpeg": _tool_version("ffmpeg", process_log),
            "ffprobe": _tool_version("ffprobe", process_log),
        }
    os.environ["W29_PROCESS_LOG"] = str(process_log)
    starts_dt = datetime.now(UTC7)
    started = starts_dt.isoformat(timespec="seconds")
    authorization_end = datetime.fromisoformat(authorization["valid_until_utc7"])
    os.environ["W29_AUTHORIZATION_DEADLINE_EPOCH"] = str(authorization_end.timestamp())
    exception = None
    try:
        if args.mode == "negative-sha256":
            source.write_bytes(source.read_bytes() + b"tampered-after-bind")
        run_bound_storyboard_pipeline(project, bound, output_dir)
    except Exception as exc:
        exception = {"type": type(exc).__name__, "message": str(exc)}
    finally:
        os.environ.pop("W29_AUTHORIZATION_DEADLINE_EPOCH", None)
    finished_dt = datetime.now(UTC7)
    authorization_expired_mid_run = finished_dt > authorization_end
    if authorization_expired_mid_run:
        project.state = JobState.BLOCKED
        project.evidence.append({
            "event": "authorization_expired_mid_run", "status": "BLOCKED",
            "reason": "authorization_expired_mid_run",
            "actual": finished_dt.isoformat(timespec="seconds"),
            "expected": authorization_end.isoformat(timespec="seconds"),
        })
        for item in reversed(project.evidence):
            if item.get("event") == "bound_storyboard_pipeline_result":
                item.setdefault("render", {})["status"] = "BLOCKED"
                item.setdefault("qc", {})["status"] = "NOT_RUN"
                break

    try:
        authorization_hash_after = _sha256(authorization_path)
        preflight_hash_after = _sha256(Path(authorization["_preflight_path"]))
    except OSError:
        authorization_hash_after = None
        preflight_hash_after = None
    authorization_file_unchanged = authorization_hash_after == authorization["_file_sha256"]
    preflight_file_unchanged = preflight_hash_after == authorization["_preflight_sha256"]
    authorization_still_in_window = datetime.fromisoformat(authorization["valid_from_utc7"]) <= datetime.now(UTC7) <= datetime.fromisoformat(authorization["valid_until_utc7"])
    summary = next((item for item in reversed(project.evidence)
                    if item.get("event") == "bound_storyboard_pipeline_result"), None)
    original_failure = next((item for item in project.evidence
                             if item.get("event") == "render_failed"), None)
    render_event = next((item for item in project.evidence
                         if item.get("event") in {"render_complete_pending_qc", "render_failed", "render_blocked"}), None)
    runner_record = {
        "schema_version": "1.0",
        "run_id": args.run_id,
        "head_sha": args.head_sha,
        "authorization_code": authorization["code"],
        "authorization_file": str(authorization_path),
        "authorization_file_sha256": authorization["_file_sha256"],
        "preflight_json": authorization["_preflight_path"],
        "preflight_json_sha256": authorization["_preflight_sha256"],
        "preflight_file_unchanged_after_run": preflight_file_unchanged,
        "authorization_file_unchanged_after_run": authorization_file_unchanged,
        "authorization_still_in_window_after_run": authorization_still_in_window,
        "authorization_target_machine": authorization["target_machine"],
        "git_context": git_context,
        "mode": args.mode,
        "smoke_fps": float(args.fps),
        "started_at_utc7": started,
        "finished_at_utc7": finished_dt.isoformat(timespec="seconds"),
        "tool_versions": tools,
        "output_dir": str(output_dir),
        "project_id": project.project_id,
        "project_state": project.state.value,
        "brief_duration_seconds": project.brief.duration_seconds,
        "bound_storyboard": bound_summary,
        "renderer_run_id": render_event.get("run_id") if render_event else None,
        "render_status": summary.get("render", {}).get("status") if summary else None,
        "qc_status": summary.get("qc", {}).get("status") if summary else None,
        "exception": exception,
        "process_log": str(process_log),
    }
    _write_json(logs_dir / "runner.json", runner_record)
    _write_json(logs_dir / "project-evidence.json", project.evidence)
    _write_json(logs_dir / "project-state.json", {
        "state": project.state.value,
        "artifacts": project.artifacts,
        "summary_event": summary,
        "original_render_failure": original_failure,
    })

    if not authorization_file_unchanged or not preflight_file_unchanged or not authorization_still_in_window:
        return 2
    if args.mode == "negative-sha256":
        confirmed = (
            project.state == JobState.FAILED
            and original_failure is not None
            and summary is not None
            and summary.get("render", {}).get("status") == "FAILED"
            and summary.get("qc", {}).get("status") == "NOT_RUN"
            and not output_dir.exists()
        )
        return 0 if confirmed else 2
    if project.state == JobState.READY_FOR_REVIEW and summary and summary.get("qc", {}).get("qc_passed") is True:
        return 0
    return 2


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--head-sha", required=True)
    parser.add_argument("--evidence-root", required=True)
    parser.add_argument("--authorization-file", required=True)
    parser.add_argument("--mode", choices=sorted(MODES), required=True)
    parser.add_argument("--fps", type=float, default=12.0,
                        help="Smoke FPS (default 12.0; must be an integer in Binder-supported range)")
    args = parser.parse_args()
    if not args.fps.is_integer() or not 12 <= args.fps <= 30:
        parser.error("--fps must be an integer from 12 through 30")
    try:
        return run(args)
    except SymlinkPathError as exc:
        print(json.dumps({"verdict": "BLOCKED", "reason": "symlink_path_not_allowed", "detail": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
