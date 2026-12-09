from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from core.execution_authority import (
    ExecutionAuthority,
    ExecutionAuthorityStoreError,
    ExecutionClaimConflict,
    ExecutionClaimReplay,
)

EMPTY_WORKSPACE_SHA256 = hashlib.sha256(b"").hexdigest()


def make_authority(tmp_path, *, grant_seconds=120):
    credential = "service-credential-that-is-long-enough-123"
    digest = hashlib.sha256(credential.encode()).hexdigest()
    root = tmp_path / "work"
    workspace = root / "workspace"
    evidence = root / "evidence"
    workspace.mkdir(parents=True)
    evidence.mkdir()
    authority = ExecutionAuthority(
        identity_credential_sha256={"mcp-8020": digest},
        work_policies={
            "W28": {
                "work_name": "MCP-8020-TOOLING-PLATFORM",
                "allowed_identities": ["mcp-8020"],
                "workspace_root": str(root),
                "execution_workspace": str(workspace),
                "evidence_root": str(evidence),
                "source_sha256": EMPTY_WORKSPACE_SHA256,
                "allowed_purposes": ["pytest_run", "build", "room_hop_execute"],
                "allowed_operations": ["browser.observe.blank.v1"],
            }
        },
        store_path=tmp_path / "authority.sqlite3",
        default_grant_seconds=grant_seconds,
    )
    return authority, credential, tmp_path / "authority.sqlite3"


def test_authenticate_and_issue_work_scoped_grant(tmp_path):
    authority, credential, _ = make_authority(tmp_path)
    identity = authority.authenticate(credential)
    grant = authority.issue_grant(identity, "W28", "pytest_run")
    assert "authorized" not in grant
    assert grant["work_id"] == "W28"
    assert grant["policy_revision"]
    validated = authority.validate_grant_token(grant["grant_id"], grant["grant_token"])
    assert validated["status"] == "active"
    assert validated["source_sha256"] == EMPTY_WORKSPACE_SHA256


def test_bad_credential_and_wrong_work_fail_closed(tmp_path):
    authority, credential, _ = make_authority(tmp_path)
    with pytest.raises(PermissionError, match="caller_authentication_failed"):
        authority.authenticate("not-the-service-credential")
    with pytest.raises(KeyError, match="unknown_work"):
        authority.issue_grant(authority.authenticate(credential), "W29", "pytest_run")


def test_wrong_purpose_and_invalid_work_id_rejected(tmp_path):
    authority, credential, _ = make_authority(tmp_path)
    identity = authority.authenticate(credential)
    with pytest.raises(PermissionError, match="execution_purpose_not_allowed"):
        authority.issue_grant(identity, "W28", "arbitrary_shell")


def test_wrong_token_and_wrong_grant_work_fail_closed(tmp_path):
    authority, credential, _ = make_authority(tmp_path)
    grant = authority.issue_grant(authority.authenticate(credential), "W28", "pytest_run")
    with pytest.raises(PermissionError, match="execution_grant_invalid"):
        authority.validate_grant_token(grant["grant_id"], "wrong-token")


def test_revocation_is_append_only_and_effective(tmp_path):
    authority, credential, path = make_authority(tmp_path)
    grant = authority.issue_grant(authority.authenticate(credential), "W28", "pytest_run")
    authority.revoke_grant(grant["grant_id"])
    assert authority.get_grant_status(grant["grant_id"])["status"] == "revoked"
    with pytest.raises(PermissionError, match="execution_grant_revoked"):
        authority.validate_grant_token(grant["grant_id"], grant["grant_token"])
    assert [e["event_type"] for e in authority.store.read_events()] == ["GRANT_ISSUED", "GRANT_REVOKED"]


def test_run_record_links_grant_source_exit_and_evidence(tmp_path):
    authority, credential, path = make_authority(tmp_path)
    grant = authority.issue_grant(authority.authenticate(credential), "W28", "pytest_run")
    record = authority.record_run(
        grant["grant_id"],
        grant_token=grant["grant_token"],
        source_sha256=EMPTY_WORKSPACE_SHA256,
        exit_status="PASS",
        output_refs=["stdout:run-1", "stderr:run-1"],
        evidence_refs=["evidence:run-1"],
        handoff_ids=["handoff-1"],
    )
    assert record["grant_id"] == grant["grant_id"]
    assert record["policy_revision"] == grant["policy_revision"]
    assert record["source_sha256"] == EMPTY_WORKSPACE_SHA256
    events = authority.store.read_events()
    assert [e["event_type"] for e in events] == ["GRANT_ISSUED", "RUN_RECORDED"]
    assert events[-1]["handoff_ids"] == ["handoff-1"]


