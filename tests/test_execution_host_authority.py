from __future__ import annotations

from pathlib import Path

from core.execution_source_digest import workspace_source_sha256
from execution_host.authority import AuthorityError, ClaimCoordinator, canonical_sha256


class FakeCore:
    def __init__(self, grant):
        self.grant = grant
        self.claimed = False
        self.completed = None
        self.claim_calls = 0
        self.complete_calls = 0
        self.fail_complete_response = False
        self.fail_claim_response = False

    def validate(self, work_id, grant_id, token):
        assert work_id == self.grant["work_id"]
        assert grant_id == self.grant["grant_id"]
        assert token == "grant-secret"
        return dict(self.grant)

    def claim(self, work_id, grant_id, token, body):
        self.claim_calls += 1
        if self.claimed:
            return {"decision": "ALREADY_CLAIMED", "claim_ref": "CLAIM-1", "state": "DISPATCH_COMMITTED"}
        self.claimed = True
        self.claim_body = body
        if self.fail_claim_response:
            raise AuthorityError("core_unreachable:TimeoutError")
        return {"decision": "CLAIMED_NEW", "claim_ref": "CLAIM-1", "state": "DISPATCH_COMMITTED"}

    def get_claim(self, work_id, grant_id, execution_id, token):
        if self.completed:
            return dict(self.completed)
        return {"state": "DISPATCH_COMMITTED", "claim_ref": "CLAIM-1"}

    def complete(self, work_id, grant_id, execution_id, token, body):
        self.complete_calls += 1
        self.complete_body = body
        if self.fail_complete_response:
            raise AuthorityError("core_unreachable:TimeoutError")
        self.completed = {"state": "COMPLETED", "claim_ref": body["claim_ref"],
                          "exit_status": body["exit_status"]}
        return dict(self.completed)


