from __future__ import annotations

import hashlib
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_WORK_ID = re.compile(r"^W[0-9]+$")
_GRANT_ID = re.compile(r"^GRANT-[0-9a-f]{32}$")


class CoreGrantDenied(PermissionError):
    pass


class CoreGrantUnavailable(RuntimeError):
    pass


def verify_core_grant(work_id: str, grant_id: str, grant_token: str, operation: str) -> dict:
    """Validate a one-time Core grant online; never trust caller WorkContext JSON."""
    if (
        not isinstance(work_id, str) or not _WORK_ID.fullmatch(work_id)
        or not isinstance(grant_id, str) or not _GRANT_ID.fullmatch(grant_id)
        or not isinstance(grant_token, str) or len(grant_token) < 24
        or operation != "browser.observe.blank.v1"
    ):
        raise CoreGrantDenied("execution_grant_invalid")

    base = os.environ.get("ROOM_HOP_CORE_URL", "http://127.0.0.1:8000").rstrip("/")
    url = (
        f"{base}/works/{quote(work_id, safe='')}/execution-grants/"
        f"{quote(grant_id, safe='')}/validate"
    )
    request = Request(
        url,
        headers={
            "Authorization": f"Bearer {grant_token}",
            "Accept": "application/json",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=3.0) as response:
            if response.status != 200:
                raise CoreGrantDenied("execution_grant_invalid")
            raw = response.read(65537)
            if len(raw) > 65536:
                raise CoreGrantUnavailable("core_grant_response_too_large")
    except HTTPError as exc:
        if exc.code in (400, 401, 403, 404):
            raise CoreGrantDenied("execution_grant_invalid") from None
        raise CoreGrantUnavailable("core_authority_unavailable") from None
    except (URLError, TimeoutError, OSError) as exc:
        raise CoreGrantUnavailable("core_authority_unavailable") from None

    try:
        grant = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise CoreGrantUnavailable("core_grant_response_invalid") from None
    if not isinstance(grant, dict):
        raise CoreGrantUnavailable("core_grant_response_invalid")

    required_text = (
        "grant_id", "work_id", "work_name", "workspace_root",
        "execution_workspace", "evidence_root", "identity", "purpose", "policy_revision",
        "source_sha256", "expires_at", "operation",
    )
    if any(not isinstance(grant.get(key), str) or not grant[key].strip() for key in required_text):
        raise CoreGrantUnavailable("core_grant_response_incomplete")
    if (
        grant["grant_id"] != grant_id
        or grant["work_id"] != work_id
        or grant["identity"] != os.environ.get("ROOM_HOP_W14_CORE_IDENTITY", "w14-execution-host")
        or grant["purpose"] != "room_hop_execute"
        or grant["operation"] != operation
        or not isinstance(grant.get("allowed_operations"), list)
        or operation not in grant["allowed_operations"]
        or not _SHA256.fullmatch(grant["source_sha256"])
        or not _SHA256.fullmatch(grant["policy_revision"])
        or not isinstance(grant.get("max_timeout_seconds"), int)
        or isinstance(grant.get("max_timeout_seconds"), bool)
        or not 1 <= grant["max_timeout_seconds"] <= 900
    ):
        raise CoreGrantDenied("execution_grant_scope_mismatch")
    return grant



def claim_request_fingerprint(
    *, work_id: str, grant_id: str, operation: str, execution_id: str,
    nonce: str, expires_at: str, source_sha256: str, policy_revision: str,
) -> str:
    payload = {
        "schema_version": 1,
        "work_id": work_id,
        "grant_id": grant_id,
        "operation": operation,
        "params": {},
        "execution_id": execution_id,
        "nonce": nonce,
        "expires_at": expires_at,
        "source_sha256": source_sha256,
        "policy_revision": policy_revision,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def claim_core_execution(
    *, work_id: str, grant_id: str, grant_token: str, operation: str,
    execution_id: str, nonce: str, request_sha256: str,
    source_sha256: str, policy_revision: str,
) -> dict:
    """Create one Core atomic claim; caller must dispatch only on CLAIMED_NEW."""
    if not _SHA256.fullmatch(request_sha256) or not _SHA256.fullmatch(source_sha256) or not _SHA256.fullmatch(policy_revision):
        raise CoreGrantDenied("execution_claim_binding_invalid")
    base = os.environ.get("ROOM_HOP_CORE_URL", "http://127.0.0.1:8000").rstrip("/")
    url = (
        f"{base}/works/{quote(work_id, safe='')}/execution-grants/"
        f"{quote(grant_id, safe='')}/claims"
    )
    body = json.dumps({
        "operation": operation,
        "execution_id": execution_id,
        "nonce": nonce,
        "request_sha256": request_sha256,
        "source_sha256": source_sha256,
        "policy_revision": policy_revision,
        "params": {},
    }, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    req = Request(
        url, data=body,
        headers={
            "Authorization": f"Bearer {grant_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(req, timeout=3.0) as response:
            raw = response.read(65537)
            if len(raw) > 65536:
                raise CoreGrantUnavailable("core_claim_response_too_large")
            if response.status != 200:
                raise CoreGrantDenied("execution_claim_denied")
    except HTTPError as exc:
        if exc.code in (400, 401, 403, 404, 409):
            raise CoreGrantDenied("execution_claim_denied") from None
        raise CoreGrantUnavailable("core_claim_outcome_unknown") from None
    except (URLError, TimeoutError, OSError):
        raise CoreGrantUnavailable("core_claim_outcome_unknown") from None
    try:
        result = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise CoreGrantUnavailable("core_claim_response_invalid") from None
    if (
        not isinstance(result, dict)
        or result.get("decision") not in {"CLAIMED_NEW", "ALREADY_CLAIMED"}
        or not isinstance(result.get("claim_ref"), str)
        or not result["claim_ref"]
    ):
        raise CoreGrantUnavailable("core_claim_response_invalid")
    return result
