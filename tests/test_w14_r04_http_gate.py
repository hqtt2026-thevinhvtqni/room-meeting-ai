from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from execution_host import server as server_module
from execution_host.source_digest import workspace_source_sha256


class _LedgerMustNotBeClaimed:
    def __init__(self):
        self.claim_calls = 0

    def claim(self, **_kwargs):
        self.claim_calls += 1
        raise AssertionError("dispatch ledger must not be claimed before R-04 lease")


class _HostMustNotExecute:
    provider_type = "TEST_ONLY"

    def __init__(self):
        self.execute_calls = 0

    def identity(self):
        return {"runtime_instance_id": "r04-http-gate-test"}

    def execute_work(self, *_args, **_kwargs):
        self.execute_calls += 1
        raise AssertionError("worker must not start before R-04 lease")


def test_http_handler_returns_503_before_ledger_claim_or_worker_dispatch(
    tmp_path, monkeypatch
):
    workspace = tmp_path / "workspace"
    evidence = tmp_path / "evidence"
    workspace.mkdir()
    evidence.mkdir()
    (workspace / "test_contract.py").write_text(
        "def test_contract():\n    assert True\n", encoding="utf-8"
    )
    source_sha256 = workspace_source_sha256(workspace)

    grant = {
        "work_id": "W70",
        "work_name": "Work 70",
        "workspace_root": str(tmp_path),
        "execution_workspace": str(workspace),
        "evidence_root": str(evidence),
        "grant_id": "grant-r04-http-test",
        "policy_revision": "policy-r04-test",
        "source_sha256": source_sha256,
        "purpose": "room_hop_execute",
        "max_timeout_seconds": 30,
    }
    monkeypatch.setattr(
        server_module,
        "verify_core_grant",
        lambda *_args, **_kwargs: grant,
    )
    monkeypatch.setenv("ROOM_HOP_W14_TOKEN", "test-w14-token")

    ledger = _LedgerMustNotBeClaimed()
    host = _HostMustNotExecute()
    monkeypatch.setattr(server_module.Handler, "ledger", ledger)
    monkeypatch.setattr(server_module.Handler, "host", host)

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server_module.Handler)
    expected_host = f"127.0.0.1:{httpd.server_port}"
    monkeypatch.setattr(server_module.Handler, "expected_host", expected_host)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        body = {
            "work_id": "W70",
            "grant_id": "grant-r04-http-test",
            "grant_token": "test-grant-token",
            "execution_id": "execution-r04-http-test",
            "execution_request": {"timeout_seconds": 10},
        }
        request = Request(
            f"http://127.0.0.1:{httpd.server_port}/execute",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Host": expected_host,
                "Authorization": "Bearer test-w14-token",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=5) as response:
                status = response.status
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            status = exc.code
            payload = json.loads(exc.read().decode("utf-8"))

        assert status == 503
        assert payload == {
            "status": "BLOCKED",
            "reason": "immutable_workspace_lease_not_integrated",
        }
        assert ledger.claim_calls == 0
        assert host.execute_calls == 0
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)
