import ast
import http.client
import json
import threading
from http.server import ThreadingHTTPServer

from execution_host.dispatch_ledger import DurableDispatchLedger
from execution_host.source_digest import workspace_source_sha256
from execution_host.core_grant import claim_request_fingerprint
from execution_host import server as server_module
from execution_host import host as host_module


class FakeResult:
    def __init__(self, execution_id, work_id):
        self.execution_id = execution_id
        self.work_id = work_id

    def as_dict(self):
        return {
            "execution_id": self.execution_id,
            "work_id": self.work_id,
            "status": "PASS",
            "exit_code": 0,
            "evidence_ref": "evidence/result.json",
            "cleanup": {"process_reaped": True},
        }


class FakeHost:
    provider_type = "TEST"

    def __init__(self):
        self.calls = 0

    def identity(self):
        return {"runtime_instance_id": "test"}

    def execute_work(self, ctx, req):
        self.calls += 1
        return FakeResult(ctx.execution_id, ctx.work_id)


def start_server(monkeypatch, tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "main.py").write_text("print('ok')\n", encoding="utf-8")
    digest = workspace_source_sha256(workspace)
    grant = {
        "work_id": "W70",
        "work_name": "W70",
        "workspace_root": str(tmp_path),
        "execution_workspace": str(workspace),
        "evidence_root": str(tmp_path / "evidence"),
        "grant_id": "GRANT-" + "a" * 32,
        "policy_revision": "b" * 64,
        "source_sha256": digest,
        "purpose": "room_hop_execute",
        "operation": "browser.observe.blank.v1",
        "allowed_operations": ["browser.observe.blank.v1"],
        "expires_at": "2026-12-09T12:00:00+00:00",
        "max_timeout_seconds": 60,
    }
    monkeypatch.setattr(server_module, "verify_core_grant", lambda *args: grant)
    monkeypatch.setenv("ROOM_HOP_W14_TOKEN", "w14-service-token")
    host = FakeHost()
    monkeypatch.setattr(server_module.Handler, "host", host)
    monkeypatch.setattr(server_module.Handler, "ledger", DurableDispatchLedger(tmp_path / "ledger.sqlite3"))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server_module.Handler)
    host_header = f"127.0.0.1:{httpd.server_port}"
    monkeypatch.setattr(server_module.Handler, "expected_host", host_header)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, thread, host, host_header, grant


def post(host_header, body):
    connection = http.client.HTTPConnection(*host_header.split(":"))
    encoded = json.dumps(body).encode("utf-8")
    connection.request(
        "POST",
        "/execute",
        body=encoded,
        headers={
            "Host": host_header,
            "Content-Type": "application/json",
            "Authorization": "Bearer w14-service-token",
        },
    )
    response = connection.getresponse()
    result = response.status, json.loads(response.read().decode("utf-8"))
    connection.close()
    return result


def request_body(grant, execution_id="stable-exec-1", *, params=None, nonce="n" * 43):
    operation = "browser.observe.blank.v1"
    fingerprint = claim_request_fingerprint(
        work_id=grant["work_id"], grant_id=grant["grant_id"],
        operation=operation, execution_id=execution_id, nonce=nonce,
        expires_at=grant["expires_at"], source_sha256=grant["source_sha256"],
        policy_revision=grant["policy_revision"],
    )
    return {
        "work_id": grant["work_id"],
        "grant_id": grant["grant_id"],
        "grant_token": "opaque-core-grant-token-long-enough",
        "execution_id": execution_id,
        "operation": operation,
        "params": {} if params is None else params,
        "timeout_seconds": 30,
        "nonce": nonce,
        "request_sha256": fingerprint,
    }


class ClaimSpy:
    def __init__(self):
        self.claim_calls = 0
        self.complete_calls = 0
        self.unknown_calls = 0

    def claim(self, **kwargs):
        self.claim_calls += 1
        raise AssertionError("ledger claim must not run before the R-04 gate")

    def complete(self, **kwargs):
        self.complete_calls += 1

    def mark_unknown(self, **kwargs):
        self.unknown_calls += 1


def test_http_execute_blocks_before_ledger_or_process_when_lease_unavailable(monkeypatch, tmp_path):
    httpd, thread, host, host_header, grant = start_server(monkeypatch, tmp_path)
    ledger = ClaimSpy()
    process_launches = []

    def deny_process_start(*args, **kwargs):
        process_launches.append((args, kwargs))
        raise AssertionError("no process may launch before an immutable lease")

    monkeypatch.setattr(server_module.Handler, "ledger", ledger)
    monkeypatch.setattr(host_module.subprocess, "Popen", deny_process_start)
    try:
        status, payload = post(host_header, request_body(grant))
        assert status == 503
        assert payload == {
            "status": "BLOCKED",
            "reason": "immutable_workspace_lease_not_integrated",
        }
        assert ledger.claim_calls == 0
        assert ledger.complete_calls == 0
        assert ledger.unknown_calls == 0
        assert host.calls == 0
        assert process_launches == []
        assert payload.get("status") not in {"PASS", "COMPLETED"}
    finally:
        httpd.shutdown()
        thread.join(timeout=2)
        httpd.server_close()


