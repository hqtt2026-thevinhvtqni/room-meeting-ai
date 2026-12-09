from __future__ import annotations

import json

import pytest

from protected_ingress import (
    CoreClaimVerifier,
    DurableW10ExecutionLedger,
    ProtectedIngressError,
    W10ProtectedIngress,
)


def _body():
    return {
        "schema_version": 1,
        "work_id": "W70",
        "grant_id": "GRANT-1",
        "grant_token": "grant-token-secret",
        "execution_id": "exec-1",
        "nonce": "n" * 40,
        "claim_ref": "CLAIM-1",
        "request_sha256": "a" * 64,
        "source_sha256": "b" * 64,
        "policy_revision": "c" * 64,
        "operation": "w70.contract-tests.v1",
        "timeout_seconds": 30,
    }


class FakeVerifier:
    def __init__(self):
        self.calls = 0
    def verify(self, body):
        self.calls += 1
        return {
            "work_id": body["work_id"], "execution_workspace": "/tmp/w70/workspace",
            "evidence_root": "/tmp/w70/evidence", "max_timeout_seconds": 60,
        }


def _ingress(tmp_path):
    verifier = FakeVerifier()
    ledger = DurableW10ExecutionLedger(str(tmp_path / "w10-ledger.sqlite3"))
    ingress = W10ProtectedIngress(
        credential="w14-service-credential-" + "x" * 32,
        registry={"w70.contract-tests.v1": {
            "operation": "run_pytest",
            "arguments": {"paths": ["tests/contract"]},
        }},
        verifier=verifier,
        ledger=ledger,
    )
    return ingress, verifier


def test_only_w14_service_credential_can_enter(tmp_path):
    ingress, verifier = _ingress(tmp_path)
    with pytest.raises(PermissionError, match="w14_service_authentication_failed"):
        ingress.prepare(_body(), "wrong")
    assert verifier.calls == 0


def test_claim_verified_before_durable_reservation(tmp_path):
    ingress, verifier = _ingress(tmp_path)
    state, cached, prepared = ingress.prepare(
        _body(), "w14-service-credential-" + "x" * 32
    )
    assert state == "NEW"
    assert cached is None
    assert prepared["operation"] == "run_pytest"
    assert prepared["arguments"] == {"paths": ["tests/contract"]}
    assert verifier.calls == 1


def test_completed_execution_replay_returns_cached_result_without_new_dispatch(tmp_path):
    ingress, _ = _ingress(tmp_path)
    body = _body()
    credential = "w14-service-credential-" + "x" * 32
    state, _, prepared = ingress.prepare(body, credential)
    assert state == "NEW"
    result = {"status": "PASS", "execution_id": "exec-1", "claim_ref": "CLAIM-1",
              "stdout_ref": "stdout:1", "stderr_ref": "stderr:1", "evidence_ref": "evidence:1"}
    ingress.finish(prepared, result)
    replay_state, cached, replay_prepared = ingress.prepare(body, credential)
    assert replay_state == "COMPLETED"
    assert cached == result
    assert replay_prepared is None


def test_running_execution_replay_is_in_doubt_not_redispatched(tmp_path):
    ingress, _ = _ingress(tmp_path)
    credential = "w14-service-credential-" + "x" * 32
    state, _, _ = ingress.prepare(_body(), credential)
    assert state == "NEW"
    replay_state, cached, prepared = ingress.prepare(_body(), credential)
    assert replay_state == "IN_DOUBT"
    assert cached is None
    assert prepared is None


def test_same_execution_id_with_different_nonce_is_conflict(tmp_path):
    ingress, _ = _ingress(tmp_path)
    credential = "w14-service-credential-" + "x" * 32
    ingress.prepare(_body(), credential)
    replay = _body()
    replay["nonce"] = "z" * 40
    state, cached, prepared = ingress.prepare(replay, credential)
    assert state == "CONFLICT"
    assert cached is None
    assert prepared is None


def test_core_claim_verifier_requires_exact_grant_and_claim_bindings():
    body = _body()
    calls = []
    def transport(url, token, timeout):
        calls.append((url, token))
        if url.endswith("/validate"):
            return {
                "work_id": "W70", "grant_id": "GRANT-1", "purpose": "room_hop_execute",
                "operation": body["operation"], "status": "active",
                "source_sha256": body["source_sha256"],
                "policy_revision": body["policy_revision"], "max_timeout_seconds": 60,
            }
        return {
            "grant_id": "GRANT-1", "execution_id": "exec-1", "nonce": body["nonce"],
            "claim_ref": "CLAIM-1", "request_sha256": body["request_sha256"],
            "state": "DISPATCH_COMMITTED",
        }
    verifier = CoreClaimVerifier("http://localhost", transport=transport)
    grant = verifier.verify(body)
    assert grant["max_timeout_seconds"] == 60
    assert len(calls) == 2
    assert all(token == body["grant_token"] for _, token in calls)


def test_core_claim_verifier_blocks_claim_mismatch():
    body = _body()
    def transport(url, token, timeout):
        if url.endswith("/validate"):
            return {
                "work_id": "W70", "grant_id": "GRANT-1", "purpose": "room_hop_execute",
                "operation": body["operation"], "status": "active",
                "source_sha256": body["source_sha256"],
                "policy_revision": body["policy_revision"], "max_timeout_seconds": 60,
            }
        return {"grant_id": "GRANT-1", "execution_id": "exec-1", "nonce": "wrong",
                "claim_ref": "CLAIM-1", "request_sha256": body["request_sha256"],
                "state": "DISPATCH_COMMITTED"}
    verifier = CoreClaimVerifier("http://localhost", transport=transport)
    with pytest.raises(ProtectedIngressError, match="core_claim_binding_mismatch:nonce"):
        verifier.verify(body)


def test_remote_core_plain_http_is_rejected():
    with pytest.raises(ValueError, match="remote_core_authority_requires_https"):
        CoreClaimVerifier("http://core.internal")
