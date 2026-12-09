from __future__ import annotations

import hashlib
import json
import sys
import threading
import traceback
import types
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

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


def test_real_w14_provider_to_w10_protected_ingress_to_core_claim_complete(tmp_path, monkeypatch):
    import agent_api
    from protected_ingress import W10ProtectedIngress, CoreClaimVerifier
    from core.execution_authority import ExecutionAuthority
    from core.execution_source_digest import workspace_source_sha256
    from execution_host.authority import AuthorityError, ClaimCoordinator, CoreAuthorityClient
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
    core_url = "http://localhost"

    def core_transport(method, url, headers, body, timeout):
        parts = [part for part in urlparse(url).path.split("/") if part]
        token = headers.get("Authorization", "").removeprefix("Bearer ")
        grant_id = parts[3]
        if method == "GET" and parts[-1] == "validate":
            return authority.validate_grant_token(grant_id, token)
        if method == "POST" and parts[-1] == "claims":
            return authority.claim_execution(
                grant_id, grant_token=token, work_id=parts[1],
                operation=body["operation"], execution_id=body["execution_id"],
                nonce=body["nonce"], request_sha256=body["request_sha256"],
                source_sha256=body["source_sha256"],
                policy_revision=body["policy_revision"],
            )
        if method == "GET" and len(parts) >= 6 and parts[-2] == "claims":
            return authority.get_execution_claim(
                grant_id, parts[-1], grant_token=token, work_id=parts[1]
            ) or {}
        if method == "POST" and parts[-1] == "complete":
            return authority.complete_execution_claim(
                grant_id, grant_token=token, work_id=parts[1],
                execution_id=parts[-2], claim_ref=body["claim_ref"],
                request_sha256=body["request_sha256"],
                source_sha256=body["source_sha256"],
                policy_revision=body["policy_revision"],
                result_sha256=body["result_sha256"],
                exit_status=body["exit_status"], output_refs=body["output_refs"],
                evidence_refs=body["evidence_refs"], handoff_ids=body["handoff_ids"],
            )
        raise AssertionError(f"unexpected Core transport call: {method} {url}")

    core = CoreAuthorityClient(core_url, transport=core_transport)
    identity = authority.authenticate(core_identity_credential)
    grant = authority.issue_grant(
        identity, "W70", "room_hop_execute", max_timeout_seconds=60,
        operation="w70.contract-tests.v1",
    )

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

    def w10_core_transport(url, token, timeout):
        parts = [part for part in urlparse(url).path.split("/") if part]
        grant_id = parts[3]
        if parts[-1] == "validate":
            return authority.validate_grant_token(grant_id, token)
        return authority.get_execution_claim(
            grant_id, parts[-1], grant_token=token, work_id=parts[1]
        ) or {}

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
        verifier=CoreClaimVerifier(core_url, transport=w10_core_transport),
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

        claim = authority.get_execution_claim(
            grant["grant_id"], "w70-cross-runtime-e2e-1",
            grant_token=grant["grant_token"], work_id="W70",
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
        W14Handler.host = None
        W14Handler.coordinator = None
