from __future__ import annotations

from pathlib import Path

from core.execution_source_digest import workspace_source_sha256
from execution_host.authority import AuthorityError, ClaimCoordinator, canonical_sha256


class FakeCore:
    def __init__(self, grant):
        self.grant = grant
        self.claimed = False
        self.completed = None
        self.claim_calls = 0
        self.complete_calls = 0
        self.fail_complete_response = False
        self.fail_claim_response = False

    def validate(self, work_id, grant_id, token):
        assert work_id == self.grant["work_id"]
        assert grant_id == self.grant["grant_id"]
        assert token == "grant-secret"
        return dict(self.grant)

    def claim(self, work_id, grant_id, token, body):
        self.claim_calls += 1
        if self.claimed:
            return {"decision": "ALREADY_CLAIMED", "claim_ref": "CLAIM-1", "state": "DISPATCH_COMMITTED"}
        self.claimed = True
        self.claim_body = body
        if self.fail_claim_response:
            raise AuthorityError("core_unreachable:TimeoutError")
        return {"decision": "CLAIMED_NEW", "claim_ref": "CLAIM-1", "state": "DISPATCH_COMMITTED"}

    def get_claim(self, work_id, grant_id, execution_id, token):
        if self.completed:
            return dict(self.completed)
        return {"state": "DISPATCH_COMMITTED", "claim_ref": "CLAIM-1"}

    def complete(self, work_id, grant_id, execution_id, token, body):
        self.complete_calls += 1
        self.complete_body = body
        if self.fail_complete_response:
            raise AuthorityError("core_unreachable:TimeoutError")
        self.completed = {"state": "COMPLETED", "claim_ref": body["claim_ref"],
                          "exit_status": body["exit_status"]}
        return dict(self.completed)


def _setup(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    grant = {
        "grant_id": "GRANT-1", "work_id": "W70", "work_name": "Work 70",
        "purpose": "room_hop_execute", "operation": "w70.test.v1",
        "status": "active", "execution_workspace": str(workspace),
        "workspace_root": str(tmp_path), "evidence_root": str(tmp_path / "evidence"),
        "source_sha256": workspace_source_sha256(workspace),
        "policy_revision": "a" * 64, "expires_at": "2099-01-01T00:00:00+00:00",
        "max_timeout_seconds": 30,
    }
    core = FakeCore(grant)
    calls = []
    def execute(bound_grant, command, timeout, execution_id):
        calls.append((bound_grant["work_id"], command, timeout, execution_id))
        return {"status": "PASS", "stdout_ref": "stdout:1", "stderr_ref": "stderr:1",
                "evidence_ref": "evidence:1"}
    coordinator = ClaimCoordinator(core, {"w70.test.v1": ("pytest", "-q")}, execute)
    request = {"work_id": "W70", "grant_id": "GRANT-1", "grant_token": "grant-secret",
               "execution_id": "exec-1", "nonce": "n" * 32, "operation": "w70.test.v1", "params": {}}
    return core, calls, coordinator, request


def test_claim_then_execute_then_complete(tmp_path):
    core, calls, coordinator, request = _setup(tmp_path)
    result = coordinator.run(request)
    assert result["status"] == "PASS"
    assert result["claim_ref"] == "CLAIM-1"
    assert len(calls) == 1
    assert core.claim_calls == 1
    assert core.complete_calls == 1
    assert core.complete_body["result_sha256"] == canonical_sha256({
        "schema_version": 1, "work_id": "W70", "grant_id": "GRANT-1",
        "execution_id": "exec-1", "claim_ref": "CLAIM-1",
        "request_sha256": core.claim_body["request_sha256"],
        "source_sha256": core.grant["source_sha256"], "policy_revision": "a" * 64,
        "exit_status": "PASS", "output_refs": ["stdout:1", "stderr:1"],
        "evidence_refs": ["evidence:1"], "handoff_ids": [],
    })


def test_existing_claim_is_reconciled_without_redispatch(tmp_path):
    core, calls, coordinator, request = _setup(tmp_path)
    coordinator.run(request)
    result = coordinator.run(request)
    assert result["status"] == "PASS"
    assert result["reconciled"] is True
    assert len(calls) == 1


def test_uncertain_complete_is_in_doubt_and_never_redispatched(tmp_path):
    core, calls, coordinator, request = _setup(tmp_path)
    core.fail_complete_response = True
    result = coordinator.run(request)
    assert result["status"] == "IN_DOUBT"
    assert result["redispatched"] is False
    assert len(calls) == 1


def test_source_digest_mismatch_blocks_before_claim(tmp_path):
    core, calls, coordinator, request = _setup(tmp_path)
    core.grant["source_sha256"] = "b" * 64
    try:
        coordinator.run(request)
    except AuthorityError as exc:
        assert "source_digest_mismatch" in str(exc)
    else:
        raise AssertionError("source digest mismatch was not rejected")
    assert core.claim_calls == 0
    assert calls == []


def test_nonempty_operation_params_fail_closed(tmp_path):
    core, calls, coordinator, request = _setup(tmp_path)
    request["params"] = {"shell": "arbitrary"}
    try:
        coordinator.run(request)
    except AuthorityError as exc:
        assert str(exc) == "execution_operation_params_not_allowed"
    else:
        raise AssertionError("nonempty params were not rejected")
    assert core.claim_calls == 0
    assert calls == []


def test_uncertain_claim_commit_is_read_and_never_dispatched(tmp_path):
    core, calls, coordinator, request = _setup(tmp_path)
    core.fail_claim_response = True
    result = coordinator.run(request)
    assert result["status"] == "IN_DOUBT"
    assert result["redispatched"] is False
    assert calls == []
    assert core.claim_calls == 1


def test_operation_registry_is_pytest_only():
    from execution_host.server import _operation_registry
    registry = _operation_registry(
        '{"safe":["python","-m","pytest","-q"],'
        '"shell":["bash","-c","id"],'
        '"node":["node","-e","process.exit(0)"]}'
    )
    assert registry == {"safe": ("python", "-m", "pytest", "-q")}


def test_core_authority_remote_http_is_rejected():
    from execution_host.authority import CoreAuthorityClient
    try:
        CoreAuthorityClient("http://core.example.test")
    except ValueError as exc:
        assert str(exc) == "remote_core_authority_requires_https"
    else:
        raise AssertionError("remote HTTP authority endpoint was accepted")


def test_bridge_requires_stable_identity_and_rejects_caller_command():
    from execution_host.wee_bridge import ExecutionHostBridge
    bridge = ExecutionHostBridge(
        transport=lambda url, body, timeout: (200, b'{"status":"PASS"}')
    )
    grant = {"work_id": "W70", "grant_id": "GRANT-1", "grant_token": "secret"}
    missing_id = bridge.invoke(grant, {"operation": "w70.test.v1"})
    assert missing_id.status == "BLOCKED"
    assert missing_id.blocker == "invalid_execution_identity"
    caller_command = bridge.invoke(
        grant,
        {"operation": "w70.test.v1", "execution_id": "exec-1",
         "nonce": "n" * 32, "command": ["bash", "-c", "id"]},
    )
    assert caller_command.status == "BLOCKED"
    assert caller_command.blocker == "caller_command_or_params_not_allowed"
