from __future__ import annotations

import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .host import ExecutionHost
from .identity import RuntimeIdentity
from .models import WorkContext, ExecutionRequest
from .core_grant import CoreGrantDenied, CoreGrantUnavailable, verify_core_grant
from .dispatch_ledger import DurableDispatchLedger, LedgerConflict
from .source_digest import WorkspaceDigestError, workspace_source_sha256
from .workspace_lease import WorkspaceLeaseError, require_workspace_lease_integration


MAX_BODY_BYTES = 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    host: ExecutionHost | None = None
    expected_host: str = ""
    ledger: DurableDispatchLedger | None = None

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
            if self.host is None:
                self._send(503, {"status": "BLOCKED", "reason": "runtime_not_initialized"})
                return
            self._send(200, {
                "status": "PASS",
                "service": "execution-host",
                "provider": self.host.provider_type,
                **self.host.identity(),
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
        # Browser-originated requests are not part of the W14 service protocol.
        if self.headers.get("Origin"):
            self._send(403, {"status": "BLOCKED", "reason": "browser_origin_rejected"})
            return
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
            self._send(415, {"status": "BLOCKED", "reason": "content_type_required"})
            return
        if not self._authorized():
            self._send(401, {"status": "BLOCKED", "reason": "service_authentication_required"})
            return
        if self.host is None:
            self._send(503, {"status": "BLOCKED", "reason": "runtime_not_initialized"})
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

            # WorkContext is constructed only from Core's online grant response.
            # Caller-supplied authorized/workspace/path fields are never accepted.
            try:
                grant = verify_core_grant(
                    body.get("work_id"),
                    body.get("grant_id"),
                    body.get("grant_token"),
                )
            except CoreGrantDenied:
                self._send(403, {"status": "BLOCKED", "reason": "core_grant_denied"})
                return
            except CoreGrantUnavailable:
                self._send(503, {"status": "BLOCKED", "reason": "core_authority_unavailable"})
                return

            execution_id = body.get("execution_id")
            if (
                not isinstance(execution_id, str)
                or not execution_id
                or len(execution_id) > 128
            ):
                self._send(400, {"status": "BLOCKED", "reason": "invalid_execution_id"})
                return

            context_payload = {
                "work_id": grant["work_id"],
                "work_name": grant["work_name"],
                "workspace_root": grant["workspace_root"],
                "execution_workspace": grant["execution_workspace"],
                "evidence_root": grant["evidence_root"],
                "authorized": True,
                "grant_id": grant["grant_id"],
                "policy_revision": grant["policy_revision"],
                "source_sha256": grant["source_sha256"],
                "purpose": grant["purpose"],
                "execution_id": execution_id,
            }
            ctx = WorkContext(**context_payload)

            request_payload = body.get("execution_request", {})
            if not isinstance(request_payload, dict):
                self._send(400, {"status": "BLOCKED", "reason": "invalid_execution_request"})
                return
            req = ExecutionRequest(**request_payload)
            if req.timeout_seconds > grant["max_timeout_seconds"]:
                self._send(403, {"status": "BLOCKED", "reason": "grant_timeout_exceeded"})
                return
            try:
                actual_source_sha256 = workspace_source_sha256(ctx.execution_workspace)
            except WorkspaceDigestError:
                self._send(403, {"status": "BLOCKED", "reason": "workspace_source_digest_unavailable"})
                return
            if not hmac.compare_digest(actual_source_sha256, ctx.source_sha256):
                self._send(403, {"status": "BLOCKED", "reason": "execution_source_digest_mismatch"})
                return
            # R-04 hard gate: digest preflight is not an immutable workspace
            # lease. Do not consume a durable dispatch slot or launch a child
            # until the reviewed Windows broker is integrated end-to-end.
            try:
                require_workspace_lease_integration()
            except WorkspaceLeaseError:
                self._send(503, {
                    "status": "BLOCKED",
                    "reason": "immutable_workspace_lease_not_integrated",
                })
                return
            if self.ledger is None:
                self._send(503, {"status": "BLOCKED", "reason": "durable_dispatch_ledger_unavailable"})
                return
            try:
                decision = self.ledger.claim(
                    grant_id=ctx.grant_id,
                    execution_id=ctx.execution_id,
                    work_id=ctx.work_id,
                    request=request_payload,
                )
            except LedgerConflict:
                self._send(409, {"status": "BLOCKED", "reason": "execution_key_conflict"})
                return
            if decision["decision"] == "REPLAY":
                self._send(200, decision["result"])
                return
            if decision["decision"] == "IN_DOUBT":
                self._send(409, {
                    "status": "IN_DOUBT",
                    "execution_id": ctx.execution_id,
                    "work_id": ctx.work_id,
                    "grant_id": ctx.grant_id,
                    "reason": "prior_dispatch_claim_not_safely_replayable",
                    "ledger_state": decision["state"],
                })
                return
            try:
                result = self.host.execute_work(ctx, req).as_dict()
                self.ledger.complete(
                    grant_id=ctx.grant_id,
                    execution_id=ctx.execution_id,
                    result=result,
                )
            except Exception:
                self.ledger.mark_unknown(
                    grant_id=ctx.grant_id,
                    execution_id=ctx.execution_id,
                )
                raise
            self._send(200, result)
        except (ValueError, TypeError, KeyError, json.JSONDecodeError):
            self._send(400, {"status": "BLOCKED", "reason": "invalid_request"})
        except Exception:
            self._send(500, {"status": "BLOCKED", "reason": "execution_host_error"})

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
    Handler.host = ExecutionHost(runtime_identity=identity)
    Handler.expected_host = f"{host}:{port}"
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    serve()
