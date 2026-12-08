import json
from execution_host.wee_bridge import ExecutionHostBridge


class FakeTransport:
    def __init__(self, code=200, payload=None, error=None):
        self.code = code
        self.payload = payload or {}
        self.error = error
        self.calls = []

    def __call__(self, url, body, timeout):
        self.calls.append((url, json.loads(body), timeout))
        if self.error:
            raise self.error
        return self.code, json.dumps(self.payload).encode()


def grant(**overrides):
    value = {
        "work_id": "W28",
        "grant_id": "GRANT-" + "a" * 32,
        "grant_token": "opaque-core-grant-token-long-enough-123",
        "execution_id": "e-1",
    }
    value.update(overrides)
    return value


def request_body():
    return {"command": ["python3", "-c", "print(1)"], "timeout_seconds": 10}


def success_payload(execution_id="e-1", work_id="W28"):
    return {
        "execution_id": execution_id,
        "work_id": work_id,
        "status": "PASS",
        "exit_code": 0,
        "evidence_ref": "/w/evidence/e-1/FINAL_RESULT.json",
        "cleanup": {"process_reaped": True},
        "grant_id": "GRANT-" + "a" * 32,
        "policy_revision": "b" * 64,
        "source_sha256": "c" * 64,
        "purpose": "room_hop_execute",
    }


def test_request_sends_core_grant_not_caller_work_context():
    fake = FakeTransport(payload=success_payload())
    result = ExecutionHostBridge("http://host:8031", transport=fake).invoke(grant(), request_body())
    sent = fake.calls[0][1]
    assert result.status == "PASS"
    assert fake.calls[0][0] == "http://host:8031/execute"
    assert sent["grant_id"] == grant()["grant_id"]
    assert sent["grant_token"] == grant()["grant_token"]
    assert sent["work_id"] == "W28"
    assert "work_context" not in sent
    assert result.evidence_ref.endswith("FINAL_RESULT.json")


def test_nested_response_preserves_receipt_and_grant_provenance():
    fake = FakeTransport(payload={"result": success_payload() | {"artifacts": ["a"], "stdout_ref": "out", "stderr_ref": "err"}})
    result = ExecutionHostBridge(transport=fake).invoke(grant(), request_body())
    assert result.as_dict()["artifacts"] == ["a"]
    assert result.cleanup["process_reaped"]
    assert result.policy_revision == "b" * 64


def test_blocked_response_is_not_promoted():
    fake = FakeTransport(code=403, payload={"status": "BLOCKED", "reason": "core_grant_denied"})
    result = ExecutionHostBridge(transport=fake).invoke(grant(), request_body())
    assert result.status == "BLOCKED"
    assert result.blocker == "core_grant_denied"


def test_missing_core_grant_is_blocked_without_network():
    fake = FakeTransport()
    result = ExecutionHostBridge(transport=fake).invoke({"work_id": "W28"}, request_body())
    assert result.status == "BLOCKED"
    assert result.blocker == "core_grant_required"
    assert not fake.calls


def test_missing_w14_service_token_blocks_default_transport():
    result = ExecutionHostBridge("http://host:8031", service_token="").invoke(grant(), request_body())
    assert result.status == "BLOCKED"
    assert result.blocker == "w14_service_token_required"


def test_timeout_or_network_error_is_blocked():
    fake = FakeTransport(error=TimeoutError("down"))
    result = ExecutionHostBridge(transport=fake).invoke(grant(), request_body())
    assert result.status == "BLOCKED"
    assert result.blocker.startswith("execution_host_unreachable:")


def test_endpoint_is_configurable_and_response_identity_is_strict():
    fake = FakeTransport(payload=success_payload(work_id="W99"))
    result = ExecutionHostBridge("http://example.test:9", transport=fake).invoke(grant(work_id="W99"), request_body())
    assert result.status == "BLOCKED"
    assert result.blocker == "execution_host_response_identity_mismatch"
    assert fake.calls[0][0] == "http://example.test:9/execute"
