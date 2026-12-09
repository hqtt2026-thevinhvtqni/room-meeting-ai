from __future__ import annotations

import hashlib
import json
import socket
import sys
import threading
import time
import traceback
import types
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import uvicorn

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
W10_CODE = REPO_ROOT / "10" / "COMPUTER-AGENT" / "04_CODE"
W14_ROOT = next(
    (parent / "w14-source" for parent in (Path.cwd(), *Path.cwd().parents)
     if (parent / "w14-source" / "core" / "execution_authority.py").is_file()),
    REPO_ROOT / "w14-source",
)
if not (W14_ROOT / "core" / "execution_authority.py").is_file():
    raise RuntimeError(f"W14 provider checkout missing at {W14_ROOT}")
sys.path.insert(0, str(W10_CODE))
sys.path.insert(0, str(W14_ROOT))
# Some hosted Python images ship an unrelated top-level "core" module.
# Bind the package name explicitly to the checked-out W14 Core source.
core_package = types.ModuleType("core")
core_package.__path__ = [str(W14_ROOT / "core")]
sys.modules["core"] = core_package
execution_host_package = types.ModuleType("execution_host")
execution_host_package.__path__ = [str(W14_ROOT / "execution_host")]
sys.modules["execution_host"] = execution_host_package
# Pin the Core HTTP adapter package to the same W14 source snapshot too.
# The W10 test checkout may otherwise resolve an unrelated installed package.
room_hop_package = types.ModuleType("room_hop_mcp")
room_hop_package.__path__ = [str(W14_ROOT / "room_hop_mcp")]
sys.modules["room_hop_mcp"] = room_hop_package
room_hop_adapter_package = types.ModuleType("room_hop_mcp.adapter")
room_hop_adapter_package.__path__ = [str(W14_ROOT / "room_hop_mcp" / "adapter")]
sys.modules["room_hop_mcp.adapter"] = room_hop_adapter_package