def test_http_server_wires_verified_lease_to_core_claim_and_w10_pipe_dispatch(monkeypatch, tmp_path):
    from execution_host.workspace_lease import SealedWorkspace

    httpd, thread, host, host_header, grant = start_server(monkeypatch, tmp_path)
    lease_id = "LEASE-" + "e" * 16
    sealed = SealedWorkspace(
        snapshot_root=tmp_path / "sealed-snapshot",
        output_root=tmp_path / "sealed-output",
        source_sha256=grant["source_sha256"],
        lease_id=lease_id,
        enforcement_profile="WINDOWS_RESTRICTED_IMMUTABLE_V1",
        attestation_id="attest-1",
        lease_attestation={"lease_id": lease_id, "signature": "a" * 64},
    )

    class FakeLeaseProvider:
        def __init__(self):
            self.released = []

        def acquire(self, **kwargs):
            assert kwargs["expected_sha256"] == grant["source_sha256"]
            assert kwargs["execution_id"] == "stable-exec-1"
            return sealed

        def release(self, lease_id_value):
            self.released.append(lease_id_value)

    provider = FakeLeaseProvider()
    calls = []

    def dispatch(**kwargs):
        calls.append(kwargs)
        kwargs["release_lease"](lease_id)
        return {
            "status": "COMPLETED",
            "receipt": {"execution_id": "stable-exec-1", "state": "COMPLETED"},
        }

    monkeypatch.setattr(server_module.Handler, "lease_provider", provider)
    monkeypatch.setattr(server_module.Handler, "pipe_client_factory", lambda: object())
    monkeypatch.setattr(server_module, "dispatch_to_w10", dispatch)
    try:
        status, payload = post(host_header, request_body(grant))
        assert status == 200, payload
        assert payload["status"] == "COMPLETED"
        assert len(calls) == 1
        assert calls[0]["lease_attestation"] == sealed.lease_attestation
        assert provider.released == [lease_id]
        assert host.calls == 0
    finally:
        httpd.shutdown()
        thread.join(timeout=2)
        httpd.server_close()


def test_execute_replay_does_not_bypass_missing_lease_gate(monkeypatch, tmp_path):
    httpd, thread, host, host_header, grant = start_server(monkeypatch, tmp_path)
    try:
        first_status, first = post(host_header, request_body(grant))
        second_status, second = post(host_header, request_body(grant))
        expected = {
            "status": "BLOCKED",
            "reason": "immutable_workspace_lease_not_integrated",
        }
        assert first_status == second_status == 503
        assert first == second == expected
        assert host.calls == 0
    finally:
        httpd.shutdown()
        thread.join(timeout=2)
        httpd.server_close()


def test_execute_changed_payload_does_not_bypass_missing_lease_gate(monkeypatch, tmp_path):
    httpd, thread, host, host_header, grant = start_server(monkeypatch, tmp_path)
    try:
        first_status, first = post(host_header, request_body(grant))
        changed_status, changed = post(
            host_header,
            request_body(grant, nonce="m" * 43),
        )
        expected = {
            "status": "BLOCKED",
            "reason": "immutable_workspace_lease_not_integrated",
        }
        assert first_status == changed_status == 503
        assert first == changed == expected
        assert host.calls == 0
    finally:
        httpd.shutdown()
        thread.join(timeout=2)
        httpd.server_close()


def test_execute_source_digest_mismatch_blocks_before_ledger_claim(monkeypatch, tmp_path):
    httpd, thread, host, host_header, grant = start_server(monkeypatch, tmp_path)
    try:
        grant["source_sha256"] = "f" * 64
        status, payload = post(host_header, request_body(grant))
        assert status == 403
        assert payload["reason"] == "execution_source_digest_mismatch"
        assert host.calls == 0
    finally:
        httpd.shutdown()
        thread.join(timeout=2)
        httpd.server_close()


def test_w14_integrated_http_server_has_no_local_executor_path():
    import inspect

    tree = ast.parse(inspect.getsource(server_module))
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    attributes = {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    assert "ExecutionHost" not in names
    assert "ExecutionRequest" not in names
    assert "subprocess" not in names
    assert "execute_work" not in attributes
    assert "Popen" not in attributes


def test_unknown_operation_is_rejected_before_workspace_lease_or_dispatch(monkeypatch, tmp_path):
    httpd, thread, host, host_header, grant = start_server(monkeypatch, tmp_path)
    try:
        body = request_body(grant)
        body["operation"] = "browser.navigate.arbitrary.v1"
        status, payload = post(host_header, body)
        assert status == 403
        assert payload["reason"] == "execution_operation_not_allowed"
        assert host.calls == 0
    finally:
        httpd.shutdown()
        thread.join(timeout=2)
        httpd.server_close()


def test_execute_requires_stable_execution_id(monkeypatch, tmp_path):
    httpd, thread, host, host_header, grant = start_server(monkeypatch, tmp_path)
    try:
        body = request_body(grant)
        body.pop("execution_id")
        status, payload = post(host_header, body)
        assert status == 400
        assert payload["reason"] == "execution_request_schema_invalid"
        assert host.calls == 0
    finally:
        httpd.shutdown()
        thread.join(timeout=2)
        httpd.server_close()
