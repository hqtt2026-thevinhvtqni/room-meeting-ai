from __future__ import annotations

import importlib
import hmac
import json
import os
import sys
import tempfile
import threading
from dataclasses import asdict, replace
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from agent_runtime import AgentRuntime
from models import Action, ActionValidationError, SafetyPolicy
from process_supervisor import HostOwnerLease, ProcessSupervisor

PORT = int(os.getenv("COMPUTER_AGENT_PORT", "8787"))
HEADLESS = os.getenv("COMPUTER_AGENT_HEADLESS", "0") == "1"
WORK_ID = os.getenv("COMPUTER_AGENT_WORK_ID", "10")
SERVICE_VERSION = "1.5.0"

# One process-wide browser lease. ThreadingHTTPServer can receive concurrent
# requests; never allow a second request to dispatch while a timed-out worker
# from the first request may still touch the shared browser/adapter lifecycle.
_EXECUTION_LOCK = threading.Lock()
_HOST_OWNER_LEASE: HostOwnerLease | None = None
_W10_PROTECTED_INGRESS = None


def allowed_origins() -> set[str]:
    raw = os.getenv("COMPUTER_AGENT_ALLOWED_ORIGINS", "http://127.0.0.1:3010")
    return {item.strip() for item in raw.split(",") if item.strip()}


def request_token() -> str:
    return os.getenv("COMPUTER_AGENT_API_TOKEN", "")


def local_host_api_enabled() -> bool:
    """Legacy local host operations are opt-in and are not Core-authorized."""
    return os.getenv("COMPUTER_AGENT_LOCAL_HOST_API_ENABLED", "0") == "1"


def build_policy() -> SafetyPolicy:
    """Server-side policy. A client can never grant itself destructive rights:
    only this process environment can, per SAFETY_POLICY §4."""
    prefix_raw = os.getenv("COMPUTER_AGENT_ALLOWED_PATHS", "06_EVIDENCE")
    domain_raw = os.getenv("COMPUTER_AGENT_ALLOWED_DOMAINS", "").strip()
    return SafetyPolicy(
        allow_destructive=os.getenv("COMPUTER_AGENT_ALLOW_DESTRUCTIVE", "0") == "1",
        action_timeout_seconds=float(os.getenv("COMPUTER_AGENT_ACTION_TIMEOUT_SECONDS", "30")),
        observation_timeout_seconds=float(os.getenv("COMPUTER_AGENT_OBSERVATION_TIMEOUT_SECONDS", "15")),
        workflow_timeout_seconds=float(os.getenv("COMPUTER_AGENT_WORKFLOW_TIMEOUT_SECONDS", "600")),
        allowed_path_prefixes=tuple(p.strip() for p in prefix_raw.split(",") if p.strip()),
        allowed_domains=tuple(d.strip() for d in domain_raw.split(",") if d.strip()) or None,
        work_root=os.getenv("COMPUTER_AGENT_WORK_ROOT") or None,
    )


def build_adapter():
    """Adapter factory — keeps the HTTP layer testable without Chromium."""
    target = os.getenv("COMPUTER_AGENT_ADAPTER_MODULE", "").strip()
    if target:
        module_name, _, class_name = target.partition(":")
        module = importlib.import_module(module_name)
        return getattr(module, class_name)()
    from browser_adapter import PlaywrightBrowserAdapter
    return PlaywrightBrowserAdapter(HEADLESS)


