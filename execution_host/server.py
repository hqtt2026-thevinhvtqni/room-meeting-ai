from __future__ import annotations

import ipaddress
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .authority import AuthorityError, ClaimCoordinator, CoreAuthorityClient
from .host import ExecutionHost
from .identity import RuntimeIdentity
from .models import WorkContext, ExecutionRequest


class Handler(BaseHTTPRequestHandler):
    host: ExecutionHost | None = None
    coordinator: ClaimCoordinator | None = None

    def _send(self, code, payload):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            if self.host is None:
                self._send(503, {"status": "BLOCKED", "reason": "runtime_not_initialized"})
                return
            configured = self.coordinator is not None
            self._send(200 if configured else 503, {
                "status": "PASS" if configured else "BLOCKED",
                "service": "execution-host",
                "provider": self.host.provider_type,
                "core_authority_configured": configured,
                **self.host.identity(),
            })
            return
        self._send(404, {"status": "NOT_FOUND"})

    def do_POST(self):
        if self.path != "/execute":
            self._send(404, {"status": "NOT_FOUND"})
            return
        if self.coordinator is None or self.host is None:
            self._send(503, {"status": "BLOCKED", "reason": "core_authority_not_configured"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 65536:
                self._send(400, {"status": "BLOCKED", "reason": "invalid_request_size"})
                return
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            result = self.coordinator.run(body)
            self._send(200, result)
        except (ValueError, UnicodeError, json.JSONDecodeError):
            self._send(400, {"status": "BLOCKED", "reason": "invalid_request"})
        except AuthorityError as exc:
            self._send(403, {"status": "BLOCKED", "reason": str(exc)})
        except Exception as exc:
            self._send(500, {"status": "BLOCKED", "reason": "execution_host_internal_error:" + type(exc).__name__})

    def log_message(self, *args):
        pass


def _operation_registry(value: str | None) -> dict[str, tuple[str, ...]]:
    if not value:
        return {}
    try:
        raw = json.loads(value)
    except (TypeError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    result = {}
    for key, command in raw.items():
        if not (isinstance(key, str) and key and isinstance(command, list)
                and command and all(isinstance(part, str) and part for part in command)):
            continue
        executable = command[0].replace("\\", "/").rsplit("/", 1)[-1].lower().removesuffix(".exe")
        pytest_only = executable == "pytest" or (
            executable in {"python", "python3"} and len(command) >= 3
            and command[1] == "-m" and command[2] == "pytest"
        )
        if not pytest_only or any(part in {"&&", "||", ";", "|", ">", "<", "`"} for part in command):
            continue
        result[key] = tuple(command)
    return result


def serve(host: str | None = None, port: int | None = None, *,
          core_url: str | None = None,
          operation_registry: dict[str, tuple[str, ...]] | None = None):
    host = host or os.getenv("ROOM_HOP_EXECUTION_HOST_BIND", "127.0.0.1")
    port = port or int(os.getenv("ROOM_HOP_EXECUTION_HOST_PORT", "8031"))
    try:
        bind_ip = ipaddress.ip_address(host)
    except ValueError:
        raise ValueError("execution_host_bind_must_be_private_ip") from None
    if bind_ip.is_unspecified or bind_ip.is_multicast or not (bind_ip.is_private or bind_ip.is_loopback):
        raise ValueError("execution_host_bind_must_be_private_ip")
    if not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError("invalid_execution_host_port")
    identity = RuntimeIdentity(bind_address=f"{host}:{port}")
    execution_host = ExecutionHost(runtime_identity=identity)
    authority_url = core_url or os.getenv("ROOM_HOP_CORE_AUTHORITY_URL")
    if operation_registry is not None:
        candidate = {
            key: list(value) for key, value in operation_registry.items()
            if isinstance(key, str) and isinstance(value, (tuple, list))
        }
        registry = _operation_registry(json.dumps(candidate))
    else:
        registry = _operation_registry(os.getenv("ROOM_HOP_W14_OPERATION_REGISTRY"))
    coordinator = None
    w10_url = os.getenv("ROOM_HOP_W10_PROVIDER_URL", "").strip()
    w10_credential = os.getenv("ROOM_HOP_W10_PROVIDER_CREDENTIAL", "")
    if authority_url and registry and w10_url and len(w10_credential) >= 32:
        from .w10_provider import W10ProviderClient

        client = CoreAuthorityClient(authority_url)
        provider = W10ProviderClient(w10_url, w10_credential)

        def execute(grant, command, timeout, execution_id, claim_ref, nonce, request_sha256):
            # W14 never launches a local substitute: the committed Core Claim is
            # delegated to the separately authenticated W10 provider boundary.
            return provider.execute(
                grant, execution_id, nonce, claim_ref, request_sha256, timeout
            )

        coordinator = ClaimCoordinator(client, registry, execute)

    Handler.host = execution_host
    Handler.coordinator = coordinator
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    serve()