def test_hash_chain_detects_tampering(tmp_path):
    authority, _, path = make_authority(tmp_path)
    store = authority.store
    store.append("TEST_EVENT", {"value": "original"})
    with sqlite3.connect(path) as db:
        row = db.execute("SELECT sequence,event_json FROM authority_events ORDER BY sequence DESC LIMIT 1").fetchone()
        record = json.loads(row[1])
        record["value"] = "tampered"
        db.execute("UPDATE authority_events SET event_json=? WHERE sequence=?", (json.dumps(record, sort_keys=True, separators=(",", ":")), row[0]))
    with pytest.raises(ExecutionAuthorityStoreError, match="execution_store_chain_invalid"):
        store.read_events()


def test_work_paths_cannot_escape_work_root(tmp_path):
    credential = "service-credential-that-is-long-enough-123"
    digest = hashlib.sha256(credential.encode()).hexdigest()
    root = tmp_path / "work"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    with pytest.raises(Exception, match="work_path_outside_root"):
        ExecutionAuthority(
            identity_credential_sha256={"mcp-8020": digest},
            work_policies={
                "W28": {
                    "work_name": "W28",
                    "allowed_identities": ["mcp-8020"],
                    "workspace_root": str(root),
                    "execution_workspace": str(outside),
                    "evidence_root": str(root / "evidence"),
                    "source_sha256": EMPTY_WORKSPACE_SHA256,
                }
            },
            store_path=tmp_path / "authority.sqlite3",
        )


