from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

EMPTY_WORKSPACE_SHA256 = hashlib.sha256(b"").hexdigest()


def test_core_http_entrypoint_keeps_meeting_api_and_fails_closed_without_authority(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("ROOM_HOP_MEETINGS_DIR", str(tmp_path / "meetings"))
    monkeypatch.delenv("ROOM_HOP_EXECUTION_IDENTITIES_JSON", raising=False)
    monkeypatch.delenv("ROOM_HOP_EXECUTION_WORKS_JSON", raising=False)
    monkeypatch.delenv("ROOM_HOP_EXECUTION_STORE_PATH", raising=False)

    from room_hop_mcp.core_http_main import build_app

    client = TestClient(build_app())
    meetings = client.get("/meetings")
    assert meetings.status_code == 200
    assert meetings.json() == {"meetings": []}

    execution = client.post(
        "/works/W28/execution-grants",
        json={"purpose": "pytest_run"},
    )
    assert execution.status_code == 503
    assert execution.json()["detail"] == "execution_authority_not_configured"


def test_core_http_entrypoint_mounts_configured_core_grant_authority(tmp_path, monkeypatch):
    root = tmp_path / "W28"
    workspace = root / "workspace"
    evidence = root / "evidence"
    workspace.mkdir(parents=True)
    evidence.mkdir()
    credential = "core-test-service-credential-long-enough-123"
    monkeypatch.setenv(
        "ROOM_HOP_EXECUTION_IDENTITIES_JSON",
        json.dumps({"w14-execution-host": hashlib.sha256(credential.encode()).hexdigest()}),
    )
    monkeypatch.setenv(
        "ROOM_HOP_EXECUTION_WORKS_JSON",
        json.dumps({
            "W28": {
                "work_name": "W28-test",
                "allowed_identities": ["w14-execution-host"],
                "workspace_root": str(root),
                "execution_workspace": str(workspace),
                "evidence_root": str(evidence),
                "source_sha256": EMPTY_WORKSPACE_SHA256,
                "allowed_purposes": ["room_hop_execute"],
                "allowed_operations": ["browser.observe.blank.v1"],
            }
        }),
    )
    monkeypatch.setenv("ROOM_HOP_EXECUTION_STORE_PATH", str(tmp_path / "authority.jsonl"))
    monkeypatch.setenv("ROOM_HOP_MEETINGS_DIR", str(tmp_path / "meetings"))

    from room_hop_mcp.core_http_main import build_app

    client = TestClient(build_app())
    issued = client.post(
        "/works/W28/execution-grants",
        headers={"X-ROOM-HOP-SERVICE-CREDENTIAL": credential},
        json={
            "purpose": "room_hop_execute",
            "operation": "browser.observe.blank.v1",
            "max_timeout_seconds": 45,
        },
    )
    assert issued.status_code == 200
    grant = issued.json()
    assert grant["work_id"] == "W28"
    assert grant["identity"] == "w14-execution-host"
    assert grant["source_sha256"] == EMPTY_WORKSPACE_SHA256

    validated = client.get(
        f"/works/W28/execution-grants/{grant['grant_id']}/validate",
        headers={"Authorization": "Bearer " + grant["grant_token"]},
    )
    assert validated.status_code == 200
    assert validated.json()["policy_revision"] == grant["policy_revision"]
