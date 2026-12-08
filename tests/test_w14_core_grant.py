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
        "policy_revision": "b" * 64,
        "source_sha256": "c" * 64,
        "work_name": "W28",
        "workspace_root": "C:/work/W28",
        "execution_workspace": "C:/work/W28/workspace",
        "evidence_root": "C:/work/W28/evidence",
        "max_timeout_seconds": 60,
        "allowed_operations": ["list_directory", "read_file"],
        "expires_at": "2026-12-08T15:00:00+00:00",
    }


def test_verify_core_grant_calls_exact_work_scoped_route(monkeypatch):
    monkeypatch.setenv("ROOM_HOP_CORE_URL", "http://127.0.0.1:8000")
    captured = {}

    def fake_open(req, timeout):
        captured["url"] = req.full_url
        captured["authorization"] = req.get_header("Authorization")
        captured["timeout"] = timeout
        return FakeResponse(valid_grant())

    monkeypatch.setattr(core_grant, "open_core_url", fake_open)
    result = core_grant.verify_core_grant(
        "W28", "GRANT-" + "a" * 32, "core-grant-token-long-enough-123"
    )
    assert result["work_id"] == "W28"
    assert captured["url"].endswith("/works/W28/execution-grants/GRANT-" + "a" * 32 + "/validate")
    assert captured["authorization"] == "Bearer core-grant-token-long-enough-123"
    assert captured["timeout"] == 3.0


def test_verify_core_grant_rejects_scope_or_purpose_mismatch(monkeypatch):
    payload = valid_grant()
    payload["work_id"] = "W29"
    monkeypatch.setattr(core_grant, "open_core_url", lambda req, timeout: FakeResponse(payload))
    with pytest.raises(core_grant.CoreGrantDenied, match="execution_grant_scope_mismatch"):
        core_grant.verify_core_grant(
            "W28", "GRANT-" + "a" * 32, "core-grant-token-long-enough-123"
        )


def test_verify_core_grant_fails_closed_when_core_unavailable(monkeypatch):
    def unavailable(req, timeout):
        raise OSError("offline")

    monkeypatch.setattr(core_grant, "open_core_url", unavailable)
    with pytest.raises(core_grant.CoreGrantUnavailable, match="core_authority_unavailable"):
        core_grant.verify_core_grant(
            "W28", "GRANT-" + "a" * 32, "core-grant-token-long-enough-123"
        )


def test_verify_core_grant_rejects_unknown_operation_scope(monkeypatch):
    payload = valid_grant()
    payload["allowed_operations"] = ["run_arbitrary_shell"]
    monkeypatch.setattr(core_grant, "open_core_url", lambda req, timeout: FakeResponse(payload))
    with pytest.raises(core_grant.CoreGrantDenied, match="execution_grant_operation_scope_invalid"):
        core_grant.verify_core_grant(
            "W28", "GRANT-" + "a" * 32, "core-grant-token-long-enough-123"
        )


def test_remote_plain_http_core_url_rejected_before_token_send(monkeypatch):
    monkeypatch.setenv("ROOM_HOP_CORE_URL", "http://core.example:8000")
    monkeypatch.setattr(
        core_grant,
        "open_core_url",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("must not send")),
    )
    with pytest.raises(core_grant.CoreGrantUnavailable, match="core_transport_must_use_https"):
        core_grant.verify_core_grant(
            "W28", "GRANT-" + "a" * 32, "core-grant-token-long-enough-123"
        )


def test_core_url_userinfo_rejected_before_token_send(monkeypatch):
    monkeypatch.setenv("ROOM_HOP_CORE_URL", "https://user:dummy-password@core.example:8000")
    monkeypatch.setattr(
        core_grant,
        "open_core_url",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("must not send")),
    )
    with pytest.raises(core_grant.CoreGrantUnavailable, match="core_url_invalid"):
        core_grant.verify_core_grant(
            "W28", "GRANT-" + "a" * 32, "core-grant-token-long-enough-123"
        )