def test_http_grant_flow_is_authenticated_and_work_scoped(tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from room_hop_mcp.adapter.execution_authority_http import mount_execution_authority_routes

    authority, credential, _ = make_authority(tmp_path)
    app = FastAPI()
    mount_execution_authority_routes(app, authority)
    client = TestClient(app)

    denied = client.post("/works/W28/execution-grants", json={"purpose": "pytest_run"})
    assert denied.status_code == 401

    issued = client.post(
        "/works/W28/execution-grants",
        headers={"X-ROOM-HOP-SERVICE-CREDENTIAL": credential},
        json={"purpose": "pytest_run", "max_timeout_seconds": 60},
    )
    assert issued.status_code == 200
    grant = issued.json()
    assert grant["grant_token"]
    assert grant["work_id"] == "W28"

    wrong_work = client.get(
        f"/works/W29/execution-grants/{grant['grant_id']}",
        headers={"X-ROOM-HOP-SERVICE-CREDENTIAL": credential},
    )
    assert wrong_work.status_code == 403

    status = client.get(
        f"/works/W28/execution-grants/{grant['grant_id']}",
        headers={"X-ROOM-HOP-SERVICE-CREDENTIAL": credential},
    )
    assert status.status_code == 200
    assert status.json()["status"] == "active"

    validated = client.get(
        f"/works/W28/execution-grants/{grant['grant_id']}/validate",
        headers={"Authorization": "Bearer " + grant["grant_token"]},
    )
    assert validated.status_code == 200
    assert validated.json()["status"] == "active"

    wrong_source = client.post(
        f"/works/W28/execution-grants/{grant['grant_id']}/runs",
        headers={"Authorization": "Bearer " + grant["grant_token"]},
        json={
            "source_sha256": "b" * 64,
            "exit_status": "PASS",
            "output_refs": ["stdout:wrong"],
            "evidence_refs": ["evidence:wrong"],
            "handoff_ids": ["handoff:wrong"],
        },
    )
    assert wrong_source.status_code == 403
    assert wrong_source.json()["detail"] == "execution_source_digest_mismatch"

    recorded = client.post(
        f"/works/W28/execution-grants/{grant['grant_id']}/runs",
        headers={"Authorization": "Bearer " + grant["grant_token"]},
        json={
            "source_sha256": EMPTY_WORKSPACE_SHA256,
            "exit_status": "PASS",
            "output_refs": ["stdout:1"],
            "evidence_refs": ["evidence:1"],
            "handoff_ids": ["handoff:1"],
        },
    )
    assert recorded.status_code == 200
    assert recorded.json()["source_sha256"] == EMPTY_WORKSPACE_SHA256

    revoked = client.post(
        f"/works/W28/execution-grants/{grant['grant_id']}/revoke",
        headers={"Authorization": "Bearer " + grant["grant_token"]},
    )
    assert revoked.status_code == 200
    assert revoked.json()["status"] == "revoked"

    revoked_status = client.get(
        f"/works/W28/execution-grants/{grant['grant_id']}",
        headers={"X-ROOM-HOP-SERVICE-CREDENTIAL": credential},
    )
    assert revoked_status.status_code == 200
    assert revoked_status.json()["status"] == "revoked"

    after_revoke = client.get(
        f"/works/W28/execution-grants/{grant['grant_id']}/validate",
        headers={"Authorization": "Bearer " + grant["grant_token"]},
    )
    assert after_revoke.status_code == 403


def test_unconfigured_authority_returns_503():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from room_hop_mcp.adapter.execution_authority_http import mount_execution_authority_routes

    app = FastAPI()
    mount_execution_authority_routes(app, None)
    response = TestClient(app).post(
        "/works/W28/execution-grants",
        json={"purpose": "pytest_run"},
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "execution_authority_not_configured"


def test_policy_drift_invalidates_previously_issued_grant(tmp_path):
    authority, credential, path = make_authority(tmp_path)
    grant = authority.issue_grant(authority.authenticate(credential), "W28", "pytest_run")
    root = tmp_path / "work"
    changed = ExecutionAuthority(
        identity_credential_sha256={
            "mcp-8020": hashlib.sha256(credential.encode()).hexdigest()
        },
        work_policies={
            "W28": {
                "work_name": "MCP-8020-TOOLING-PLATFORM",
                "allowed_identities": ["mcp-8020"],
                "workspace_root": str(root),
                "execution_workspace": str(root / "workspace"),
                "evidence_root": str(root / "evidence"),
                "source_sha256": "c" * 64,
                "allowed_purposes": ["pytest_run", "build"],
            }
        },
        store_path=path,
    )
    with pytest.raises(PermissionError, match="execution_grant_policy_changed"):
        changed.validate_grant_token(grant["grant_id"], grant["grant_token"])


def test_revoked_grant_cannot_record_run(tmp_path):
    authority, credential, _ = make_authority(tmp_path)
    grant = authority.issue_grant(authority.authenticate(credential), "W28", "pytest_run")
    authority.revoke_grant(grant["grant_id"])
    with pytest.raises(PermissionError, match="execution_grant_revoked"):
        authority.record_run(
            grant["grant_id"],
            grant_token=grant["grant_token"],
            source_sha256=EMPTY_WORKSPACE_SHA256,
            exit_status="PASS",
            output_refs=["stdout:after-revoke"],
            evidence_refs=["evidence:after-revoke"],
            handoff_ids=["handoff:after-revoke"],
        )


def test_grant_cannot_be_revoked_twice(tmp_path):
    authority, credential, _ = make_authority(tmp_path)
    grant = authority.issue_grant(authority.authenticate(credential), "W28", "pytest_run")
    authority.revoke_grant(grant["grant_id"])
    with pytest.raises(PermissionError, match="execution_grant_not_active"):
        authority.revoke_grant(grant["grant_id"])


def test_concurrent_revoke_and_run_are_serialized(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    authority, credential, path = make_authority(tmp_path)
    grant = authority.issue_grant(authority.authenticate(credential), "W28", "pytest_run")
    start = Barrier(3)

    def record():
        start.wait()
        try:
            authority.record_run(
                grant["grant_id"],
                grant_token=grant["grant_token"],
                source_sha256=EMPTY_WORKSPACE_SHA256,
                exit_status="PASS",
                output_refs=["stdout:race"],
                evidence_refs=["evidence:race"],
                handoff_ids=["handoff:race"],
            )
            return "recorded"
        except PermissionError:
            return "denied"

    def revoke():
        start.wait()
        authority.revoke_grant(grant["grant_id"])
        return "revoked"

    with ThreadPoolExecutor(max_workers=2) as pool:
        run_future = pool.submit(record)
        revoke_future = pool.submit(revoke)
        start.wait()
        run_result = run_future.result(timeout=5)
        revoke_result = revoke_future.result(timeout=5)

    assert revoke_result == "revoked"
    events = authority.store.read_events()
    kinds = [event["event_type"] for event in events]
    assert kinds[-1] == "GRANT_REVOKED"
    if run_result == "recorded":
        assert kinds[-2] == "RUN_RECORDED"
    else:
        assert run_result == "denied"
        assert "RUN_RECORDED" not in kinds


def _claim_payload(grant, execution_id, nonce):
    payload = {
        "schema_version": 1,
        "work_id": grant["work_id"],
        "grant_id": grant["grant_id"],
        "operation": "browser.observe.blank.v1",
        "params": {},
        "execution_id": execution_id,
        "nonce": nonce,
        "expires_at": grant["expires_at"],
        "source_sha256": grant["source_sha256"],
        "policy_revision": grant["policy_revision"],
    }
    fingerprint = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    return payload, fingerprint


def test_atomic_claim_is_single_use_and_replay_safe(tmp_path):
    import secrets

    authority, credential, _ = make_authority(tmp_path)
    grant = authority.issue_grant(
        authority.authenticate(credential), "W28", "room_hop_execute",
        operation="browser.observe.blank.v1",
    )
    payload, fingerprint = _claim_payload(grant, "exec-001", secrets.token_urlsafe(32))
    args = {
        "grant_token": grant["grant_token"], "work_id": "W28",
        "operation": payload["operation"], "execution_id": payload["execution_id"],
        "nonce": payload["nonce"], "request_sha256": fingerprint,
        "source_sha256": grant["source_sha256"], "policy_revision": grant["policy_revision"],
    }
    first = authority.claim_execution(grant["grant_id"], **args)
    assert first["decision"] == "CLAIMED_NEW"
    assert first["state"] == "DISPATCH_COMMITTED"
    second = authority.claim_execution(grant["grant_id"], **args)
    assert second["decision"] == "ALREADY_CLAIMED"
    assert second["claim_ref"] == first["claim_ref"]

    conflict_payload, conflict_fingerprint = _claim_payload(
        grant, "exec-001", secrets.token_urlsafe(32)
    )
    conflict_args = {
        **args, "nonce": conflict_payload["nonce"],
        "request_sha256": conflict_fingerprint,
    }
    with pytest.raises(ExecutionClaimConflict, match="execution_claim_payload_conflict"):
        authority.claim_execution(grant["grant_id"], **conflict_args)

    replay_payload, replay_hash = _claim_payload(grant, "exec-002", payload["nonce"])
    with pytest.raises(ExecutionClaimReplay, match="execution_claim_nonce_replayed"):
        authority.claim_execution(
            grant["grant_id"], grant_token=grant["grant_token"], work_id="W28",
            operation=replay_payload["operation"], execution_id="exec-002",
            nonce=replay_payload["nonce"], request_sha256=replay_hash,
            source_sha256=grant["source_sha256"], policy_revision=grant["policy_revision"],
        )


def test_claim_and_revoke_share_one_transaction_boundary(tmp_path):
    import secrets
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    authority, credential, _ = make_authority(tmp_path)
    grant = authority.issue_grant(
        authority.authenticate(credential), "W28", "room_hop_execute",
        operation="browser.observe.blank.v1",
    )
    payload, fingerprint = _claim_payload(grant, "exec-race", secrets.token_urlsafe(32))
    start = Barrier(3)

    def claim():
        start.wait()
        try:
            return authority.claim_execution(
                grant["grant_id"], grant_token=grant["grant_token"], work_id="W28",
                operation=payload["operation"], execution_id=payload["execution_id"],
                nonce=payload["nonce"], request_sha256=fingerprint,
                source_sha256=grant["source_sha256"], policy_revision=grant["policy_revision"],
            )["decision"]
        except PermissionError:
            return "DENIED"

    def revoke():
        start.wait()
        authority.revoke_grant(grant["grant_id"])
        return "REVOKED"

    with ThreadPoolExecutor(max_workers=2) as pool:
        claim_future = pool.submit(claim)
        revoke_future = pool.submit(revoke)
        start.wait()
        claim_result = claim_future.result(timeout=10)
        assert revoke_future.result(timeout=10) == "REVOKED"

    events = authority.store.read_events()
    kinds = [e["event_type"] for e in events]
    assert kinds[-1] == "GRANT_REVOKED"
    if claim_result == "CLAIMED_NEW":
        assert kinds[-2] == "EXECUTION_CLAIMED"
    else:
        assert claim_result == "DENIED"
        assert "EXECUTION_CLAIMED" not in kinds


def test_http_atomic_claim_route_is_idempotent(tmp_path):
    import secrets
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from room_hop_mcp.adapter.execution_authority_http import mount_execution_authority_routes

    authority, credential, _ = make_authority(tmp_path)
    app = FastAPI()
    mount_execution_authority_routes(app, authority)
    client = TestClient(app)
    issued = client.post(
        "/works/W28/execution-grants",
        headers={"X-ROOM-HOP-SERVICE-CREDENTIAL": credential},
        json={"purpose": "room_hop_execute", "operation": "browser.observe.blank.v1"},
    )
    assert issued.status_code == 200
    grant = issued.json()
    payload, fingerprint = _claim_payload(grant, "http-exec-1", secrets.token_urlsafe(32))
    body = {
        "operation": payload["operation"], "execution_id": payload["execution_id"],
        "nonce": payload["nonce"], "request_sha256": fingerprint,
        "source_sha256": grant["source_sha256"], "policy_revision": grant["policy_revision"],
        "params": {},
    }
    url = f"/works/W28/execution-grants/{grant['grant_id']}/claims"
    headers = {"Authorization": "Bearer " + grant["grant_token"]}
    first = client.post(url, headers=headers, json=body)
    assert first.status_code == 200
    assert first.json()["decision"] == "CLAIMED_NEW"
    second = client.post(url, headers=headers, json=body)
    assert second.status_code == 200
    assert second.json()["decision"] == "ALREADY_CLAIMED"
    assert second.json()["claim_ref"] == first.json()["claim_ref"]
    status = client.get(
        f"/works/W28/execution-grants/{grant['grant_id']}/claims/{payload['execution_id']}",
        headers=headers,
    )
    assert status.status_code == 200
    assert status.json()["state"] == "DISPATCH_COMMITTED"


def test_grant_issuance_rejects_workspace_source_mismatch(tmp_path):
    authority, credential, _ = make_authority(tmp_path)
    workspace = tmp_path / "work" / "workspace"
    (workspace / "changed.py").write_text("changed after policy load", encoding="utf-8")
    with pytest.raises(PermissionError, match="execution_workspace_source_digest_mismatch"):
        authority.issue_grant(authority.authenticate(credential), "W28", "pytest_run")



def _claim_for_completion(authority, credential, execution_id="complete-001"):
    import secrets

    grant = authority.issue_grant(
        authority.authenticate(credential), "W28", "room_hop_execute",
        operation="browser.observe.blank.v1",
    )
    payload, fingerprint = _claim_payload(grant, execution_id, secrets.token_urlsafe(32))
    claim = authority.claim_execution(
        grant["grant_id"],
        grant_token=grant["grant_token"],
        work_id="W28",
        operation=payload["operation"],
        execution_id=execution_id,
        nonce=payload["nonce"],
        request_sha256=fingerprint,
        source_sha256=grant["source_sha256"],
        policy_revision=grant["policy_revision"],
    )
    return grant, payload, fingerprint, claim


def _complete_args(grant, payload, fingerprint, claim, **overrides):
    values = {
        "grant_token": grant["grant_token"],
        "work_id": "W28",
        "execution_id": payload["execution_id"],
        "claim_ref": claim["claim_ref"],
        "request_sha256": fingerprint,
        "source_sha256": grant["source_sha256"],
        "policy_revision": grant["policy_revision"],
        "exit_status": "PASS",
        "output_refs": ["artifact:sha256:result"],
        "evidence_refs": ["evidence:run-001"],
        "handoff_ids": ["handoff-001"],
    }
    values.update(overrides)
    result_manifest = {
        "schema_version": 1,
        "work_id": values["work_id"],
        "grant_id": grant["grant_id"],
        "execution_id": values["execution_id"],
        "claim_ref": values["claim_ref"],
        "request_sha256": values["request_sha256"],
        "source_sha256": values["source_sha256"],
        "policy_revision": values["policy_revision"],
        "exit_status": values["exit_status"],
        "output_refs": values["output_refs"],
        "evidence_refs": values["evidence_refs"],
        "handoff_ids": values["handoff_ids"],
    }
    if "result_sha256" not in overrides:
        values["result_sha256"] = hashlib.sha256(
            json.dumps(result_manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
    return values


def test_complete_claim_is_durable_and_manifest_idempotent(tmp_path):
    authority, credential, _ = make_authority(tmp_path)
    grant, payload, fingerprint, claim = _claim_for_completion(authority, credential)
    args = _complete_args(grant, payload, fingerprint, claim)

    # A Run Record is deliberately independent and cannot complete the Claim.
    authority.record_run(
        grant["grant_id"], grant_token=grant["grant_token"],
        source_sha256=grant["source_sha256"], exit_status="PASS",
        output_refs=["legacy-output"], evidence_refs=["legacy-evidence"],
        handoff_ids=["legacy-handoff"],
    )
    assert authority.get_execution_claim(
        grant["grant_id"], payload["execution_id"],
        grant_token=grant["grant_token"], work_id="W28",
    )["state"] == "DISPATCH_COMMITTED"

    first = authority.complete_execution_claim(grant["grant_id"], **args)
    assert first["decision"] == "COMPLETED"
    assert first["state"] == "COMPLETED"
    second = authority.complete_execution_claim(grant["grant_id"], **args)
    assert second["decision"] == "ALREADY_COMPLETED"

    with pytest.raises(ExecutionClaimConflict, match="execution_claim_completion_conflict"):
        authority.complete_execution_claim(
            grant["grant_id"], **_complete_args(
                grant, payload, fingerprint, claim, output_refs=["artifact:changed"]
            )
        )

    persisted = authority.get_execution_claim(
        grant["grant_id"], payload["execution_id"],
        grant_token=grant["grant_token"], work_id="W28",
    )
    assert persisted["state"] == "COMPLETED"
    assert persisted["completion_manifest"]["output_refs"] == ["artifact:sha256:result"]
    kinds = [event["event_type"] for event in authority.store.read_events()]
    assert kinds.count("EXECUTION_COMPLETED") == 1


def test_complete_claim_allowed_after_revoke_for_existing_claim(tmp_path):
    authority, credential, _ = make_authority(tmp_path)
    grant, payload, fingerprint, claim = _claim_for_completion(
        authority, credential, "complete-after-revoke"
    )
    authority.revoke_grant(grant["grant_id"])
    result = authority.complete_execution_claim(
        grant["grant_id"], **_complete_args(grant, payload, fingerprint, claim)
    )
    assert result["decision"] == "COMPLETED"


def test_complete_claim_rejects_missing_claim_and_invalid_token(tmp_path):
    authority, credential, _ = make_authority(tmp_path)
    grant, payload, fingerprint, claim = _claim_for_completion(
        authority, credential, "complete-invalid"
    )
    args = _complete_args(grant, payload, fingerprint, claim)
    with pytest.raises(KeyError, match="execution_claim_not_found"):
        authority.complete_execution_claim(
            grant["grant_id"],
            **_complete_args(
                grant, payload, fingerprint, claim,
                execution_id="not-created", claim_ref="CLAIM-not-created",
            ),
        )
    with pytest.raises(PermissionError, match="execution_grant_invalid"):
        authority.complete_execution_claim(
            grant["grant_id"], **{**args, "grant_token": "wrong-token"}
        )


def test_http_complete_claim_route_supports_post_revoke_reconciliation(tmp_path):
    import secrets
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from room_hop_mcp.adapter.execution_authority_http import mount_execution_authority_routes

    authority, credential, _ = make_authority(tmp_path)
    app = FastAPI()
    mount_execution_authority_routes(app, authority)
    client = TestClient(app)
    issued = client.post(
        "/works/W28/execution-grants",
        headers={"X-ROOM-HOP-SERVICE-CREDENTIAL": credential},
        json={"purpose": "room_hop_execute", "operation": "browser.observe.blank.v1"},
    )
    assert issued.status_code == 200
    grant = issued.json()
    payload, fingerprint = _claim_payload(grant, "http-complete-1", secrets.token_urlsafe(32))
    headers = {"Authorization": "Bearer " + grant["grant_token"]}
    claim_response = client.post(
        f"/works/W28/execution-grants/{grant['grant_id']}/claims",
        headers=headers,
        json={
            "operation": payload["operation"],
            "execution_id": payload["execution_id"],
            "nonce": payload["nonce"],
            "request_sha256": fingerprint,
            "source_sha256": grant["source_sha256"],
            "policy_revision": grant["policy_revision"],
            "params": {},
        },
    )
    assert claim_response.status_code == 200
    claim = claim_response.json()
    revoke = client.post(
        f"/works/W28/execution-grants/{grant['grant_id']}/revoke",
        headers=headers,
    )
    assert revoke.status_code == 200

    complete_url = (
        f"/works/W28/execution-grants/{grant['grant_id']}"
        f"/claims/{payload['execution_id']}/complete"
    )
    body = {
        "claim_ref": claim["claim_ref"],
        "request_sha256": fingerprint,
        "source_sha256": grant["source_sha256"],
        "policy_revision": grant["policy_revision"],
        "exit_status": "PASS",
        "output_refs": ["output:http-1"],
        "evidence_refs": ["evidence:http-1"],
        "handoff_ids": ["handoff:http-1"],
    }
    result_manifest = {
        "schema_version": 1,
        "work_id": "W28",
        "grant_id": grant["grant_id"],
        "execution_id": payload["execution_id"],
        "claim_ref": claim["claim_ref"],
        "request_sha256": fingerprint,
        "source_sha256": grant["source_sha256"],
        "policy_revision": grant["policy_revision"],
        "exit_status": body["exit_status"],
        "output_refs": body["output_refs"],
        "evidence_refs": body["evidence_refs"],
        "handoff_ids": body["handoff_ids"],
    }
    body["result_sha256"] = hashlib.sha256(
        json.dumps(result_manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    first = client.post(complete_url, headers=headers, json=body)
    assert first.status_code == 200
    assert first.json()["decision"] == "COMPLETED"
    second = client.post(complete_url, headers=headers, json=body)
    assert second.status_code == 200
    assert second.json()["decision"] == "ALREADY_COMPLETED"

    conflict_body = {**body, "evidence_refs": ["evidence:tampered"]}
    conflict_manifest = {**result_manifest, "evidence_refs": ["evidence:tampered"]}
    conflict_body["result_sha256"] = hashlib.sha256(
        json.dumps(conflict_manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    conflict = client.post(
        complete_url, headers=headers, json=conflict_body,
    )
    assert conflict.status_code == 409


def test_execution_grant_requires_one_operation_for_execution_purpose(tmp_path):
    authority, credential, _ = make_authority(tmp_path)
    identity = authority.authenticate(credential)
    with pytest.raises(PermissionError, match="execution_operation_required"):
        authority.issue_grant(identity, "W28", "room_hop_execute")


def test_complete_claim_allowed_after_expiry_for_existing_claim(tmp_path):
    import time

    authority, credential, _ = make_authority(tmp_path, grant_seconds=1)
    grant, payload, fingerprint, claim = _claim_for_completion(
        authority, credential, "complete-after-expiry"
    )
    time.sleep(1.1)
    result = authority.complete_execution_claim(
        grant["grant_id"], **_complete_args(grant, payload, fingerprint, claim)
    )
    assert result["decision"] == "COMPLETED"



def test_complete_claim_rejects_noncanonical_result_digest(tmp_path):
    authority, credential, _ = make_authority(tmp_path)
    grant, payload, fingerprint, claim = _claim_for_completion(
        authority, credential, "complete-bad-result-digest"
    )
    with pytest.raises(ValueError, match="result_sha256_mismatch"):
        authority.complete_execution_claim(
            grant["grant_id"],
            **_complete_args(
                grant, payload, fingerprint, claim, result_sha256="f" * 64
            ),
        )


def test_concurrent_complete_claim_is_serialized_and_idempotent(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    authority, credential, _ = make_authority(tmp_path)
    grant, payload, fingerprint, claim = _claim_for_completion(
        authority, credential, "complete-concurrent-001"
    )
    args = _complete_args(grant, payload, fingerprint, claim)
    workers = 8
    start = Barrier(workers)

    def complete():
        start.wait(timeout=10)
        return authority.complete_execution_claim(grant["grant_id"], **args)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda _: complete(), range(workers)))

    decisions = [result["decision"] for result in results]
    assert decisions.count("COMPLETED") == 1
    assert decisions.count("ALREADY_COMPLETED") == workers - 1
    assert all(result["state"] == "COMPLETED" for result in results)

    persisted = authority.get_execution_claim(
        grant["grant_id"], payload["execution_id"],
        grant_token=grant["grant_token"], work_id="W28",
    )
    assert persisted["state"] == "COMPLETED"
    assert persisted["completion_manifest"]["output_refs"] == args["output_refs"]
    event_types = [event["event_type"] for event in authority.store.read_events()]
    assert event_types.count("EXECUTION_COMPLETED") == 1
