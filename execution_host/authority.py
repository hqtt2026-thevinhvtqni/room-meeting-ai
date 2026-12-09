from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.request
from typing import Any, Callable
from urllib.parse import quote, urlparse

from core.execution_source_digest import workspace_source_sha256


class AuthorityError(RuntimeError):
    pass


def canonical_sha256(value: dict[str, Any]) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class CoreAuthorityClient:
    """Fail-closed HTTP client for Core Grant, Claim, lookup and Complete."""

    def __init__(self, base_url: str, *, timeout: float = 5.0,
                 transport: Callable | None = None):
        if not isinstance(base_url, str) or not base_url.startswith(("http://", "https://")):
            raise ValueError("invalid_core_authority_url")
        parsed = urlparse(base_url)
        if parsed.scheme != "https" and parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("remote_core_authority_requires_https")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.transport = transport or self._http

    @staticmethod
    def _http(method: str, url: str, headers: dict[str, str],
              body: dict[str, Any] | None, timeout: float) -> dict[str, Any]:
        data = None if body is None else json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read(4096).decode("utf-8", "replace")
            raise AuthorityError(f"core_http_{exc.code}:{detail}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise AuthorityError(f"core_unreachable:{type(exc).__name__}") from None
        try:
            value = json.loads(raw.decode("utf-8"))
        except (UnicodeError, ValueError):
            raise AuthorityError("core_invalid_json") from None
        if not isinstance(value, dict):
            raise AuthorityError("core_invalid_response")
        return value

    def _call(self, method: str, path: str, token: str,
              body: dict[str, Any] | None = None) -> dict[str, Any]:
        if not isinstance(token, str) or not token:
            raise AuthorityError("execution_grant_invalid")
        return self.transport(
            method, self.base_url + path,
            {"Authorization": "Bearer " + token, "Accept": "application/json",
             "Content-Type": "application/json"}, body, self.timeout,
        )

    def validate(self, work_id: str, grant_id: str, token: str) -> dict[str, Any]:
        return self._call("GET", f"/works/{quote(work_id, safe='')}/execution-grants/{quote(grant_id, safe='')}/validate", token)

    def claim(self, work_id: str, grant_id: str, token: str, body: dict[str, Any]) -> dict[str, Any]:
        return self._call("POST", f"/works/{quote(work_id, safe='')}/execution-grants/{quote(grant_id, safe='')}/claims", token, body)

    def get_claim(self, work_id: str, grant_id: str, execution_id: str, token: str) -> dict[str, Any]:
        return self._call("GET", f"/works/{quote(work_id, safe='')}/execution-grants/{quote(grant_id, safe='')}/claims/{quote(execution_id, safe='')}", token)

    def complete(self, work_id: str, grant_id: str, execution_id: str, token: str,
                 body: dict[str, Any]) -> dict[str, Any]:
        return self._call("POST", f"/works/{quote(work_id, safe='')}/execution-grants/{quote(grant_id, safe='')}/claims/{quote(execution_id, safe='')}/complete",
                          token, body)


class ClaimCoordinator:
    """Claim-before-dispatch. Existing claims are reconciled, never redispatched."""

    def __init__(self, core: CoreAuthorityClient, operation_registry: dict[str, tuple[str, ...]],
                 execute: Callable[[dict[str, Any], tuple[str, ...], float, str, str, str, str], dict[str, Any]]):
        self.core = core
        self.operation_registry = dict(operation_registry)
        self.execute = execute

    def run(self, request: dict[str, Any]) -> dict[str, Any]:
        required = ("work_id", "grant_id", "grant_token", "execution_id", "nonce", "operation")
        if not isinstance(request, dict) or any(
            not isinstance(request.get(k), str) or not request[k] for k in required
        ):
            raise AuthorityError("invalid_execution_envelope")
        if request.get("params", {}) != {}:
            raise AuthorityError("execution_operation_params_not_allowed")

        work_id, grant_id, token = request["work_id"], request["grant_id"], request["grant_token"]
        execution_id, nonce, operation = request["execution_id"], request["nonce"], request["operation"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", execution_id):
            raise AuthorityError("invalid_execution_id")
        if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", nonce):
            raise AuthorityError("invalid_execution_nonce")
        grant = self.core.validate(work_id, grant_id, token)
        if (grant.get("status") != "active" or grant.get("work_id") != work_id
                or grant.get("grant_id") != grant_id):
            raise AuthorityError("execution_grant_not_active")
        if grant.get("purpose") != "room_hop_execute" or grant.get("operation") != operation:
            raise AuthorityError("execution_claim_binding_mismatch")

        command = self.operation_registry.get(operation)
        if not command or not isinstance(command, (tuple, list)) or not all(isinstance(x, str) and x for x in command):
            raise AuthorityError("execution_operation_not_configured")
        timeout = grant.get("max_timeout_seconds")
        if not isinstance(timeout, int) or isinstance(timeout, bool) or not 1 <= timeout <= 3600:
            raise AuthorityError("invalid_grant_timeout")
        workspace = grant.get("execution_workspace")
        if not isinstance(workspace, str) or not workspace:
            raise AuthorityError("execution_workspace_unbound")
        try:
            source_sha = workspace_source_sha256(workspace)
        except Exception as exc:
            raise AuthorityError(f"execution_source_digest_unavailable:{type(exc).__name__}") from None
        if source_sha != grant.get("source_sha256"):
            raise AuthorityError("execution_source_digest_mismatch")

        claim_payload = {
            "schema_version": 1, "work_id": work_id, "grant_id": grant_id,
            "operation": operation, "params": {}, "execution_id": execution_id,
            "nonce": nonce, "expires_at": grant["expires_at"],
            "source_sha256": source_sha, "policy_revision": grant["policy_revision"],
        }
        request_sha = canonical_sha256(claim_payload)
        claim_body = {
            "operation": operation, "execution_id": execution_id, "nonce": nonce,
            "request_sha256": request_sha, "source_sha256": source_sha,
            "policy_revision": grant["policy_revision"], "params": {},
        }
        try:
            claim = self.core.claim(work_id, grant_id, token, claim_body)
        except AuthorityError:
            # Claim may have committed while its response was lost. Read before any retry.
            try:
                prior = self.core.get_claim(work_id, grant_id, execution_id, token)
            except AuthorityError:
                return {"status": "IN_DOUBT", "execution_id": execution_id,
                        "blocker": "claim_response_lost_claim_lookup_failed", "redispatched": False}
            if prior:
                if prior.get("state") == "COMPLETED":
                    return {"status": prior.get("exit_status", "COMPLETED"), "execution_id": execution_id,
                            "claim_ref": prior.get("claim_ref"), "reconciled": True, "redispatched": False}
                return {"status": "IN_DOUBT", "execution_id": execution_id,
                        "claim_ref": prior.get("claim_ref"), "blocker": "claim_commit_outcome_unknown",
                        "redispatched": False}
            # A same-payload retry is safe: Core's atomic Claim is idempotent for this nonce/hash.
            try:
                claim = self.core.claim(work_id, grant_id, token, claim_body)
            except AuthorityError:
                return {"status": "IN_DOUBT", "execution_id": execution_id,
                        "blocker": "claim_retry_outcome_unknown", "redispatched": False}

        if claim.get("decision") == "ALREADY_CLAIMED":
            prior = self.core.get_claim(work_id, grant_id, execution_id, token)
            if prior and prior.get("state") == "COMPLETED":
                return {"status": prior.get("exit_status", "COMPLETED"), "execution_id": execution_id,
                        "claim_ref": prior.get("claim_ref"), "reconciled": True, "redispatched": False}
            return {"status": "IN_DOUBT", "execution_id": execution_id,
                    "claim_ref": prior.get("claim_ref") if prior else claim.get("claim_ref"),
                    "blocker": "claim_exists_dispatch_outcome_unknown", "redispatched": False}
        if claim.get("decision") != "CLAIMED_NEW" or claim.get("state") != "DISPATCH_COMMITTED":
            raise AuthorityError("execution_claim_not_committed")
        claim_ref = claim.get("claim_ref")
        if not isinstance(claim_ref, str) or not claim_ref:
            raise AuthorityError("execution_claim_ref_missing")

        # Once CLAIMED_NEW is durable, this is the only dispatch attempt for this execution ID.
        try:
            result = self.execute({**grant, "grant_token": token}, tuple(command), float(timeout), execution_id,
                                  claim_ref, nonce, request_sha)
        except Exception as exc:
            return {"status": "IN_DOUBT", "execution_id": execution_id, "claim_ref": claim_ref,
                    "blocker": "dispatch_outcome_unknown:" + type(exc).__name__, "redispatched": False}
        status = result.get("status")
        if status == "IN_DOUBT":
            # W10 has durably reserved the execution but cannot confirm a
            # terminal outcome. Do not Complete it as BLOCKED and never retry.
            return {
                "status": "IN_DOUBT", "execution_id": execution_id,
                "claim_ref": claim_ref, "blocker": "w10_provider_outcome_unknown",
                "redispatched": False, "w10_result": result,
            }
        if status not in {"PASS", "FAILED", "BLOCKED", "TIMEOUT", "DENIED", "CANCELLED"}:
            status = "BLOCKED"
            result = {**result, "blocker": "invalid_execution_result_status"}
        output_refs = [x for x in (result.get("stdout_ref"), result.get("stderr_ref")) if isinstance(x, str) and x]
        evidence_refs = [x for x in (result.get("evidence_ref"),) if isinstance(x, str) and x]
        manifest = {
            "schema_version": 1, "work_id": work_id, "grant_id": grant_id,
            "execution_id": execution_id, "claim_ref": claim_ref,
            "request_sha256": request_sha, "source_sha256": source_sha,
            "policy_revision": grant["policy_revision"], "exit_status": status,
            "output_refs": output_refs, "evidence_refs": evidence_refs, "handoff_ids": [],
        }
        complete_body = {
            "claim_ref": claim_ref, "request_sha256": request_sha, "source_sha256": source_sha,
            "policy_revision": grant["policy_revision"], "result_sha256": canonical_sha256(manifest),
            "exit_status": status, "output_refs": output_refs, "evidence_refs": evidence_refs,
            "handoff_ids": [],
        }
        try:
            completed = self.core.complete(work_id, grant_id, execution_id, token, complete_body)
        except AuthorityError:
            # A lost response may follow a committed Complete. Query only; never rerun the operation.
            try:
                prior = self.core.get_claim(work_id, grant_id, execution_id, token)
            except AuthorityError:
                return {"status": "IN_DOUBT", "execution_id": execution_id, "claim_ref": claim_ref,
                        "blocker": "complete_response_lost_claim_lookup_failed", "redispatched": False,
                        "execution_result": result}
            if not prior or prior.get("state") != "COMPLETED":
                return {"status": "IN_DOUBT", "execution_id": execution_id, "claim_ref": claim_ref,
                        "blocker": "complete_outcome_unconfirmed", "redispatched": False,
                        "execution_result": result}
            completed = prior
        return {"status": status, "execution_id": execution_id, "claim_ref": claim_ref,
                "reconciled": bool(completed), "redispatched": False,
                "execution_result": result, "claim": completed}