def _setup(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    grant = {
        "grant_id": "GRANT-1", "work_id": "W70", "work_name": "Work 70",
        "purpose": "room_hop_execute", "operation": "w70.test.v1",
        "status": "active", "execution_workspace": str(workspace),
        "workspace_root": str(tmp_path), "evidence_root": str(tmp_path / "evidence"),
        "source_sha256": workspace_source_sha256(workspace),
        "policy_revision": "a" * 64, "expires_at": "2099-01-01T00:00:00+00:00",
        "max_timeout_seconds": 30,
    }
    core = FakeCore(grant)
    calls = []
    def execute(bound_grant, command, timeout, execution_id, claim_ref, nonce, request_sha256):
        calls.append((bound_grant["work_id"], command, timeout, execution_id, claim_ref, nonce, request_sha256))
        return {"status": "PASS", "stdout_ref": "stdout:1", "stderr_ref": "stderr:1",
                "evidence_ref": "evidence:1"}
    coordinator = ClaimCoordinator(core, {"w70.test.v1": ("pytest", "-q")}, execute)
    request = {"work_id": "W70", "grant_id": "GRANT-1", "grant_token": "grant-secret",
               "execution_id": "exec-1", "nonce": "n" * 32, "operation": "w70.test.v1", "params": {}}
    return core, calls, coordinator, request


def test_claim_then_execute_then_complete(tmp_path):
    core, calls, coordinator, request = _setup(tmp_path)
    result = coordinator.run(request)
    assert result["status"] == "PASS"
    assert result["claim_ref"] == "CLAIM-1"
    assert len(calls) == 1
    assert core.claim_calls == 1
    assert core.complete_calls == 1
    assert core.complete_body["result_sha256"] == canonical_sha256({
        "schema_version": 1, "work_id": "W70", "grant_id": "GRANT-1",
        "execution_id": "exec-1", "claim_ref": "CLAIM-1",
        "request_sha256": core.claim_body["request_sha256"],
        "source_sha256": core.grant["source_sha256"], "policy_revision": "a" * 64,
        "exit_status": "PASS", "output_refs": ["stdout:1", "stderr:1"],
        "evidence_refs": ["evidence:1"], "handoff_ids": [],
    })


def test_existing_claim_is_reconciled_without_redispatch(tmp_path):
    core, calls, coordinator, request = _setup(tmp_path)
    coordinator.run(request)
    result = coordinator.run(request)
    assert result["status"] == "PASS"
    assert result["reconciled"] is True
    assert len(calls) == 1


def test_uncertain_complete_is_in_doubt_and_never_redispatched(tmp_path):
    core, calls, coordinator, request = _setup(tmp_path)
    core.fail_complete_response = True
    result = coordinator.run(request)
    assert result["status"] == "IN_DOUBT"
    assert result["redispatched"] is False
    assert len(calls) == 1


def test_source_digest_mismatch_blocks_before_claim(tmp_path):
    core, calls, coordinator, request = _setup(tmp_path)
    core.grant["source_sha256"] = "b" * 64
    try:
        coordinator.run(request)
    except AuthorityError as exc:
        assert "source_digest_mismatch" in str(exc)
    else:
        raise AssertionError("source digest mismatch was not rejected")
    assert core.claim_calls == 0
    assert calls == []


def test_nonempty_operation_params_fail_closed(tmp_path):
    core, calls, coordinator, request = _setup(tmp_path)
    request["params"] = {"shell": "arbitrary"}
    try:
        coordinator.run(request)
    except AuthorityError as exc:
        assert str(exc) == "execution_operation_params_not_allowed"
    else:
        raise AssertionError("nonempty params were not rejected")
    assert core.claim_calls == 0
    assert calls == []


def test_uncertain_claim_commit_is_read_and_never_dispatched(tmp_path):
    core, calls, coordinator, request = _setup(tmp_path)
    core.fail_claim_response = True
    result = coordinator.run(request)
    assert result["status"] == "IN_DOUBT"
    assert result["redispatched"] is False
    assert calls == []
    assert core.claim_calls == 1


def test_operation_registry_is_pytest_only():
    from execution_host.server import _operation_registry
    registry = _operation_registry(
        '{"safe":["python","-m","pytest","-q"],'
        '"shell":["bash","-c","id"],'
        '"node":["node","-e","process.exit(0)"]}'
    )
    assert registry == {"safe": ("python", "-m", "pytest", "-q")}


def test_core_authority_remote_http_is_rejected():
    from execution_host.authority import CoreAuthorityClient
    try:
        CoreAuthorityClient("http://core.example.test")
    except ValueError as exc:
        assert str(exc) == "remote_core_authority_requires_https"
    else:
        raise AssertionError("remote HTTP authority endpoint was accepted")


def test_bridge_requires_stable_identity_and_rejects_caller_command():
    from execution_host.wee_bridge import ExecutionHostBridge
    bridge = ExecutionHostBridge(
        transport=lambda url, body, timeout: (200, b'{"status":"PASS"}')
    )
    grant = {"work_id": "W70", "grant_id": "GRANT-1", "grant_token": "secret"}
    missing_id = bridge.invoke(grant, {"operation": "w70.test.v1"})
    assert missing_id.status == "BLOCKED"
    assert missing_id.blocker == "invalid_execution_identity"
    caller_command = bridge.invoke(
        grant,
        {"operation": "w70.test.v1", "execution_id": "exec-1",
         "nonce": "n" * 32, "command": ["bash", "-c", "id"]},
    )
    assert caller_command.status == "BLOCKED"
    assert caller_command.blocker == "caller_command_or_params_not_allowed"



def test_w14_weebridge_w14_http_core_claim_complete_end_to_end(tmp_path):
    import hashlib
    import threading
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from http.server import ThreadingHTTPServer
    from core.execution_authority import ExecutionAuthority
    from core.execution_source_digest import workspace_source_sha256
    from room_hop_mcp.adapter.execution_authority_http import mount_execution_authority_routes
    from execution_host.authority import CoreAuthorityClient, ClaimCoordinator
    from execution_host.host import ExecutionHost
    from execution_host.models import WorkContext, ExecutionRequest
    from execution_host.server import Handler
    from execution_host.wee_bridge import ExecutionHostBridge

    root = tmp_path / "W70"
    workspace = root / "workspace"
    evidence = root / "evidence"
    workspace.mkdir(parents=True)
    evidence.mkdir()
    (workspace / "test_w70_smoke.py").write_text(
        "def test_w70_smoke():\n    assert 40 + 2 == 42\n", encoding="utf-8"
    )
    credential = "w14-test-service-credential-long-random-123"
    authority = ExecutionAuthority(
        identity_credential_sha256={"w14-test": hashlib.sha256(credential.encode()).hexdigest()},
        work_policies={
            "W70": {
                "work_name": "Work 70",
                "allowed_identities": ["w14-test"],
                "workspace_root": str(root),
                "execution_workspace": str(workspace),
                "evidence_root": str(evidence),
                "source_sha256": workspace_source_sha256(workspace),
                "allowed_purposes": ["room_hop_execute"],
                "allowed_operations": ["w70.contract-tests.v1"],
            }
        },
        store_path=tmp_path / "core-authority.sqlite3",
    )
    core_app = FastAPI()
    mount_execution_authority_routes(core_app, authority)
    core_http = TestClient(core_app)

    def core_transport(method, url, headers, body, timeout):
        response = core_http.request(
            method, url.removeprefix("http://localhost"), headers=headers, json=body
        )
        if response.status_code >= 400:
            raise AuthorityError(f"core_http_{response.status_code}:{response.text}")
        return response.json()

    core = CoreAuthorityClient("http://localhost", transport=core_transport)
    issued = core_http.post(
        "/works/W70/execution-grants",
        headers={"X-ROOM-HOP-SERVICE-CREDENTIAL": credential},
        json={"purpose": "room_hop_execute", "operation": "w70.contract-tests.v1",
              "max_timeout_seconds": 30},
    )
    assert issued.status_code == 200
    grant = issued.json()

    execution_host = ExecutionHost()
    dispatches = []

    def execute(bound_grant, command, timeout, execution_id, claim_ref, nonce, request_sha256):
        dispatches.append(execution_id)
        context = WorkContext(
            work_id=bound_grant["work_id"],
            work_name=bound_grant["work_name"],
            workspace_root=bound_grant["workspace_root"],
            execution_workspace=bound_grant["execution_workspace"],
            evidence_root=bound_grant["evidence_root"],
            authorized=True,
            execution_id=execution_id,
        )
        request = ExecutionRequest(command=command, timeout_seconds=timeout)
        return execution_host.execute_work(context, request).as_dict()

    coordinator = ClaimCoordinator(
        core, {"w70.contract-tests.v1": ("python", "-m", "pytest", "-q", "test_w70_smoke.py")},
        execute,
    )
    Handler.host = execution_host
    Handler.coordinator = coordinator
    w14_http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=w14_http.serve_forever, daemon=True)
    thread.start()
    try:
        bridge = ExecutionHostBridge(
            endpoint=f"http://127.0.0.1:{w14_http.server_port}", timeout=30
        )
        envelope = {
            "operation": "w70.contract-tests.v1",
            "execution_id": "w70-e2e-1",
            "nonce": "z" * 40,
        }
        first = bridge.invoke(grant, envelope)
        assert first.status == "PASS", first.as_dict()
        assert dispatches == ["w70-e2e-1"]

        second = bridge.invoke(grant, envelope)
        assert second.status == "PASS", second.as_dict()
        assert dispatches == ["w70-e2e-1"]

        claim = core_http.get(
            f"/works/W70/execution-grants/{grant['grant_id']}/claims/w70-e2e-1",
            headers={"Authorization": "Bearer " + grant["grant_token"]},
        )
        assert claim.status_code == 200
        assert claim.json()["state"] == "COMPLETED"
        assert claim.json()["exit_status"] == "PASS"
    finally:
        w14_http.shutdown()
        w14_http.server_close()
        thread.join(timeout=5)
        Handler.host = None
        Handler.coordinator = None



