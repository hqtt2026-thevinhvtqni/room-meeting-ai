from __future__ import annotations

import hmac
import json
import os
import re
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .identity import RuntimeIdentity
from .core_grant import (
    CoreGrantDenied, CoreGrantUnavailable, verify_core_grant,
    claim_request_fingerprint,
)
from .dispatch_ledger import DurableDispatchLedger
from .source_digest import WorkspaceDigestError, workspace_source_sha256
from .workspace_lease import (
    WorkspaceLeaseError, UnavailableWorkspaceLeaseProvider, validate_sealed_workspace,
)
from .w10_pipe_client import W10NamedPipeClient, W10PipeError
from .w10_dispatch import dispatch_to_w10


MAX_BODY_BYTES = 64 * 1024
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_EXECUTION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_NONCE = re.compile(r"^[A-Za-z0-9_-]{32,128}$")
_OPERATION = "browser.observe.blank.v1"


def require_w10_ipc_integration() -> None:
    """Fail closed until the authenticated W10 Named Pipe client is installed."""
    raise RuntimeError("w10_authenticated_ipc_not_integrated")


class Handler(BaseHTTPRequestHandler):
    # Compatibility-only observation hook for tests. The integrated W14 service
    # MUST NOT instantiate or call ExecutionHost / subprocess execution.
    host = None
    identity: RuntimeIdentity | None = None
    expected_host: str = ""
    ledger: DurableDispatchLedger | None = None
    lease_provider = UnavailableWorkspaceLeaseProvider()
    pipe_client_factory = None

    def _send(self, code: int, payload: dict) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def _check_host(self) -> bool:
        return self.headers.get("Host", "") == self.expected_host

    def _authorized(self) -> bool:
        configured = os.environ.get("ROOM_HOP_W14_TOKEN", "")
        supplied = self.headers.get("Authorization", "")
        if not configured or not supplied.startswith("Bearer "):
            return False
        candidate = supplied[7:]
        return bool(candidate) and hmac.compare_digest(candidate, configured)

    def do_GET(self):
        if not self._check_host():
            self._send(421, {"status": "BLOCKED", "reason": "invalid_host"})
            return
        if self.path == "/health":
            if self.identity is None:
                self._send(503, {"status": "BLOCKED", "reason": "runtime_not_initialized"})
                return
            self._send(200, {
                "status": "PASS",
                "service": "w14-control-plane",
                **self.identity.as_dict(),
            })
            return
        self._send(404, {"status": "NOT_FOUND"})

    def do_POST(self):
        if self.path != "/execute":
            self._send(404, {"status": "NOT_FOUND"})
            return
        if not self._check_host():
            self._send(421, {"status": "BLOCKED", "reason": "invalid_host"})
            return
        if self.headers.get("Origin"):
            self._send(403, {"status": "BLOCKED", "reason": "browser_origin_rejected"})
            return
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
            self._send(415, {"status": "BLOCKED", "reason": "content_type_required"})
            return
        if not self._authorized():
            self._send(401, {"status": "BLOCKED", "reason": "service_authentication_required"})
            return

        try:
            raw_length = self.headers.get("Content-Length", "")
            if not raw_length.isdigit():
                self._send(411, {"status": "BLOCKED", "reason": "content_length_required"})
                return
            length = int(raw_length)
            if length <= 0 or length > MAX_BODY_BYTES:
                self._send(413, {"status": "BLOCKED", "reason": "request_body_size_rejected"})
                return
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                self._send(400, {"status": "BLOCKED", "reason": "invalid_request"})
                return

            expected_fields = {
                "work_id", "grant_id", "grant_token", "execution_id", "operation",
                "params", "timeout_seconds", "nonce", "request_sha256",
            }
            if set(body) != expected_fields:
                self._send(400, {"status": "BLOCKED", "reason": "execution_request_schema_invalid"})
                return

            operation = body["operation"]
            if operation != _OPERATION or body["params"] != {}:
                self._send(403, {"status": "BLOCKED", "reason": "execution_operation_not_allowed"})
                return

            try:
                grant = verify_core_grant(
                    body["work_id"], body["grant_id"], body["grant_token"], operation,
                )
            except CoreGrantDenied:
                self._send(403, {"status": "BLOCKED", "reason": "core_grant_denied"})
                return
            except CoreGrantUnavailable:
                self._send(503, {"status": "BLOCKED", "reason": "core_authority_unavailable"})
                return

            execution_id = body["execution_id"]
            nonce = body["nonce"]
            request_sha256 = body["request_sha256"]
            timeout_seconds = body["timeout_seconds"]
            if not isinstance(execution_id, str) or not _EXECUTION_ID.fullmatch(execution_id):
                self._send(400, {"status": "BLOCKED", "reason": "invalid_execution_id"})
                return
            if not isinstance(nonce, str) or not _NONCE.fullmatch(nonce):
                self._send(400, {"status": "BLOCKED", "reason": "invalid_execution_nonce"})
                return
            if not isinstance(request_sha256, str) or not _SHA256.fullmatch(request_sha256):
                self._send(400, {"status": "BLOCKED", "reason": "invalid_request_sha256"})
                return
            if (
                not isinstance(timeout_seconds, (int, float))
                or isinstance(timeout_seconds, bool)
                or not 1 <= timeout_seconds <= grant["max_timeout_seconds"]
            ):
                self._send(403, {"status": "BLOCKED", "reason": "grant_timeout_exceeded"})
                return

            expected_fingerprint = claim_request_fingerprint(
                work_id=grant["work_id"], grant_id=grant["grant_id"],
                operation=operation, execution_id=execution_id, nonce=nonce,
                expires_at=grant["expires_at"], source_sha256=grant["source_sha256"],
                policy_revision=grant["policy_revision"],
            )
            if not hmac.compare_digest(expected_fingerprint, request_sha256):
                self._send(403, {"status": "BLOCKED", "reason": "execution_request_fingerprint_mismatch"})
                return

            try:
                actual_source_sha256 = workspace_source_sha256(grant["execution_workspace"])
            except WorkspaceDigestError:
                self._send(403, {"status": "BLOCKED", "reason": "workspace_source_digest_unavailable"})
                return
            if not hmac.compare_digest(actual_source_sha256, grant["source_sha256"]):
                self._send(403, {"status": "BLOCKED", "reason": "execution_source_digest_mismatch"})
                return

            # Acquire a durable broker lease before consuming the Core claim or
            # W14 dispatch slot. The default provider is deliberately unavailable.
            provider = self.lease_provider or UnavailableWorkspaceLeaseProvider()
            try:
                sealed = provider.acquire(
                    source_root=Path(grant["execution_workspace"]),
                    expected_sha256=grant["source_sha256"],
                    execution_id=execution_id,
                )
                validate_sealed_workspace(sealed, expected_sha256=grant["source_sha256"])
            except WorkspaceLeaseError:
                self._send(503, {
                    "status": "BLOCKED",
                    "reason": "immutable_workspace_lease_not_integrated",
                })
                return

            try:
                if self.pipe_client_factory is not None:
                    pipe_client = self.pipe_client_factory()
                else:
                    expected_w10_sid = os.environ.get("ROOM_HOP_W10_SERVICE_SID", "")
                    pipe_client = W10NamedPipeClient(expected_w10_sid)
            except W10PipeError:
                try:
                    provider.release(sealed.lease_id)
                except WorkspaceLeaseError:
                    self._send(503, {
                        "status": "IN_DOUBT",
                        "reason": "workspace_lease_release_unverified",
                    })
                    return
                self._send(503, {
                    "status": "BLOCKED",
                    "reason": "w10_authenticated_pipe_identity_not_configured",
                })
                return

            result = dispatch_to_w10(
                work_id=grant["work_id"],
                grant_id=grant["grant_id"],
                grant_token=body["grant_token"],
                operation=operation,
                execution_id=execution_id,
                nonce=nonce,
                request_sha256=request_sha256,
                source_sha256=grant["source_sha256"],
                policy_revision=grant["policy_revision"],
                expires_at=grant["expires_at"],
                lease_attestation=sealed.lease_attestation,
                ledger=self.ledger,
                pipe_client=pipe_client,
                release_lease=provider.release,
            )
            if result.get("status") == "COMPLETED":
                self._send(200, result)
            elif result.get("status") == "BLOCKED":
                self._send(403, result)
            else:
                self._send(503, result)
        except (ValueError, TypeError, KeyError, json.JSONDecodeError):
            self._send(400, {"status": "BLOCKED", "reason": "invalid_request"})
        except Exception:
            self._send(500, {"status": "BLOCKED", "reason": "w14_control_plane_error"})

    def log_message(self, *args):
        pass


def serve(host="127.0.0.1", port=8031):
    token = os.environ.get("ROOM_HOP_W14_TOKEN", "")
    if not token:
        raise RuntimeError("ROOM_HOP_W14_TOKEN_required")
    identity = RuntimeIdentity(bind_address=f"{host}:{port}")
    ledger_path = os.environ.get("ROOM_HOP_W14_LEDGER_PATH", "")
    if not ledger_path:
        raise RuntimeError("ROOM_HOP_W14_LEDGER_PATH_required")
    Handler.ledger = DurableDispatchLedger(ledger_path)
    Handler.lease_provider = UnavailableWorkspaceLeaseProvider()
    Handler.pipe_client_factory = None
    Handler.host = None
    Handler.identity = identity
    Handler.expected_host = f"{host}:{port}"
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    serve()
