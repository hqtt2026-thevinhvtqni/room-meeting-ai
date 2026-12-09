from __future__ import annotations

import json
import os
import secrets
import uuid
from dataclasses import asdict, dataclass, is_dataclass
from typing import Any, Callable
from urllib import error, request
from urllib.parse import quote

from .core_grant import claim_request_fingerprint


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
    grant_id: str | None = None
    policy_revision: str | None = None
    source_sha256: str | None = None
    purpose: str | None = None
    raw: dict[str, Any] | None = None

    def as_dict(self):
        return asdict(self)


class ExecutionHostBridge:
    """WEE-to-W14 adapter; sends a Core grant, never a caller-authored WorkContext."""

    def __init__(
        self,
        endpoint: str | None = None,
        timeout: float = 30.0,
        transport: Callable[[str, bytes, float], tuple[int, bytes]] | None = None,
        service_token: str | None = None,
    ):
        self.endpoint = (
            endpoint or os.getenv("EXECUTION_HOST_URL", "http://127.0.0.1:8031")
        ).rstrip("/")
        self.timeout = timeout
        self.service_token = service_token if service_token is not None else os.getenv("ROOM_HOP_W14_TOKEN", "")
        self.transport = transport or self._http_transport
        self.uses_default_transport = transport is None

    def _http_transport(self, url: str, body: bytes, timeout: float) -> tuple[int, bytes]:
        if not self.service_token:
            raise PermissionError("w14_service_token_required")
        req = request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Authorization": "Bearer " + self.service_token,
            },
            method="POST",
        )
        with request.urlopen(req, timeout=timeout) as response:
            return response.status, response.read()

    @staticmethod
    def _to_dict(value: Any) -> dict[str, Any]:
        if isinstance(value, dict):
            return dict(value)
        if hasattr(value, "as_dict"):
            return value.as_dict()
        if is_dataclass(value):
            return asdict(value)
        raise TypeError("grant_must_be_mapping_or_dataclass")

    def invoke_for_work(self, work_id: str, execution_request: Any) -> BridgeResult:
        """Ask Core for a W14-scoped grant, then forward that grant to W14."""
        credential = os.getenv("ROOM_HOP_CORE_SERVICE_CREDENTIAL", "")
        core_url = os.getenv("ROOM_HOP_CORE_URL", "http://127.0.0.1:8000").rstrip("/")
        if not credential:
            return BridgeResult(None, work_id, "BLOCKED", blocker="core_service_credential_required")
        try:
            run = self._to_dict(execution_request)
            operation = run.get("operation")
            if operation != "browser.observe.blank.v1" or run.get("params", {}) != {}:
                return BridgeResult(None, work_id, "BLOCKED", blocker="execution_operation_not_allowed")
            timeout = run.get("timeout_seconds", 30)
            if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not 1 <= timeout <= 900:
                return BridgeResult(None, work_id, "BLOCKED", blocker="invalid_execution_timeout")
            body = json.dumps(
                {"purpose": "room_hop_execute", "operation": operation, "max_timeout_seconds": int(timeout)},
                separators=(",", ":"),
            ).encode("utf-8")
            req = request.Request(
                f"{core_url}/works/{quote(work_id, safe='')}/execution-grants",
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "X-ROOM-HOP-SERVICE-CREDENTIAL": credential,
                },
                method="POST",
            )
            with request.urlopen(req, timeout=3.0) as response:
                if response.status != 200:
                    return BridgeResult(None, work_id, "BLOCKED", blocker="core_grant_issue_http_" + str(response.status))
                raw = response.read(65537)
                if len(raw) > 65536:
                    return BridgeResult(None, work_id, "BLOCKED", blocker="core_grant_response_too_large")
            grant = json.loads(raw.decode("utf-8"))
            if not isinstance(grant, dict) or grant.get("work_id") != work_id:
                return BridgeResult(None, work_id, "BLOCKED", blocker="core_grant_issue_response_invalid")
            if grant.get("identity") != os.getenv("ROOM_HOP_W14_CORE_IDENTITY", "w14-execution-host"):
                return BridgeResult(None, work_id, "BLOCKED", blocker="core_grant_identity_mismatch")
            return self.invoke(grant, run)
        except error.HTTPError as exc:
            return BridgeResult(None, work_id, "BLOCKED", blocker="core_grant_issue_http_" + str(exc.code))
        except (error.URLError, TimeoutError, OSError) as exc:
            return BridgeResult(None, work_id, "BLOCKED", blocker="core_authority_unavailable:" + type(exc).__name__)
        except (ValueError, UnicodeError, TypeError) as exc:
            return BridgeResult(None, work_id, "BLOCKED", blocker="core_grant_issue_invalid:" + type(exc).__name__)

    def invoke(self, grant: Any, execution_request: Any) -> BridgeResult:
        try:
            binding = self._to_dict(grant)
            run = self._to_dict(execution_request)
        except (TypeError, ValueError) as exc:
            return BridgeResult(None, None, "BLOCKED", blocker="invalid_grant_envelope:" + type(exc).__name__)

        work_id = binding.get("work_id")
        grant_id = binding.get("grant_id")
        grant_token = binding.get("grant_token")
        if (
            not isinstance(work_id, str)
            or not isinstance(grant_id, str)
            or not isinstance(grant_token, str)
            or not grant_token
        ):
            return BridgeResult(None, work_id if isinstance(work_id, str) else None, "BLOCKED", blocker="core_grant_required")

        if self.uses_default_transport and not self.service_token:
            return BridgeResult(None, work_id, "BLOCKED", blocker="w14_service_token_required", grant_id=grant_id)

        operation = run.get("operation")
        if (
            operation != "browser.observe.blank.v1"
            or run.get("params", {}) != {}
            or binding.get("operation") != operation
            or operation not in binding.get("allowed_operations", [])
        ):
            return BridgeResult(None, work_id, "BLOCKED", blocker="execution_operation_not_allowed", grant_id=grant_id)

        execution_id = binding.get("execution_id") or uuid.uuid4().hex
        if not isinstance(execution_id, str) or not execution_id or len(execution_id) > 128:
            return BridgeResult(None, work_id, "BLOCKED", blocker="invalid_execution_id", grant_id=grant_id)
        nonce = secrets.token_urlsafe(32)
        try:
            request_sha256 = claim_request_fingerprint(
                work_id=work_id, grant_id=grant_id, operation=operation,
                execution_id=execution_id, nonce=nonce, expires_at=binding["expires_at"],
                source_sha256=binding["source_sha256"], policy_revision=binding["policy_revision"],
            )
        except (KeyError, TypeError, ValueError):
            return BridgeResult(None, work_id, "BLOCKED", blocker="invalid_core_grant_binding", grant_id=grant_id)

        body = json.dumps(
            {
                "work_id": work_id,
                "grant_id": grant_id,
                "grant_token": grant_token,
                "execution_id": execution_id,
                "operation": operation,
                "params": {},
                "timeout_seconds": run.get("timeout_seconds", 30),
                "nonce": nonce,
                "request_sha256": request_sha256,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")

        try:
            code, payload = self.transport(self.endpoint + "/execute", body, self.timeout)
            data = json.loads(payload.decode("utf-8"))
            if not isinstance(data, dict):
                return BridgeResult(execution_id, work_id, "BLOCKED", blocker="invalid_execution_host_response", grant_id=grant_id)
            result = data.get("result") if isinstance(data.get("result"), dict) else data
            if code < 200 or code >= 300:
                return BridgeResult(
                    execution_id, work_id, "BLOCKED",
                    blocker=result.get("reason") or "execution_host_http_" + str(code),
                    grant_id=grant_id, raw=data,
                )
            # Do not fall back to request values: the response must bind to this exact call.
            if result.get("work_id") != work_id or result.get("execution_id") != execution_id:
                return BridgeResult(
                    execution_id, work_id, "BLOCKED",
                    blocker="execution_host_response_identity_mismatch",
                    grant_id=grant_id, raw=data,
                )
            return BridgeResult(
                execution_id=execution_id,
                work_id=work_id,
                status=result.get("status", "BLOCKED"),
                evidence_ref=result.get("evidence_ref"),
                exit_code=result.get("exit_code"),
                stdout_ref=result.get("stdout_ref"),
                stderr_ref=result.get("stderr_ref"),
                artifacts=result.get("artifacts") or [],
                blocker=result.get("blocker"),
                cleanup=result.get("cleanup") or {},
                provider_type=result.get("provider_type", "HTTP_EXECUTION_HOST"),
                runtime_instance_id=result.get("runtime_instance_id"),
                runtime_build_hash=result.get("runtime_build_hash"),
                runtime_started_at=result.get("runtime_started_at"),
                runtime_pid=result.get("runtime_pid"),
                runtime_platform=result.get("runtime_platform"),
                runtime_bind_address=result.get("runtime_bind_address"),
                grant_id=grant_id,
                policy_revision=result.get("policy_revision"),
                source_sha256=result.get("source_sha256"),
                purpose=result.get("purpose"),
                raw=data,
            )
        except PermissionError as exc:
            return BridgeResult(execution_id, work_id, "BLOCKED", blocker=str(exc), grant_id=grant_id)
        except (TimeoutError, error.URLError, OSError) as exc:
            return BridgeResult(execution_id, work_id, "BLOCKED", blocker="execution_host_unreachable:" + type(exc).__name__, cleanup={"process_reaped": False}, grant_id=grant_id)
        except (ValueError, UnicodeError) as exc:
            return BridgeResult(execution_id, work_id, "BLOCKED", blocker="invalid_execution_host_json:" + type(exc).__name__, cleanup={"process_reaped": False}, grant_id=grant_id)


def execute_work(
    grant: Any,
    execution_request: Any,
    *,
    endpoint: str | None = None,
    timeout: float = 30.0,
    transport=None,
    service_token: str | None = None,
) -> BridgeResult:
    return ExecutionHostBridge(endpoint, timeout, transport, service_token).invoke(grant, execution_request)