def test_w10_provider_sends_only_claim_bound_envelope():
    import json
    from execution_host.w10_provider import W10ProviderClient

    seen = {}
    def transport(url, raw, credential, timeout):
        seen.update(url=url, body=json.loads(raw), credential=credential, timeout=timeout)
        return 200, json.dumps({
            "status": "PASS", "execution_id": "exec-1",
            "stdout_ref": "w10:stdout", "stderr_ref": "w10:stderr",
            "evidence_ref": "w10:evidence",
        }).encode()

    client = W10ProviderClient(
        "http://127.0.0.1:8787", "c" * 40, timeout=30, transport=transport
    )
    grant = {
        "work_id": "W70", "grant_id": "GRANT-1", "grant_token": "secret-token",
        "operation": "w70.test.v1", "source_sha256": "a" * 64,
        "policy_revision": "b" * 64, "max_timeout_seconds": 20,
    }
    result = client.execute(grant, "exec-1", "n" * 32, "CLAIM-1", "c" * 64, 60)
    assert result["status"] == "PASS"
    assert seen["url"] == "http://127.0.0.1:8787/room-hop/execute"
    assert seen["credential"] == "c" * 40
    assert seen["body"]["claim_ref"] == "CLAIM-1"
    assert seen["body"]["nonce"] == "n" * 32
    assert seen["body"]["request_sha256"] == "c" * 64
    assert "command" not in seen["body"]
    assert seen["body"]["timeout_seconds"] == 20


