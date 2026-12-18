import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import preflight_runtime
import verify_git_boundary
from runtime_path_safety import assert_no_symlink_in_chain, SymlinkPathError


@pytest.mark.parametrize(
    ("git_output", "expected"),
    [
        ("0" + chr(9) + "182" + chr(10), (182, 0)),
        ("7 182", (182, 7)),
        ("182 0", (0, 182)),
    ],
)
def test_parse_ahead_behind_uses_git_left_right_order(git_output, expected):
    assert preflight_runtime._parse_ahead_behind(git_output) == expected


@pytest.mark.parametrize("git_output", ["", "1", "x 2", "1 2 3", "-1 2"])
def test_parse_ahead_behind_rejects_malformed_counts(git_output):
    assert preflight_runtime._parse_ahead_behind(git_output) is None

def test_git_command_failure_is_preserved_as_blocked_result(monkeypatch, tmp_path):
    def fail(*args, **kwargs):
        raise TimeoutError("simulated git timeout")

    monkeypatch.setattr(preflight_runtime, "run_command", fail)
    result = preflight_runtime._git(tmp_path, "status", "--porcelain")
    assert result.returncode != 0
    assert "TimeoutError" in result.stderr



def test_preflight_rejects_symlinked_evidence_root(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    actual = tmp_path / "actual-evidence"
    actual.mkdir()
    alias = tmp_path / "evidence-alias"
    try:
        alias.symlink_to(actual, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlink creation is unavailable")
    with pytest.raises(ValueError, match="symlink_detected:evidence_root"):
        preflight_runtime.run_preflight(repo, alias)



def test_git_boundary_verifier_returns_blocked_for_missing_preflight(tmp_path):
    result = verify_git_boundary.verify_git_boundary(tmp_path, tmp_path / "missing-preflight.json")
    assert result["verdict"] == "BLOCKED"
    assert result["checks"]["preflight_input_integrity"] is False


def test_git_boundary_verifier_returns_blocked_for_symlinked_preflight(tmp_path):
    actual = tmp_path / "actual.json"
    actual.write_text("{}", encoding="utf-8")
    alias = tmp_path / "preflight-link.json"
    try:
        alias.symlink_to(actual)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable")
    result = verify_git_boundary.verify_git_boundary(tmp_path, alias)
    assert result["verdict"] == "BLOCKED"
    assert result["checks"]["preflight_input_integrity"] is False


def test_assert_no_symlink_in_parent_chain(tmp_path):
    actual = tmp_path / "actual-parent"
    actual.mkdir()
    alias = tmp_path / "linked-parent"
    try:
        alias.symlink_to(actual, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlink creation is unavailable")
    with pytest.raises(SymlinkPathError, match="symlink_detected:runtime_path"):
        assert_no_symlink_in_chain(alias / "child" / "evidence.json", role="runtime_path")