def test_real_w14_provider_to_w10_protected_ingress_to_core_claim_complete(tmp_path, monkeypatch):
    import agent_api
    from protected_ingress import W10ProtectedIngress, CoreClaimVerifier
    from core.execution_authority import ExecutionAuthority
    from core.execution_source_digest import workspace_source_sha256
    from core.meeting_manager import MeetingManager
    from core.meeting_service import MeetingService
    from room_hop_mcp.adapter.http_server import create_http_app
    from execution_host.authority import ClaimCoordinator, CoreAuthorityClient
    from execution_host.host import ExecutionHost
    from execution_host.server import Handler as W14Handler
    from execution_host.wee_bridge import ExecutionHostBridge
    from execution_host.w10_provider import W10ProviderClient

    work_root = tmp_path / "W70"
    workspace = work_root / "workspace"
    evidence_root = work_root / "evidence"
    workspace.mkdir(parents=True)
    evidence_root.mkdir()
    (workspace / "test_w10_smoke.py").write_text(
        "def test_w10_smoke():\n    assert 6 * 7 == 42\n", encoding="utf-8"
    )
    source_sha = workspace_source_sha256(workspace)
    core_identity_credential = "w14-core-identity-test-credential-0123456789"
    w14_to_w10_credential = "w14-to-w10-test-service-credential-0123456789"
    assert core_identity_credential != w14_to_w10_credential

    authority = ExecutionAuthority(
        identity_credential_sha256={
            "w14-test": hashlib.sha256(core_identity_credential.encode()).hexdigest()
        },
        work_policies={
            "W70": {
                "work_name": "Work 70",
                "allowed_identities": ["w14-test"],
                "workspace_root": str(work_root),
                "execution_workspace": str(workspace),
                "evidence_root": str(evidence_root),
                "source_sha256": source_sha,
                "allowed_purposes": ["room_hop_execute"],
                "allowed_operations": ["w70.contract-tests.v1"],
            }
        },
        store_path=tmp_path / "core-authority.sqlite3",
    )
    core_app = create_http_app(
        MeetingService(MeetingManager()),
        execution_authority=authority,
    )
    core_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    core_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    core_socket.bind(("127.0.0.1", 0))
    core_socket.listen(128)
    core_port = core_socket.getsockname()[1]
    core_url = f"http://127.0.0.1:{core_port}"
    core_server = uvicorn.Server(uvicorn.Config(
        core_app, host="127.0.0.1", port=core_port,
        log_level="critical", access_log=False,
    ))
    core_thread = threading.Thread(
        target=lambda: core_server.run(sockets=[core_socket]), daemon=True
    )
    core_thread.start()
    startup_deadline = time.monotonic() + 15
    while not core_server.started and time.monotonic() < startup_deadline:
        if not core_thread.is_alive():
            raise AssertionError("Core HTTP server exited before startup")
        time.sleep(0.05)
    assert core_server.started, "Core HTTP server did not become ready"

    grant_request = urllib.request.Request(
        core_url + "/works/W70/execution-grants",
        data=json.dumps({
            "purpose": "room_hop_execute",
            "operation": "w70.contract-tests.v1",
            "max_timeout_seconds": 60,
        }).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-ROOM-HOP-SERVICE-CREDENTIAL": core_identity_credential,
        },
        method="POST",
    )
    with urllib.request.urlopen(grant_request, timeout=10) as response:
        grant = json.loads(response.read().decode("utf-8"))
    core = CoreAuthorityClient(core_url)

    monkeypatch.setenv("COMPUTER_AGENT_W14_CREDENTIAL", w14_to_w10_credential)
    monkeypatch.setenv("COMPUTER_AGENT_W14_LEDGER_PATH", str(tmp_path / "w10-ledger.sqlite3"))
    monkeypatch.setenv("COMPUTER_AGENT_HOST_ALLOWED_ROOTS", str(workspace))
    monkeypatch.setenv("COMPUTER_AGENT_ALLOW_LIMITED_PROCESS_GROUP", "1")
    monkeypatch.setenv("COMPUTER_AGENT_WORK_ROOT", str(workspace))

    ingress_errors = []
    class RecordingIngress(W10ProtectedIngress):
        def prepare(self, body, supplied_credential):
            try:
                return super().prepare(body, supplied_credential)
            except Exception as exc:
                ingress_errors.append(f"{type(exc).__name__}:{exc}")
                raise

    ingress = RecordingIngress(
        core_url=core_url,
        credential=w14_to_w10_credential,
        ledger_path=str(tmp_path / "w10-ledger.sqlite3"),
        registry={
            "w70.contract-tests.v1": {
                "operation": "run_pytest",
                "arguments": {"paths": ["test_w10_smoke.py"], "cwd": str(workspace)},
            }
        },
        verifier=CoreClaimVerifier(core_url),
    )
    monkeypatch.setattr(agent_api, "_W10_PROTECTED_INGRESS", ingress)

    real_supervisor = agent_api.ProcessSupervisor
    dispatches = []
    dispatch_results = []
    class CountingSupervisor(real_supervisor):
        def execute(self, request, timeout_seconds):
            dispatches.append(request["operation"])
            result = super().execute(request, timeout_seconds)
            dispatch_results.append(result)
            return result
    monkeypatch.setattr(agent_api, "ProcessSupervisor", CountingSupervisor)

    w10_http = ThreadingHTTPServer(("127.0.0.1", 0), agent_api.Handler)
    w10_thread = threading.Thread(target=w10_http.serve_forever, daemon=True)
    w10_thread.start()

    provider = W10ProviderClient(
        f"http://127.0.0.1:{w10_http.server_port}",
        w14_to_w10_credential,
        timeout=90,
    )

    def dispatch(bound_grant, command, timeout, execution_id, claim_ref, nonce, request_sha256):
        return provider.execute(
            bound_grant, execution_id, nonce, claim_ref, request_sha256, timeout
        )

    coordinator = ClaimCoordinator(
        core,
        {"w70.contract-tests.v1": ("python", "-m", "pytest", "-q")},
        dispatch,
    )
    coordinator_errors = []
    class RecordingCoordinator:
        def run(self, body):
            try:
                return coordinator.run(body)
            except Exception:
                coordinator_errors.append(traceback.format_exc())
                raise

    W14Handler.host = ExecutionHost()
    W14Handler.coordinator = RecordingCoordinator()
    w14_http = ThreadingHTTPServer(("127.0.0.1", 0), W14Handler)
    w14_thread = threading.Thread(target=w14_http.serve_forever, daemon=True)
    w14_thread.start()

    try:
        bridge = ExecutionHostBridge(
            endpoint=f"http://127.0.0.1:{w14_http.server_port}", timeout=90
        )
        envelope = {
            "operation": "w70.contract-tests.v1",
            "execution_id": "w70-cross-runtime-e2e-1",
            "nonce": "n" * 40,
        }
        first = bridge.invoke(grant, envelope)
        assert first.status == "PASS", json.dumps({"bridge": first.as_dict(), "ingress_errors": ingress_errors, "dispatch_results": dispatch_results, "coordinator_errors": coordinator_errors}, indent=2, default=str)
        assert dispatches == ["run_pytest"]
        assert Path(first.stdout_ref).is_file()
        assert Path(first.stderr_ref).is_file()
        assert Path(first.evidence_ref).is_file()
        # W10 process journals must not mutate the Core-bound source tree.
        assert workspace_source_sha256(workspace) == source_sha

        replay = bridge.invoke(grant, envelope)
        assert replay.status == "PASS", replay.as_dict()
        assert dispatches == ["run_pytest"]

        claim = core.get_claim(
            "W70", grant["grant_id"], "w70-cross-runtime-e2e-1",
            grant["grant_token"],
        )
        assert claim["state"] == "COMPLETED"
        assert claim["exit_status"] == "PASS"
    finally:
        w14_http.shutdown()
        w14_http.server_close()
        w14_thread.join(timeout=5)
        w10_http.shutdown()
        w10_http.server_close()
        w10_thread.join(timeout=5)
        core_server.should_exit = True
        core_thread.join(timeout=10)
        W14Handler.host = None
        W14Handler.coordinator = None
