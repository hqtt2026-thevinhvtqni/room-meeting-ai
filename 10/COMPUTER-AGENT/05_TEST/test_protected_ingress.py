from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1] / "04_CODE"
if str(CODE) not in sys.path:
    sys.path.insert(0, str(CODE))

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
    def __init__(self, workspace):
        self.calls = 0
        self.fail = False
        self.workspace = Path(workspace)
    def verify(self, body):
        self.calls += 1
        if self.fail:
            raise ProtectedIngressError("grant_expired_after_completion")
        return {
            "work_id": body["work_id"], "execution_workspace": str(self.workspace),
            "evidence_root": "/tmp/w70/evidence", "max_timeout_seconds": 60,
        }


def _ingress(tmp_path):
    workspace = tmp_path / "workspace"
    (workspace / "tests" / "contract").mkdir(parents=True)
    (workspace / "tests" / "other").mkdir(parents=True)
    verifier = FakeVerifier(workspace)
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
    assert prepared["arguments"] == {
        "cwd": str((tmp_path / "workspace").resolve()),
        "paths": [str((tmp_path / "workspace" / "tests" / "contract").resolve())],
    }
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
    verifier = ingress.verifier
    verifier.fail = True  # Core Grant validation would now reject an expired/revoked Grant.
    replay_state, cached, replay_prepared = ingress.prepare(body, credential)
    assert replay_state == "COMPLETED"
    assert cached == result
    assert replay_prepared is None
    assert verifier.calls == 1  # Exact durable completion replay does not need a new Grant validation.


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


