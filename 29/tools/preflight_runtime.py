"""Read-only Work29 runtime preflight; does not execute pytest or render jobs."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
sys.dont_write_bytecode = True
from datetime import datetime, timedelta, timezone
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from video_studio.process_runner import COMMAND_TIMEOUT_SECONDS, run_command
from runtime_path_safety import SymlinkPathError, assert_no_symlink_in_chain

UTC7 = timezone(timedelta(hours=7))
EXPECTED_BRANCH = "work/29-hqtt-ai-video-studio"
BASELINE = "2f9f28c7e46efff3fe51ef44964ddbeb83ae2ae5"
REQUIRED_FILES = [
    "29/tools/w29_runtime_runner.py",
    "29/tools/verify_runtime_evidence.py",
    "29/tools/build_stable_manifest.py",
    "29/tools/verify_junit.py",
    "29/tools/preflight_runtime.py",
    "29/tools/verify_git_boundary.py",
]


def _git(repo: Path, *args: str):
    command = ["git", "-C", str(repo), *args]
    try:
        return run_command(command, timeout_seconds=30)
    except Exception as exc:
        # Keep preflight machine-readable on timeout/spawn failure; callers
        # interpret this nonzero result as BLOCKED rather than losing the record.
        return subprocess.CompletedProcess(
            command, -1, "", f"{type(exc).__name__}: {exc}"
        )


def _ref_sha(repo: Path, ref: str):
    result = _git(repo, "rev-parse", "--verify", ref)
    return result.stdout.strip() if result.returncode == 0 else None


def _parse_ahead_behind(left_right_count: str) -> tuple[int, int] | None:
    """Parse git rev-list --left-right --count BASELINE...HEAD as (ahead, behind)."""
    parts = left_right_count.split()
    if len(parts) != 2:
        return None
    try:
        baseline_only, head_only = (int(part) for part in parts)
    except ValueError:
        return None
    if baseline_only < 0 or head_only < 0:
        return None
    # Git prints left-side (BASELINE-only) first, then right-side (HEAD-only).
    return head_only, baseline_only


def _version(executable: str, args: list[str], log: Path):
    path = shutil.which(executable)
    if not path:
        return {"path": None, "version": None, "status": "UNAVAILABLE"}
    os.environ["W29_PROCESS_LOG"] = str(log)
    try:
        result = run_command([path, *args], timeout_seconds=30)
        first = (result.stdout or result.stderr).splitlines()
        return {"path": path, "version": first[0] if first else None, "exit_code": result.returncode}
    except Exception as exc:
        return {"path": path, "version": None, "status": type(exc).__name__, "detail": str(exc)}


def run_preflight(repo: Path, evidence_root: Path) -> dict:
    assert_no_symlink_in_chain(repo, role="repository")
    repo = repo.resolve(strict=True)
    evidence_root = evidence_root.expanduser()
    assert_no_symlink_in_chain(evidence_root, role="evidence_root")
    evidence_root = evidence_root.resolve()
    if not repo.is_dir():
        raise ValueError("repo must be a directory")
    if evidence_root == repo or repo in evidence_root.parents:
        raise ValueError("evidence_root must be outside the repository checkout")

    stamp = datetime.now(UTC7).strftime("%Y%m%d-%H%M%S")
    preflight_id = f"preflight-{stamp}"
    preflight_dir = evidence_root / "_preflight" / preflight_id
    logs = preflight_dir / "logs"
    assert_no_symlink_in_chain(preflight_dir, role="preflight_run_dir")
    assert_no_symlink_in_chain(logs, role="preflight_logs")
    logs.mkdir(parents=True, exist_ok=False)
    process_log = logs / "processes.jsonl"
    os.environ["W29_PROCESS_LOG"] = str(process_log)

    branch_result = _git(repo, "symbolic-ref", "--quiet", "--short", "HEAD")
    branch = branch_result.stdout.strip() if branch_result.returncode == 0 else None
    head_result = _git(repo, "rev-parse", "HEAD")
    head = head_result.stdout.strip()
    local_branch_head = _ref_sha(repo, f"refs/heads/{EXPECTED_BRANCH}")
    local_main = _ref_sha(repo, "refs/heads/main")
    origin_main = _ref_sha(repo, "refs/remotes/origin/main")
    baseline = _ref_sha(repo, BASELINE)
    status = _git(repo, "status", "--porcelain=v1", "--untracked-files=all")
    dirty_entries = [line for line in status.stdout.splitlines() if line.strip()]
    compare = _git(repo, "rev-list", "--left-right", "--count", f"{BASELINE}...HEAD")
    ahead = behind = None
    if compare.returncode == 0:
        parsed_counts = _parse_ahead_behind(compare.stdout)
        if parsed_counts is not None:
            ahead, behind = parsed_counts

    missing_files = [name for name in REQUIRED_FILES if not (repo / name).is_file()]
    tools = {
        "python": {"path": sys.executable, "version": sys.version.splitlines()[0]},
        "pytest": _version("pytest", ["--version"], process_log),
        "ffmpeg": _version("ffmpeg", ["-version"], process_log),
        "ffprobe": _version("ffprobe", ["-version"], process_log),
    }
    required_refs_present = all((local_branch_head, local_main, origin_main, baseline))
    branch_ok = branch_result.returncode == 0 and branch == EXPECTED_BRANCH and head == local_branch_head
    git_status_ok = status.returncode == 0
    git_head_ok = head_result.returncode == 0 and bool(head)
    tools_ok = all(tools[name].get("path") and tools[name].get("version")
                   and tools[name].get("exit_code") == 0
                   for name in ("pytest", "ffmpeg", "ffprobe"))
    clean = git_status_ok and len(dirty_entries) == 0
    compare_ok = compare.returncode == 0 and ahead is not None and behind is not None
    ready = (
        branch_ok and git_head_ok and required_refs_present and clean
        and compare_ok and behind == 0 and not missing_files and tools_ok
    )
    result = {
        "schema_version": "1.0",
        "preflight_id": preflight_id,
        "preflight_json": str(logs / "preflight.json"),
        "timestamp_utc7": datetime.now(UTC7).isoformat(timespec="seconds"),
        "repository": str(repo),
        "target_machine": __import__("platform").node(),
        "expected_branch": EXPECTED_BRANCH,
        "branch": branch,
        "branch_mode": "BRANCH" if branch else "DETACHED_HEAD",
        "head_sha": head,
        "local_work_branch_head_sha": local_branch_head,
        "baseline_sha": baseline,
        "ahead": ahead,
        "behind": behind,
        "main_snapshot": {"refs_heads_main": local_main, "refs_remotes_origin_main": origin_main},
        "main_untouched": "PENDING_POST_RUN_VERIFY",
        "dirty_working_tree": "CLEAN" if clean else ("DIRTY" if dirty_entries else "UNKNOWN"),
        "dirty_entries": dirty_entries,
        "missing_required_files": missing_files,
        "git_status_exit_code": status.returncode,
        "git_compare_exit_code": compare.returncode,
        "tool_versions": tools,
        "timeout_seconds": COMMAND_TIMEOUT_SECONDS,
        "evidence_root": str(evidence_root),
        "process_log": str(process_log),
        "runtime_executed": False,
        "pytest_executed": False,
        "verdict": "PREFLIGHT_READY_CANDIDATE" if ready else "BLOCKED",
    }
    (logs / "preflight.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--evidence-root", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = run_preflight(args.repo, args.evidence_root)
    except SymlinkPathError as exc:
        result = {"verdict": "BLOCKED", "reason": "symlink_path_not_allowed", "detail": str(exc)}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["verdict"] == "PREFLIGHT_READY_CANDIDATE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
