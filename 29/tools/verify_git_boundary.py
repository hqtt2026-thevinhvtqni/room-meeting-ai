"""Verify Work29 Git branch boundary and unchanged main refs after runtime."""
from __future__ import annotations

import argparse
import json
import os
import sys
sys.dont_write_bytecode = True
from datetime import datetime, timedelta, timezone
from pathlib import Path

from preflight_runtime import _git, _ref_sha, EXPECTED_BRANCH
from runtime_path_safety import SymlinkPathError, assert_no_symlink_in_chain

UTC7 = timezone(timedelta(hours=7))


def _verify_git_boundary_impl(repo: Path, preflight_file: Path) -> dict:
    assert_no_symlink_in_chain(repo, role="boundary_repository")
    repo = repo.resolve(strict=True)
    preflight_file = preflight_file.expanduser()
    assert_no_symlink_in_chain(preflight_file, role="boundary_preflight")
    preflight_file = preflight_file.resolve(strict=True)
    snapshot = json.loads(preflight_file.read_text(encoding="utf-8"))
    if not isinstance(snapshot, dict):
        raise ValueError("preflight_evidence_must_be_json_object")
    branch_result = _git(repo, "symbolic-ref", "--quiet", "--short", "HEAD")
    branch = branch_result.stdout.strip() if branch_result.returncode == 0 else None
    head = _git(repo, "rev-parse", "HEAD").stdout.strip()
    local_main = _ref_sha(repo, "refs/heads/main")
    origin_main = _ref_sha(repo, "refs/remotes/origin/main")
    local_work = _ref_sha(repo, f"refs/heads/{EXPECTED_BRANCH}")
    status = _git(repo, "status", "--porcelain=v1", "--untracked-files=all")
    dirty = [line for line in status.stdout.splitlines() if line.strip()]
    before = snapshot.get("main_snapshot", {})
    checks = {
        "preflight_was_ready": snapshot.get("verdict") == "PREFLIGHT_READY_CANDIDATE",
        "branch_matches": branch_result.returncode == 0 and branch == EXPECTED_BRANCH == snapshot.get("branch"),
        "head_unchanged": bool(head) and head == snapshot.get("head_sha") == local_work,
        "local_main_ref_unchanged": bool(before.get("refs_heads_main")) and local_main == before.get("refs_heads_main"),
        "origin_main_ref_unchanged": bool(before.get("refs_remotes_origin_main")) and origin_main == before.get("refs_remotes_origin_main"),
        "working_tree_clean": status.returncode == 0 and not dirty,
    }
    return {
        "timestamp_utc7": datetime.now(UTC7).isoformat(timespec="seconds"),
        "repository": str(repo),
        "preflight_id": snapshot.get("preflight_id"),
        "preflight_head_sha": snapshot.get("head_sha"),
        "current_head_sha": head,
        "branch": branch,
        "main_before": before,
        "main_after": {"refs_heads_main": local_main, "refs_remotes_origin_main": origin_main},
        "dirty_entries": dirty,
        "checks": checks,
        "main_untouched": "YES" if all(checks.values()) else "NO",
        "verdict": "GIT_BOUNDARY_VERIFIED" if all(checks.values()) else "FAILED",
    }



def verify_git_boundary(repo: Path, preflight_file: Path) -> dict:
    """Return a machine-readable BLOCKED record when preflight input is unsafe or absent."""
    try:
        return _verify_git_boundary_impl(repo, preflight_file)
    except Exception as exc:
        return {
            "timestamp_utc7": datetime.now(UTC7).isoformat(timespec="seconds"),
            "repository": str(repo),
            "preflight_id": None,
            "checks": {"preflight_input_integrity": False},
            "main_untouched": "UNKNOWN",
            "detail": {"type": type(exc).__name__, "message": str(exc)},
            "verdict": "BLOCKED",
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--preflight-json", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        assert_no_symlink_in_chain(args.repo, role="boundary_repository")
        repo = args.repo.resolve(strict=True)
        output_input = args.output.expanduser()
        assert_no_symlink_in_chain(output_input, role="boundary_output")
        output = output_input.resolve()
        if output == repo or repo in output.parents:
            raise ValueError("Git boundary evidence output must be outside the repository")
    except SymlinkPathError as exc:
        result = {
            "verdict": "BLOCKED",
            "main_untouched": "UNKNOWN",
            "checks": {"path_integrity": False},
            "detail": {"type": type(exc).__name__, "message": str(exc)},
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2
    os.environ["W29_PROCESS_LOG"] = str(output.parent / "git-boundary-processes.jsonl")
    result = verify_git_boundary(repo, args.preflight_json)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["verdict"] == "GIT_BOUNDARY_VERIFIED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