def test_core_claim_verifier_requires_exact_grant_and_claim_bindings(tmp_path):
    import hashlib
    from protected_ingress import workspace_source_sha256
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "source.py").write_text("value = 42\n", encoding="utf-8")
    body = _body()
    body["source_sha256"] = workspace_source_sha256(workspace)
    calls = []
    def transport(url, token, timeout):
        calls.append((url, token))
        if url.endswith("/validate"):
            return {
                "work_id": "W70", "grant_id": "GRANT-1", "purpose": "room_hop_execute",
                "operation": body["operation"], "status": "active",
                "source_sha256": body["source_sha256"],
                "policy_revision": body["policy_revision"], "max_timeout_seconds": 60,
                "execution_workspace": str(workspace),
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


def test_core_claim_verifier_blocks_claim_mismatch(tmp_path):
    from protected_ingress import workspace_source_sha256
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "source.py").write_text("value = 42\n", encoding="utf-8")
    body = _body()
    body["source_sha256"] = workspace_source_sha256(workspace)
    def transport(url, token, timeout):
        if url.endswith("/validate"):
            return {
                "work_id": "W70", "grant_id": "GRANT-1", "purpose": "room_hop_execute",
                "operation": body["operation"], "status": "active",
                "source_sha256": body["source_sha256"],
                "policy_revision": body["policy_revision"], "max_timeout_seconds": 60,
                "execution_workspace": str(workspace),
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



def test_http_protected_route_dispatches_once_and_replays_cached_result(tmp_path, monkeypatch):
    import http.client
    import threading
    import agent_api
    from http.server import ThreadingHTTPServer

    workspace = tmp_path / "workspace"
    evidence = tmp_path / "evidence"
    workspace.mkdir()
    evidence.mkdir()
    body = _body()
    prepared = {
        "body": body,
        "grant": {
            "execution_workspace": str(workspace),
            "evidence_root": str(evidence),
        },
        "operation": "run_pytest",
        "arguments": {"paths": ["tests/contract"]},
    }

    class FakeIngress:
        def __init__(self):
            self.done = None
            self.calls = 0
        def prepare(self, request_body, credential):
            assert credential == "w14-service-secret"
            if self.done:
                return "COMPLETED", self.done, None
            self.calls += 1
            return "NEW", None, prepared
        def finish(self, prepared_arg, response):
            self.done = response

    dispatched = []
    class FakeSupervisor:
        def __init__(self, **kwargs):
            assert kwargs["work_root"] == Path(agent_api.__file__).resolve().parents[1]
        def execute(self, request, timeout_seconds):
            dispatched.append((request["operation"], request["arguments"], timeout_seconds))
            return {"status": "PASS", "result": {"stdout": "pytest passed", "stderr": ""},
                    "cleanup": {"process_reaped": True}}

    ingress = FakeIngress()
    monkeypatch.setattr(agent_api, "_W10_PROTECTED_INGRESS", ingress)
    monkeypatch.setattr(agent_api, "ProcessSupervisor", FakeSupervisor)
    server = ThreadingHTTPServer(("127.0.0.1", 0), agent_api.Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        def post():
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
            raw = json.dumps(body).encode()
            connection.request(
                "POST", "/room-hop/execute", body=raw,
                headers={"Content-Type": "application/json",
                         "X-ROOM-HOP-W14-CREDENTIAL": "w14-service-secret"},
            )
            response = connection.getresponse()
            result = json.loads(response.read())
            connection.close()
            return response.status, result

        status1, result1 = post()
        status2, result2 = post()
        assert status1 == 200 and result1["status"] == "PASS"
        assert status2 == 200 and result2 == result1
        assert len(dispatched) == 1
        assert dispatched[0][0] == "run_pytest"
        assert dispatched[0][1] == {"paths": ["tests/contract"]}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)



def test_completed_replay_survives_ingress_restart(tmp_path):
    credential = "w14-service-credential-" + "x" * 32
    workspace = tmp_path / "workspace"
    (workspace / "tests" / "contract").mkdir(parents=True)
    ledger_path = str(tmp_path / "persistent" / "w10-ledger.sqlite3")
    first = W10ProtectedIngress(
        credential=credential,
        registry={"w70.contract-tests.v1": {
            "operation": "run_pytest", "arguments": {"paths": ["tests/contract"]},
        }},
        verifier=FakeVerifier(workspace),
        ledger=DurableW10ExecutionLedger(ledger_path),
    )
    body = _body()
    state, _, prepared = first.prepare(body, credential)
    assert state == "NEW"
    result = {"status": "PASS", "execution_id": "exec-1", "claim_ref": "CLAIM-1",
              "stdout_ref": "stdout:1", "stderr_ref": "stderr:1", "evidence_ref": "evidence:1"}
    first.finish(prepared, result)

    expired_verifier = FakeVerifier(workspace)
    expired_verifier.fail = True
    restarted = W10ProtectedIngress(
        credential=credential,
        registry={"w70.contract-tests.v1": {
            "operation": "run_pytest", "arguments": {"paths": ["tests/contract"]},
        }},
        verifier=expired_verifier,
        ledger=DurableW10ExecutionLedger(ledger_path),
    )
    replay_state, cached, replay_prepared = restarted.prepare(body, credential)
    assert replay_state == "COMPLETED"
    assert cached == result
    assert replay_prepared is None
    assert expired_verifier.calls == 0



def test_w10_source_digest_uses_canonical_manifest_bytes(tmp_path):
    import hashlib
    from protected_ingress import workspace_source_sha256
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    content = b"value = 42\n"
    (workspace / "source.py").write_bytes(content)
    expected = hashlib.sha256(
        b"source.py" + b"\0" + str(len(content)).encode("ascii")
        + b"\0" + content + b"\0"
    ).hexdigest()
    assert workspace_source_sha256(workspace) == expected



def test_same_execution_id_with_different_operation_is_conflict(tmp_path):
    credential = "w14-service-credential-" + "x" * 32
    workspace = tmp_path / "workspace"
    (workspace / "tests" / "contract").mkdir(parents=True)
    (workspace / "tests" / "other").mkdir(parents=True)
    ingress = W10ProtectedIngress(
        credential=credential,
        registry={
            "w70.contract-tests.v1": {"operation": "run_pytest", "arguments": {"paths": ["tests/contract"]}},
            "w70.other-operation.v1": {"operation": "run_pytest", "arguments": {"paths": ["tests/other"]}},
        },
        verifier=FakeVerifier(workspace),
        ledger=DurableW10ExecutionLedger(str(tmp_path / "w10-ledger.sqlite3")),
    )
    ingress.prepare(_body(), credential)
    replay = _body()
    replay["operation"] = "w70.other-operation.v1"
    state, cached, prepared = ingress.prepare(replay, credential)
    assert state == "CONFLICT"
    assert cached is None
    assert prepared is None


def test_registry_cwd_cannot_escape_core_execution_workspace(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    verifier = FakeVerifier(workspace)
    credential = "w14-service-credential-" + "x" * 32
    ingress = W10ProtectedIngress(
        credential=credential,
        registry={"w70.contract-tests.v1": {
            "operation": "run_pytest",
            "arguments": {"paths": ["."], "cwd": str(outside)},
        }},
        verifier=verifier,
        ledger=DurableW10ExecutionLedger(str(tmp_path / "ledger.sqlite3")),
    )
    with pytest.raises(ProtectedIngressError, match="w10_operation_cwd_outside_core_workspace"):
        ingress.prepare(_body(), credential)
    assert verifier.calls == 1


def test_registry_pytest_path_cannot_escape_selected_workspace_cwd(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / "outside.py"
    outside.write_text("def test_escape():\n    assert True\n", encoding="utf-8")
    verifier = FakeVerifier(workspace)
    credential = "w14-service-credential-" + "x" * 32
    ingress = W10ProtectedIngress(
        credential=credential,
        registry={"w70.contract-tests.v1": {
            "operation": "run_pytest",
            "arguments": {"paths": [str(outside)], "cwd": str(workspace)},
        }},
        verifier=verifier,
        ledger=DurableW10ExecutionLedger(str(tmp_path / "ledger.sqlite3")),
    )
    with pytest.raises(ProtectedIngressError, match="w10_operation_path_outside_core_workspace"):
        ingress.prepare(_body(), credential)
    assert verifier.calls == 1


def test_registry_relative_paths_are_bound_to_core_workspace(tmp_path):
    workspace = tmp_path / "workspace"
    tests_dir = workspace / "tests"
    tests_dir.mkdir(parents=True)
    test_file = tests_dir / "test_ok.py"
    test_file.write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    verifier = FakeVerifier(workspace)
    credential = "w14-service-credential-" + "x" * 32
    ingress = W10ProtectedIngress(
        credential=credential,
        registry={"w70.contract-tests.v1": {
            "operation": "run_pytest",
            "arguments": {"paths": ["tests/test_ok.py"]},
        }},
        verifier=verifier,
        ledger=DurableW10ExecutionLedger(str(tmp_path / "ledger.sqlite3")),
    )
    state, _, prepared = ingress.prepare(_body(), credential)
    assert state == "NEW"
    assert prepared["arguments"] == {
        "cwd": str(workspace.resolve()),
        "paths": [str(test_file.resolve())],
    }

