from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from typing import Any, Callable
from urllib import error, request
from urllib.parse import urlparse


@dataclass(frozen=True)
class BridgeResult:
    execution_id: str | None
    work_id: str | None
    status: str
    evidence_ref: str | None = None
    exit_code: int | None = None
    stdout_ref: str | None = None
    stderr_ref: str | None = None
    artifacts: list[str] | None = None
    blocker: str | None = None
    cleanup: dict[str, Any] | None = None
    provider_type: str = "HTTP_EXECUTION_HOST"
    runtime_instance_id: str | None = None
    runtime_build_hash: str | None = None
    runtime_started_at: str | None = None
    runtime_pid: int | None = None
    runtime_platform: str | None = None
    runtime_bind_address: str | None = None
    raw: dict[str, Any] | None = None

    def as_dict(self):
        return asdict(self)


class ExecutionHostBridge:
    """WEE boundary adapter. Caller booleans and caller commands are never authority."""

    def __init__(self, endpoint: str | None = None, timeout: float = 30.0,
                 transport: Callable[[str, bytes, float], tuple[int, bytes]] | None = None):
        self.endpoint = (endpoint or os.getenv("EXECUTION_HOST_URL", "http://127.0.0.1:8031")).rstrip("/")
        parsed = urlparse(self.endpoint)
        if parsed.scheme != "https" and parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("remote_execution_host_requires_https")
        self.timeout = timeout
        self.transport = transport or self._http_transport

    @staticmethod
    def _http_transport(url: str, body: bytes, timeout: float) -> tuple[int, bytes]:
        req = request.Request(url, data=body,
                              headers={"Content-Type": "application/json", "Accept": "application/json"},
                              method="POST")
        try:
            with request.urlopen(req, timeout=timeout) as response:
                return response.status, response.read()
        except error.HTTPError as exc:
            return exc.code, exc.read(65536)

    def invoke(self, grant: Any, execution_request: Any) -> BridgeResult:
        if not isinstance(grant, dict) or not isinstance(execution_request, dict):
            return BridgeResult(None, None, "BLOCKED", blocker="grant_and_execution_request_must_be_mappings")
        work_id = grant.get("work_id")
        grant_id = grant.get("grant_id")
        grant_token = grant.get("grant_token")
        operation = execution_request.get("operation")
        if not all(isinstance(x, str) and x for x in (work_id, grant_id, grant_token, operation)):
            return BridgeResult(None, work_id if isinstance(work_id, str) else None,
                                "BLOCKED", blocker="core_grant_envelope_required")
        if "command" in execution_request or execution_request.get("params", {}) != {}:
            return BridgeResult(None, work_id, "BLOCKED", blocker="caller_command_or_params_not_allowed")
        execution_id = execution_request.get("execution_id")
        nonce = execution_request.get("nonce")
        if (not isinstance(execution_id, str) or not execution_id
                or not isinstance(nonce, str) or len(nonce) < 32):
            return BridgeResult(None, work_id, "BLOCKED", blocker="invalid_execution_identity")
        body = json.dumps({
            "work_id": work_id, "grant_id": grant_id, "grant_token": grant_token,
            "execution_id": execution_id, "nonce": nonce, "operation": operation, "params": {},
        }, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        try:
            code, payload = self.transport(self.endpoint + "/execute", body, self.timeout)
            data = json.loads(payload.decode("utf-8"))
            if not isinstance(data, dict):
                return BridgeResult(execution_id, work_id, "BLOCKED", blocker="invalid_execution_host_response")
            status = data.get("status", "BLOCKED")
            if (code < 200 or code >= 300) and status != "IN_DOUBT":
                status = "BLOCKED"
            result = data.get("execution_result") if isinstance(data.get("execution_result"), dict) else {}
            return BridgeResult(
                data.get("execution_id", execution_id), work_id, status,
                result.get("evidence_ref"), result.get("exit_code"), result.get("stdout_ref"),
                result.get("stderr_ref"), result.get("artifacts") or [],
                data.get("blocker"), result.get("cleanup") or {},
                result.get("provider_type", "HTTP_EXECUTION_HOST"),
                result.get("runtime_instance_id"), result.get("runtime_build_hash"),
                result.get("runtime_started_at"), result.get("runtime_pid"),
                result.get("runtime_platform"), result.get("runtime_bind_address"), data,
            )
        except (TimeoutError, error.URLError, OSError) as exc:
            return BridgeResult(execution_id, work_id, "IN_DOUBT",
                                blocker="execution_host_unreachable:" + type(exc).__name__,
                                cleanup={"process_reaped": False})
        except (ValueError, UnicodeError) as exc:
            return BridgeResult(execution_id, work_id, "IN_DOUBT",
                                blocker="invalid_execution_host_response:" + type(exc).__name__,
                                cleanup={"process_reaped": False})


def execute_work(grant: Any, execution_request: Any, *, endpoint: str | None = None,
                 timeout: float = 30.0, transport=None) -> BridgeResult:
    return ExecutionHostBridge(endpoint, timeout, transport).invoke(grant, execution_request)
