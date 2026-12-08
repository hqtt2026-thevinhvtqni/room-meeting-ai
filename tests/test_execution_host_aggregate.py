from pathlib import Path

from execution_host.host import ExecutionHost
from execution_host.models import ExecutionRequest, WorkContext


def test_failing_test_cannot_leave_overall_execution_as_pass(tmp_path, monkeypatch):
    root = tmp_path / "work"
    workspace = root / "workspace"
    evidence = root / "evidence"
    workspace.mkdir(parents=True)
    evidence.mkdir()

    context = WorkContext(
        work_id="W28",
        work_name="W28",
        workspace_root=str(root),
        execution_workspace=str(workspace),
        evidence_root=str(evidence),
        authorized=True,
        grant_id="GRANT-" + "a" * 32,
        policy_revision="b" * 64,
        source_sha256="c" * 64,
        purpose="room_hop_execute",
        test_entrypoint=("pytest",),
    )
    host = ExecutionHost()
    outcomes = iter([
        {"status": "PASS", "exit_code": 0, "stdout_summary": "", "stderr_summary": "", "cleanup": {"process_reaped": True}},
        {"status": "FAILED", "exit_code": 1, "stdout_summary": "failed", "stderr_summary": "", "cleanup": {"process_reaped": True}},
    ])
    monkeypatch.setattr(host, "execute_command", lambda *args, **kwargs: next(outcomes))
    monkeypatch.setattr(host, "_evidence", lambda *args, **kwargs: str(evidence / "FINAL_RESULT.json"))

    result = host.execute_work(
        context,
        ExecutionRequest(command=("python", "script.py"), run_test=True),
    )
    assert result.status == "FAILED"
    assert result.blocker == "test_execution_not_pass"