def _write_durable_text(path: Path, value: str) -> None:
    """Atomically persist a result artifact before its ledger is marked complete."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        if os.name != "nt":
            directory_fd = os.open(str(path.parent), os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


class Handler(BaseHTTPRequestHandler):
    server_version = f"computer-agent/{SERVICE_VERSION}"

    def _send(self, status: int, payload: dict, origin: str | None = None) -> None:
        raw = b"" if status == 204 else json.dumps(payload, ensure_ascii=False, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        if origin and origin in allowed_origins():
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format, *args):  # keep test output readable
        if os.getenv("COMPUTER_AGENT_VERBOSE") == "1":
            super().log_message(format, *args)

    def do_OPTIONS(self):
        origin = self.headers.get("Origin", "")
        if self.path not in {"/agent/execute", "/agent/host/execute"}:
            return self._send(404, {"status": "FAIL", "error": "not_found"})
        if self.path == "/agent/host/execute" and not local_host_api_enabled():
            return self._send(403, {"status": "BLOCKED", "error": "local_host_api_disabled"})
        requested_method = self.headers.get("Access-Control-Request-Method", "").upper()
        requested_headers = {h.strip().lower() for h in self.headers.get("Access-Control-Request-Headers", "").split(",") if h.strip()}
        if origin not in allowed_origins():
            return self._send(403, {"status": "BLOCKED", "error": "origin_not_allowed"})
        if requested_method != "POST" or not {"authorization", "content-type"}.issubset(requested_headers) or not requested_headers.issubset({"authorization", "content-type"}):
            return self._send(403, {"status": "BLOCKED", "error": "preflight_not_allowed"})
        self._send(204, {}, origin=origin)

    def do_GET(self):
        origin = self.headers.get("Origin", "")
        if origin and origin not in allowed_origins():
            return self._send(403, {"status": "BLOCKED", "error": "origin_not_allowed"})
        if self.path == "/health":
            policy = build_policy()
            return self._send(200, {
                "status": "ok",
                "service": "computer-agent",
                "version": SERVICE_VERSION,
                "w14_protected_ingress": {
                    "configured": bool(os.getenv("COMPUTER_AGENT_W14_CREDENTIAL")
                                       and len(os.getenv("COMPUTER_AGENT_W14_CREDENTIAL", "")) >= 32
                                       and os.getenv("ROOM_HOP_CORE_AUTHORITY_URL")
                                       and os.getenv("COMPUTER_AGENT_W14_LEDGER_PATH")
                                       and os.getenv("COMPUTER_AGENT_W14_OPERATION_REGISTRY")),
                    "authorization_domain": "W14_SERVICE_AND_CORE_CLAIM_VERIFIED",
                    "endpoint": "/room-hop/execute",
                },
                "port": PORT,
                "work_id": WORK_ID,
                "execution_busy": _EXECUTION_LOCK.locked(),
                "policy": {
                    "allow_destructive": policy.allow_destructive,
                    "max_action_retries": policy.max_action_retries,
                    "action_timeout_seconds": policy.action_timeout_seconds,
                    "workflow_timeout_seconds": policy.workflow_timeout_seconds,
                },
                "process_containment_profile": (
                    "windows-job-object-kill-on-close-v1" if os.name == "nt"
                    else ("posix-process-group-limited-v1"
                          if os.getenv("COMPUTER_AGENT_ALLOW_LIMITED_PROCESS_GROUP") == "1"
                          else "UNSUPPORTED_CGROUP_V2_REQUIRED")
                ),
                "owner_generation": _HOST_OWNER_LEASE.generation if _HOST_OWNER_LEASE else None,
                "host_capability_endpoint": "/agent/host/execute",
                "host_capabilities": {
                    "enabled": local_host_api_enabled(),
                    "authorization_domain": "LOCAL_OPERATOR_ONLY_NOT_CORE_AUTHORIZED",
                    "supported_operations": [
                        "list_directory", "read_file", "write_file", "run_pytest",
                        "run_powershell_script", "validate_acceptance_manifest", "validate_acceptance_manifest",
                    ],
                    "validator_ready": all(os.getenv(name) for name in (
                        "COMPUTER_AGENT_VALIDATOR_SHA256",
                        "COMPUTER_AGENT_VALIDATOR_SCHEMA_SHA256",
                        "COMPUTER_AGENT_VALIDATOR_POLICY_SHA256",
                        "COMPUTER_AGENT_VALIDATOR_HMAC_KEY",
                        "COMPUTER_AGENT_VALIDATOR_KEY_ID",
                    )),
                    "read_roots": "configured" if os.getenv("COMPUTER_AGENT_HOST_ALLOWED_ROOTS") else "work10_default",
                    "write_enabled": bool(os.getenv("COMPUTER_AGENT_HOST_WRITABLE_ROOTS")),
                    "powershell_enabled": os.name == "nt" and bool(os.getenv("COMPUTER_AGENT_HOST_POWERSHELL_ROOTS")),
                    "pytest_enabled": True,
                },
            }, origin=origin if origin else None)
        self._send(404, {"status": "FAIL", "error": "not_found"}, origin=origin if origin else None)

    def _do_protected_execute(self):
        global _W10_PROTECTED_INGRESS
        if self.headers.get("Transfer-Encoding"):
            return self._send(400, {"status": "BLOCKED", "reason": "transfer_encoding_not_supported"})
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
            return self._send(415, {"status": "BLOCKED", "reason": "content_type_must_be_application_json"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 65536:
                return self._send(400, {"status": "BLOCKED", "reason": "invalid_request_size"})
            body = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeError, json.JSONDecodeError):
            return self._send(400, {"status": "BLOCKED", "reason": "invalid_request"})
        try:
            if _W10_PROTECTED_INGRESS is None:
                from protected_ingress import W10ProtectedIngress
                _W10_PROTECTED_INGRESS = W10ProtectedIngress()
            state, cached, prepared = _W10_PROTECTED_INGRESS.prepare(
                body, self.headers.get("X-ROOM-HOP-W14-CREDENTIAL", "")
            )
        except PermissionError as exc:
            return self._send(403, {"status": "BLOCKED", "reason": str(exc)})
        except (ValueError, RuntimeError) as exc:
            return self._send(503, {"status": "BLOCKED", "reason": str(exc)})
        if state == "COMPLETED" and cached:
            return self._send(200, cached)
        if state == "IN_DOUBT":
            return self._send(409, {"status": "IN_DOUBT", "execution_id": body.get("execution_id"),
                                    "redispatched": False, "reason": "prior_w10_dispatch_not_replayable"})
        if state == "CONFLICT" or prepared is None:
            return self._send(409, {"status": "BLOCKED", "reason": "execution_identity_conflict"})

        request_body = prepared["body"]
        grant = prepared["grant"]
        if not _EXECUTION_LOCK.acquire(blocking=False):
            response = {"status": "IN_DOUBT", "execution_id": request_body["execution_id"],
                        "claim_ref": request_body["claim_ref"], "redispatched": False,
                        "reason": "w10_execution_busy_after_durable_reservation"}
            try:
                _W10_PROTECTED_INGRESS.finish(prepared, response)
            except Exception:
                pass
            return self._send(409, response)

        try:
            workspace = Path(grant["execution_workspace"]).expanduser().resolve(strict=True)
            if not workspace.is_dir():
                raise RuntimeError("core_execution_workspace_not_available_on_w10")
            policy = replace(build_policy(), work_root=str(workspace))
            owner_generation = _HOST_OWNER_LEASE.generation if _HOST_OWNER_LEASE else 0
            # Keep ProcessSupervisor journals outside the Core-bound source
            # workspace so execution bookkeeping cannot mutate its source digest.
            process_root = Path(__file__).resolve().parents[1]
            supervisor = ProcessSupervisor(work_root=process_root, owner_generation=owner_generation)
            worker_request = {
                "mode": "host",
                "operation": prepared["operation"],
                "arguments": prepared["arguments"],
                "policy": asdict(policy),
                "work_id": request_body["work_id"],
            }
            result = supervisor.execute(
                worker_request, timeout_seconds=float(request_body["timeout_seconds"]) + 5.0
            )
            worker_status = result.get("status") if isinstance(result, dict) else None
            status_map = {"PASS": "PASS", "FAIL": "FAILED", "BLOCKED": "BLOCKED",
                          "TIMEOUT": "TIMEOUT", "DENIED": "DENIED", "CANCELLED": "CANCELLED"}
            status = status_map.get(worker_status, "BLOCKED")
            nested = result.get("result", {}) if isinstance(result, dict) else {}
            if not isinstance(nested, dict):
                nested = {}
            evidence_root = Path(grant["evidence_root"]).expanduser().resolve()
            execution_root = evidence_root / request_body["execution_id"]
            runtime_root = execution_root / "runtime"
            runtime_root.mkdir(parents=True, exist_ok=True)
            stdout_path = runtime_root / "stdout.log"
            stderr_path = runtime_root / "stderr.log"
            _write_durable_text(stdout_path, str(nested.get("stdout", "")))
            _write_durable_text(stderr_path, str(nested.get("stderr", "")))
            evidence_path = execution_root / "W10_FINAL_RESULT.json"
            _write_durable_text(
                evidence_path,
                json.dumps(result, sort_keys=True, ensure_ascii=False, indent=2, default=str) + "\n",
            )
            response = {
                "status": status,
                "execution_id": request_body["execution_id"],
                "claim_ref": request_body["claim_ref"],
                "stdout_ref": str(stdout_path),
                "stderr_ref": str(stderr_path),
                "evidence_ref": str(evidence_path),
                "cleanup": result.get("cleanup", {}) if isinstance(result, dict) else {},
                "redispatched": False,
            }
        except Exception as exc:
            response = {"status": "IN_DOUBT", "execution_id": request_body["execution_id"],
                        "claim_ref": request_body["claim_ref"], "redispatched": False,
                        "reason": "w10_execution_outcome_unknown:" + type(exc).__name__}
        finally:
            _EXECUTION_LOCK.release()
        try:
            _W10_PROTECTED_INGRESS.finish(prepared, response)
        except Exception:
            return self._send(500, {"status": "IN_DOUBT", "execution_id": request_body["execution_id"],
                                    "claim_ref": request_body["claim_ref"], "redispatched": False,
                                    "reason": "w10_result_ledger_commit_failed"})
        return self._send(200 if response["status"] != "IN_DOUBT" else 409, response)

    def do_POST(self):
        if self.path == "/room-hop/execute":
            return self._do_protected_execute()
        origin = self.headers.get("Origin", "")
        if origin not in allowed_origins():
            return self._send(403, {"status": "BLOCKED", "error": "origin_not_allowed"})
        configured_token = request_token()
        supplied_auth = self.headers.get("Authorization", "")
        supplied_token = supplied_auth[7:] if supplied_auth.startswith("Bearer ") else ""
        if not configured_token or not hmac.compare_digest(supplied_token, configured_token):
            return self._send(401, {"status": "BLOCKED", "error": "unauthorized"}, origin=origin)
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
            return self._send(415, {"status": "BLOCKED", "error": "content_type_must_be_application_json"}, origin=origin)
        if self.path not in {"/agent/execute", "/agent/host/execute"}:
            return self._send(404, {"status": "FAIL", "error": "not_found"}, origin=origin)
        is_host_endpoint = self.path == "/agent/host/execute"
        if is_host_endpoint and not local_host_api_enabled():
            return self._send(403, {
                "status": "BLOCKED",
                "error": "local_host_api_disabled",
                "detail": "legacy host operations require explicit local-operator opt-in and are not a protected W14/Core ingress",
            }, origin=origin)
        if self.headers.get("Transfer-Encoding"):
            return self._send(400, {"status": "FAIL", "error": "transfer_encoding_not_supported"}, origin=origin)

        adapter = None
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 0:
                return self._send(400, {"status": "FAIL", "error": "invalid_content_length"}, origin=origin)
            if length > 1024 * 1024:
                return self._send(413, {"status": "BLOCKED", "error": "request_body_too_large"}, origin=origin)
            body = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError) as exc:
            return self._send(400, {"status": "FAIL", "error": f"invalid_json: {exc}"}, origin=origin)

        if not isinstance(body, dict):
            return self._send(400, {"status": "FAIL", "error": "request_body_must_be_object"}, origin=origin)

        task = ""
        actions = []
        operation = None
        arguments = {}
        if is_host_endpoint:
            operation = body.get("operation")
            arguments = body.get("arguments", {})
            from host_operations import HostOperations
            if not isinstance(operation, str) or operation not in HostOperations.ALLOWED_OPERATIONS:
                return self._send(400, {"status": "BLOCKED", "error": "host_operation_not_allowed"}, origin=origin)
            if not isinstance(arguments, dict):
                return self._send(400, {"status": "FAIL", "error": "arguments_must_be_object"}, origin=origin)
        else:
            task = body.get("task")
            if not isinstance(task, str) or not task.strip():
                return self._send(400, {"status": "FAIL", "error": "task must be a non-empty string"}, origin=origin)
            raw_actions = body.get("actions")
            if not isinstance(raw_actions, list):
                return self._send(400, {"status": "FAIL", "error": "actions must be a list"}, origin=origin)
            try:
                actions = [Action(**a) for a in raw_actions]
            except (TypeError, ActionValidationError) as exc:
                return self._send(400, {"status": "FAIL",
                                        "error": f"invalid_action: {exc}"}, origin=origin)

            invalid_verification = AgentRuntime._validate_verification(body.get("verification"))
            if invalid_verification:
                return self._send(409, {
                    "status": "BLOCKED",
                    "error": f"policy_violation[{invalid_verification['rule']}]: {invalid_verification['detail']}",
                }, origin=origin)

        if not _EXECUTION_LOCK.acquire(blocking=False):
            return self._send(409, {
                "status": "BLOCKED",
                "error": "execution_busy",
                "detail": "another workflow is active or prior process containment has not reconciled",
            }, origin=origin)

        result_payload = None
        try:
            policy = build_policy()
            work_root = policy.work_root or str(Path(__file__).resolve().parents[1])
            owner_generation = _HOST_OWNER_LEASE.generation if _HOST_OWNER_LEASE else 0
            supervisor = ProcessSupervisor(
                work_root=work_root,
                owner_generation=owner_generation,
            )
            if is_host_endpoint:
                request_payload = {
                    "mode": "host",
                    "operation": operation,
                    "arguments": arguments,
                    "policy": asdict(policy),
                    "work_id": WORK_ID,
                }
            else:
                request_payload = {
                    "mode": "browser",
                    "task": task,
                    "actions": [asdict(action) for action in actions],
                    "verification": body.get("verification"),
                    "policy": asdict(policy),
                    "work_id": WORK_ID,
                }
            # Parent deadline includes a small response/cleanup margin. The
            # child runtime still enforces its own workflow deadline.
            result_payload = supervisor.execute(
                request_payload,
                timeout_seconds=float(policy.workflow_timeout_seconds) + 5.0,
            )
        except Exception as exc:
            result_payload = {
                "status": "BLOCKED",
                "error": f"process_supervisor_error: {type(exc).__name__}: {exc}",
                "work_id": WORK_ID,
                "state_trace": ["PLANNED", "RUNNING", "VERIFYING", "BLOCKED"],
                "steps": [],
                "evidence": [],
            }
        finally:
            # The request lease is released only after ProcessSupervisor has
            # verified the OS containment empty or returned an explicit BLOCKED.
            _EXECUTION_LOCK.release()

        if result_payload is None:
            return self._send(500, {"status": "BLOCKED", "error": "execution_result_missing"}, origin=origin)
        code = 200 if result_payload.get("status") == "PASS" else 409
        return self._send(code, result_payload, origin=origin)


def serve(port: int = PORT, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    global _HOST_OWNER_LEASE
    if _HOST_OWNER_LEASE is None:
        policy = build_policy()
        work_root = policy.work_root or str(Path(__file__).resolve().parents[1])
        _HOST_OWNER_LEASE = HostOwnerLease(work_root).acquire()
    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    server = serve()
    actual_port = server.server_address[1]
    print(f"Computer Agent API listening on 127.0.0.1:{actual_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if _HOST_OWNER_LEASE is not None:
            _HOST_OWNER_LEASE.release()
            _HOST_OWNER_LEASE = None
