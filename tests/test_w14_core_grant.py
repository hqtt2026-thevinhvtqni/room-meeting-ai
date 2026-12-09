import json

import pytest

from execution_host import core_grant


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        return self.payload[:size]


def valid_grant():
    return {
        "grant_id": "GRANT-" + "a" * 32,
        "work_id": "W28",
        "identity": "w14-execution-host",
        "purpose": "room_hop_execute",
        "operation": "browser.observe.blank.v1",
        "allowed_operations": ["browser.observe.blank.v1"],
        "policy_revision": "b" * 64,
        "source_sha256": "c" * 64,
        "work_name": "W28",
        "workspace_root": "C:/work/W28",
        "execution_workspace": "C:/work/W28/workspace",
        "evidence_root": "C:/work/W28/evidence",
        "max_timeout_seconds": 60,
        "expires_at": "2026-12-08T15:00:00+00:00",
    }


def test_verify_core_grant_calls_exact_work_scoped_route(monkeypatch):
    monkeypatch.setenv("ROOM_HOP_CORE_URL", "http://127.0.0.1:8000")
    captured = {}

    def fake_urlopen(req, timeout):
        captured["url"] = req.full_url
        captured["authorization"] = req.get_header("Authorization")
        captured["timeout"] = timeout
        return FakeResponse(valid_grant())

    monkeypatch.setattr(core_grant, "urlopen", fake_urlopen)
    result = core_grant.verify_core_grant(
        "W28", "GRANT-" + "a" * 32, "core-grant-token-long-enough-123", "browser.observe.blank.v1"
    )
    assert result["work_id"] == "W28"
    assert captured["url"].endswith("/works/W28/execution-grants/GRANT-" + "a" * 32 + "/validate")
    assert captured["authorization"] == "Bearer core-grant-token-long-enough-123"
    assert captured["timeout"] == 3.0


def test_verify_core_grant_rejects_scope_or_purpose_mismatch(monkeypatch):
    payload = valid_grant()
    payload["work_id"] = "W29"
    monkeypatch.setattr(core_grant, "urlopen", lambda req, timeout: FakeResponse(payload))
    with pytest.raises(core_grant.CoreGrantDenied, match="execution_grant_scope_mismatch"):
        core_grant.verify_core_grant(
            "W28", "GRANT-" + "a" * 32, "core-grant-token-long-enough-123",
            "browser.observe.blank.v1",
        )


def test_verify_core_grant_fails_closed_when_core_unavailable(monkeypatch):
    def unavailable(req, timeout):
        raise OSError("offline")

    monkeypatch.setattr(core_grant, "urlopen", unavailable)
    with pytest.raises(core_grant.CoreGrantUnavailable, match="core_authority_unavailable"):
        core_grant.verify_core_grant(
            "W28", "GRANT-" + "a" * 32, "core-grant-token-long-enough-123",
            "browser.observe.blank.v1",
        )


def test_verify_core_grant_rejects_unallowlisted_operation(monkeypatch):
    payload = valid_grant()
    payload["allowed_operations"] = []
    monkeypatch.setattr(core_grant, "urlopen", lambda req, timeout: FakeResponse(payload))
    with pytest.raises(core_grant.CoreGrantDenied, match="execution_grant_scope_mismatch"):
        core_grant.verify_core_grant(
            "W28", "GRANT-" + "a" * 32, "core-grant-token-long-enough-123",
            "browser.observe.blank.v1",
        )


def test_core_claim_client_uses_exact_claim_route_and_bearer(monkeypatch):
    monkeypatch.setenv("ROOM_HOP_CORE_URL", "http://127.0.0.1:8000")
    captured = {}

    class ClaimResponse(FakeResponse):
        def __init__(self, payload):
            super().__init__(payload)

    def fake_urlopen(req, timeout):
        captured["url"] = req.full_url
        captured["method"] = req.get_method()
        captured["authorization"] = req.get_header("Authorization")
        captured["body"] = json.loads(req.data.decode("utf-8"))
        captured["timeout"] = timeout
        return ClaimResponse({"decision": "CLAIMED_NEW", "claim_ref": "CLAIM-" + "b" * 32, "state": "DISPATCH_COMMITTED"})

    monkeypatch.setattr(core_grant, "urlopen", fake_urlopen)
    result = core_grant.claim_core_execution(
        work_id="W28", grant_id="GRANT-" + "a" * 32,
        grant_token="core-grant-token-long-enough-123",
        operation="browser.observe.blank.v1", execution_id="exec-1",
        nonce="n" * 43, request_sha256="d" * 64,
        source_sha256="c" * 64, policy_revision="b" * 64,
    )
    assert result["decision"] == "CLAIMED_NEW"
    assert captured["url"].endswith("/works/W28/execution-grants/GRANT-" + "a" * 32 + "/claims")
    assert captured["method"] == "POST"
    assert captured["authorization"] == "Bearer core-grant-token-long-enough-123"
    assert captured["body"]["params"] == {}
    assert captured["timeout"] == 3.0


def test_core_claim_client_marks_transport_failure_ambiguous(monkeypatch):
    def unavailable(req, timeout):
        raise OSError("connection dropped after possible commit")

    monkeypatch.setattr(core_grant, "urlopen", unavailable)
    with pytest.raises(core_grant.CoreGrantUnavailable, match="core_claim_outcome_unknown"):
        core_grant.claim_core_execution(
            work_id="W28", grant_id="GRANT-" + "a" * 32,
            grant_token="core-grant-token-long-enough-123",
            operation="browser.observe.blank.v1", execution_id="exec-1",
            nonce="n" * 43, request_sha256="d" * 64,
            source_sha256="c" * 64, policy_revision="b" * 64,
        )
