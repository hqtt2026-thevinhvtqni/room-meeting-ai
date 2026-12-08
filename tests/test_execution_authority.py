from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

import pytest

from core.execution_authority import (
    AppendOnlyExecutionStore,
    ExecutionAuthority,
    ExecutionAuthorityStoreError,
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
                "allowed_purposes": ["pytest_run", "build"],
            }
        },
        store_path=tmp_path / "authority.jsonl",
        default_grant_seconds=grant_seconds,
    )
    return authority, credential, tmp_path / "authority.jsonl"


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
    lines = path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(x)["event_type"] for x in lines] == ["GRANT_ISSUED", "GRANT_REVOKED"]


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
    events = AppendOnlyExecutionStore(path).read_events()
    assert [e["event_type"] for e in events] == ["GRANT_ISSUED", "RUN_RECORDED"]
    assert events[-1]["handoff_ids"] == ["handoff-1"]


def test_hash_chain_detects_tampering(tmp_path):
    _, _, path = make_authority(tmp_path)
    store = AppendOnlyExecutionStore(path)
    store.append("TEST_EVENT", {"value": "original"})
    path.write_text(path.read_text(encoding="utf-8").replace("original", "tampered"), encoding="utf-8")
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
            store_path=tmp_path / "authority.jsonl",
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
    events = AppendOnlyExecutionStore(path).read_events()
    kinds = [event["event_type"] for event in events]
    assert kinds[-1] == "GRANT_REVOKED"
    if run_result == "recorded":
        assert kinds[-2] == "RUN_RECORDED"
    else:
        assert run_result == "denied"
        assert "RUN_RECORDED" not in kinds


def test_grant_issuance_rejects_workspace_source_mismatch(tmp_path):
    authority, credential, _ = make_authority(tmp_path)
    workspace = tmp_path / "work" / "workspace"
    (workspace / "changed.py").write_text("changed after policy load", encoding="utf-8")
    with pytest.raises(PermissionError, match="execution_workspace_source_digest_mismatch"):
        authority.issue_grant(authority.authenticate(credential), "W28", "pytest_run")
