from __future__ import annotations

import json
import ipaddress
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_WORK_ID = re.compile(r"^W[0-9]+$")
_GRANT_ID = re.compile(r"^GRANT-[0-9a-f]{32}$")
_ALLOWED_OPERATIONS = frozenset({
    "list_directory",
    "read_file",
    "write_file",
    "run_pytest",
    "run_powershell_script",
    "validate_acceptance_manifest",
})


class CoreGrantDenied(PermissionError):
    pass


class CoreGrantUnavailable(RuntimeError):
    pass


def verify_core_grant(work_id: str, grant_id: str, grant_token: str) -> dict:
    """Validate a one-time Core grant online; never trust caller WorkContext JSON."""
    if (
        not isinstance(work_id, str) or not _WORK_ID.fullmatch(work_id)
        or not isinstance(grant_id, str) or not _GRANT_ID.fullmatch(grant_id)
        or not isinstance(grant_token, str) or len(grant_token) < 24
    ):
        raise CoreGrantDenied("execution_grant_invalid")

    raw_base = os.environ.get("ROOM_HOP_CORE_URL", "http://127.0.0.1:8000").strip()
    try:
        parts = urlsplit(raw_base)
        hostname = parts.hostname
        # Force parsing the port so malformed ports fail before any credential send.
        _ = parts.port
    except ValueError:
        raise CoreGrantUnavailable("core_url_invalid") from None
    if (
        parts.scheme not in {"http", "https"}
        or not hostname
        or parts.username is not None
        or parts.password is not None
        or parts.query
        or parts.fragment
    ):
        raise CoreGrantUnavailable("core_url_invalid")
    is_loopback = hostname.lower() == "localhost"
    if not is_loopback:
        try:
            is_loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            is_loopback = False
    if parts.scheme == "http" and not is_loopback:
        raise CoreGrantUnavailable("core_transport_must_use_https")
    base = raw_base.rstrip("/")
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
        "source_sha256", "expires_at",
    )
    if any(not isinstance(grant.get(key), str) or not grant[key].strip() for key in required_text):
        raise CoreGrantUnavailable("core_grant_response_incomplete")
    allowed_operations = grant.get("allowed_operations")
    if (
        not isinstance(allowed_operations, list)
        or any(not isinstance(op, str) or op not in _ALLOWED_OPERATIONS for op in allowed_operations)
        or len(allowed_operations) != len(set(allowed_operations))
    ):
        raise CoreGrantDenied("execution_grant_operation_scope_invalid")
    if (
        grant["grant_id"] != grant_id
        or grant["work_id"] != work_id
        or grant["identity"] != os.environ.get("ROOM_HOP_W14_CORE_IDENTITY", "w14-execution-host")
        or grant["purpose"] != "room_hop_execute"
        or not _SHA256.fullmatch(grant["source_sha256"])
        or not _SHA256.fullmatch(grant["policy_revision"])
        or not isinstance(grant.get("max_timeout_seconds"), int)
        or isinstance(grant.get("max_timeout_seconds"), bool)
        or not 1 <= grant["max_timeout_seconds"] <= 900
    ):
        raise CoreGrantDenied("execution_grant_scope_mismatch")
    return grant

