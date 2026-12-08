import http.client
import json
import threading
from http.server import ThreadingHTTPServer

from execution_host.dispatch_ledger import DurableDispatchLedger
from execution_host.source_digest import workspace_source_sha256
from execution_host import server as server_module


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


def request_body(execution_id="stable-exec-1", command=None):
    return {
        "work_id": "W70",
        "grant_id": "GRANT-" + "a" * 32,
        "grant_token": "opaque-core-grant-token-long-enough",
        "execution_id": execution_id,
        "execution_request": {
            "command": command or ["python", "main.py"],
            "timeout_seconds": 30,
        },
    }


def test_execute_replay_returns_stored_result_without_second_host_call(monkeypatch, tmp_path):
    httpd, thread, host, host_header, _ = start_server(monkeypatch, tmp_path)
    try:
        first_status, first = post(host_header, request_body())
        second_status, second = post(host_header, request_body())
        assert first_status == 200
        assert second_status == 200
        assert second == first
        assert host.calls == 1
    finally:
        httpd.shutdown()
        thread.join(timeout=2)
        httpd.server_close()


def test_execute_duplicate_key_with_changed_payload_is_rejected(monkeypatch, tmp_path):
    httpd, thread, host, host_header, _ = start_server(monkeypatch, tmp_path)
    try:
        assert post(host_header, request_body())[0] == 200
        status, payload = post(host_header, request_body(command=["python", "other.py"]))
        assert status == 409
        assert payload["reason"] == "execution_key_conflict"
        assert host.calls == 1
    finally:
        httpd.shutdown()
        thread.join(timeout=2)
        httpd.server_close()


def test_execute_source_digest_mismatch_blocks_before_ledger_claim(monkeypatch, tmp_path):
    httpd, thread, host, host_header, grant = start_server(monkeypatch, tmp_path)
    try:
        grant["source_sha256"] = "f" * 64
        status, payload = post(host_header, request_body())
        assert status == 403
        assert payload["reason"] == "execution_source_digest_mismatch"
        assert host.calls == 0
    finally:
        httpd.shutdown()
        thread.join(timeout=2)
        httpd.server_close()


def test_execute_requires_stable_execution_id(monkeypatch, tmp_path):
    httpd, thread, host, host_header, _ = start_server(monkeypatch, tmp_path)
    try:
        body = request_body()
        body.pop("execution_id")
        status, payload = post(host_header, body)
        assert status == 400
        assert payload["reason"] == "invalid_execution_id"
        assert host.calls == 0
    finally:
        httpd.shutdown()
        thread.join(timeout=2)
        httpd.server_close()