def test_w10_provider_rejects_remote_http_and_invalid_response_identity():
    from execution_host.w10_provider import W10ProviderClient, W10ProviderError
    try:
        W10ProviderClient("http://w10.internal", "c" * 40)
    except ValueError as exc:
        assert str(exc) == "remote_w10_provider_requires_https"
    else:
        raise AssertionError("remote HTTP W10 provider was accepted")

    client = W10ProviderClient(
        "http://127.0.0.1:8787", "c" * 40,
        transport=lambda *args: (200, b'{"status":"PASS","execution_id":"other"}'),
    )
    try:
        client.execute({
            "work_id": "W70", "grant_id": "G", "grant_token": "T",
            "operation": "op", "source_sha256": "a" * 64,
            "policy_revision": "b" * 64, "max_timeout_seconds": 10,
        }, "exec-1", "n" * 32, "C", "c" * 64, 10)
    except W10ProviderError as exc:
        assert str(exc) == "w10_provider_execution_id_mismatch"
    else:
        raise AssertionError("mismatched W10 execution identity was accepted")



def test_w10_in_doubt_is_not_completed_as_blocked_or_retried(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    grant = {
        "grant_id": "GRANT-1", "work_id": "W70", "work_name": "Work 70",
        "purpose": "room_hop_execute", "operation": "w70.test.v1",
        "status": "active", "execution_workspace": str(workspace),
        "workspace_root": str(tmp_path), "evidence_root": str(tmp_path / "evidence"),
        "source_sha256": workspace_source_sha256(workspace),
        "policy_revision": "a" * 64, "expires_at": "2099-01-01T00:00:00+00:00",
        "max_timeout_seconds": 30,
    }
    core = FakeCore(grant)
    calls = []
    def execute(bound_grant, command, timeout, execution_id, claim_ref, nonce, request_sha256):
        calls.append(execution_id)
        return {"status": "IN_DOUBT", "execution_id": execution_id,
                "claim_ref": claim_ref, "redispatched": False}
    coordinator = ClaimCoordinator(core, {"w70.test.v1": ("pytest", "-q")}, execute)
    request = {"work_id": "W70", "grant_id": "GRANT-1", "grant_token": "grant-secret",
               "execution_id": "exec-uncertain", "nonce": "n" * 32,
               "operation": "w70.test.v1", "params": {}}
    result = coordinator.run(request)
    assert result["status"] == "IN_DOUBT"
    assert result["redispatched"] is False
    assert calls == ["exec-uncertain"]
    assert core.complete_calls == 0


def test_w10_provider_http_rejects_redirect_without_following(monkeypatch):
    import urllib.error
    import urllib.request
    from execution_host.w10_provider import W10ProviderClient

    seen = {"opened": 0, "redirect_handler": False}

    class FakeOpener:
        def open(self, request, timeout):
            seen["opened"] += 1
            raise urllib.error.HTTPError(
                request.full_url, 302, "Found",
                {"Location": "https://attacker.example/collect"}, None
            )

    original = urllib.request.build_opener
    def build_opener(*handlers):
        from execution_host.w10_provider import _NoRedirectHandler
        seen["redirect_handler"] = any(isinstance(h, _NoRedirectHandler) for h in handlers)
        return FakeOpener()

    monkeypatch.setattr(urllib.request, "build_opener", build_opener)
    code, payload = W10ProviderClient._http(
        "https://w10.example/room-hop/execute", b"{}", "s" * 40, 5
    )
    assert code == 302
    assert seen == {"opened": 1, "redirect_handler": True}


def test_w10_provider_http_rejects_oversized_success_response(monkeypatch):
    from execution_host.w10_provider import W10ProviderClient, W10ProviderError
    import urllib.request

    class FakeResponse:
        status = 200
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def geturl(self): return "https://w10.example/room-hop/execute"
        def read(self, size): return b"x" * size

    class FakeOpener:
        def open(self, request, timeout): return FakeResponse()

    monkeypatch.setattr(urllib.request, "build_opener", lambda *handlers: FakeOpener())
    try:
        W10ProviderClient._http(
            "https://w10.example/room-hop/execute", b"{}", "s" * 40, 5
        )
    except W10ProviderError as exc:
        assert str(exc) == "w10_provider_response_too_large"
    else:
        raise AssertionError("oversized provider response was accepted")


def test_w10_provider_rejects_url_userinfo_query_and_fragment():
    from execution_host.w10_provider import W10ProviderClient
    for endpoint in (
        "https://user:pass@w10.example",
        "https://w10.example?redirect=https://attacker.example",
        "https://w10.example#fragment",
    ):
        try:
            W10ProviderClient(endpoint, "s" * 40)
        except ValueError as exc:
            assert str(exc) == "w10_provider_url_not_configured"
        else:
            raise AssertionError("unsafe provider URL was accepted: " + endpoint)


def test_w10_provider_http_rejects_oversized_error_response(monkeypatch):
    import urllib.error
    import urllib.request
    from execution_host.w10_provider import W10ProviderClient, W10ProviderError

    class FakeOpener:
        def open(self, request, timeout):
            raise urllib.error.HTTPError(
                request.full_url, 503, "Unavailable", {}, None
            )

    error = urllib.error.HTTPError(
        "https://w10.example/room-hop/execute", 503, "Unavailable", {}, None
    )
    error.read = lambda size: b"x" * size
    opener = FakeOpener()
    opener.open = lambda request, timeout: (_ for _ in ()).throw(error)
    monkeypatch.setattr(urllib.request, "build_opener", lambda *handlers: opener)
    try:
        W10ProviderClient._http(
            "https://w10.example/room-hop/execute", b"{}", "s" * 40, 5
        )
    except W10ProviderError as exc:
        assert str(exc) == "w10_provider_error_response_too_large"
    else:
        raise AssertionError("oversized provider error response was accepted")

