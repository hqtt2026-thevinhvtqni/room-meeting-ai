from __future__ import annotations

import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .host import ExecutionHost
from .identity import RuntimeIdentity
from .models import WorkContext, ExecutionRequest


MAX_BODY_BYTES = 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    host: ExecutionHost | None = None
    expected_host: str = ""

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
            if not isinstance(body, dict) or not isinstance(body.get("work_context"), dict):
                self._send(400, {"status": "BLOCKED", "reason": "invalid_request"})
                return
            # Authorization is established by the authenticated service boundary,
            # never by a caller-controlled JSON boolean.
            context_payload = dict(body["work_context"])
            context_payload["authorized"] = True
            ctx = WorkContext(**context_payload)
            request_payload = body.get("execution_request", {})
            if not isinstance(request_payload, dict):
                self._send(400, {"status": "BLOCKED", "reason": "invalid_execution_request"})
                return
            req = ExecutionRequest(**request_payload)
            result = self.host.execute_work(ctx, req).as_dict()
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
    Handler.host = ExecutionHost(runtime_identity=identity)
    Handler.expected_host = f"{host}:{port}"
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    serve()
