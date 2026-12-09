from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlparse


class W10ProviderError(RuntimeError):
    pass


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Never forward W14 service credentials to a redirect target."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class W10ProviderClient:
    MAX_RESPONSE_BYTES = 65536

    """W14-only client for the protected W10 ingress; never sends commands."""

    def __init__(self, endpoint: str | None = None, credential: str | None = None,
                 timeout: float = 60.0, transport=None):
        self.endpoint = (endpoint or os.getenv("ROOM_HOP_W10_PROVIDER_URL", "")).rstrip("/")
        self.credential = credential or os.getenv("ROOM_HOP_W10_PROVIDER_CREDENTIAL", "")
        self.timeout = float(timeout)
        parsed = urlparse(self.endpoint)
        if (parsed.scheme not in {"http", "https"} or not parsed.hostname
                or parsed.username is not None or parsed.password is not None
                or parsed.query or parsed.fragment):
            raise ValueError("w10_provider_url_not_configured")
        if parsed.scheme != "https" and parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("remote_w10_provider_requires_https")
        if not self.credential or len(self.credential) < 32:
            raise ValueError("w10_provider_credential_not_configured")
        if not 1 <= self.timeout <= 3600:
            raise ValueError("invalid_w10_provider_timeout")
        self.transport = transport or self._http

    @staticmethod
    def _http(url: str, body: bytes, credential: str, timeout: float):
        req = urllib.request.Request(
            url, data=body,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "X-ROOM-HOP-W14-CREDENTIAL": credential,
            },
            method="POST",
        )
        opener = urllib.request.build_opener(_NoRedirectHandler())
        try:
            with opener.open(req, timeout=timeout) as response:
                if response.geturl() != url:
                    raise W10ProviderError("w10_provider_response_origin_mismatch")
                payload = response.read(W10ProviderClient.MAX_RESPONSE_BYTES + 1)
                if len(payload) > W10ProviderClient.MAX_RESPONSE_BYTES:
                    raise W10ProviderError("w10_provider_response_too_large")
                return response.status, payload
        except urllib.error.HTTPError as exc:
            # Redirects arrive here because _NoRedirectHandler refuses them.
            payload = exc.read(W10ProviderClient.MAX_RESPONSE_BYTES + 1)
            if len(payload) > W10ProviderClient.MAX_RESPONSE_BYTES:
                raise W10ProviderError("w10_provider_error_response_too_large") from None
            return exc.code, payload
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise W10ProviderError("w10_provider_unreachable:" + type(exc).__name__) from None

    def execute(self, grant: dict[str, Any], execution_id: str, nonce: str,
                claim_ref: str, request_sha256: str, timeout: float) -> dict[str, Any]:
        required = ("work_id", "grant_id", "grant_token", "operation",
                    "source_sha256", "policy_revision")
        if not isinstance(grant, dict) or any(
            not isinstance(grant.get(key), str) or not grant[key] for key in required
        ):
            raise W10ProviderError("core_grant_binding_incomplete")
        if not all(isinstance(value, str) and value for value in
                   (execution_id, nonce, claim_ref, request_sha256)):
            raise W10ProviderError("w10_claim_envelope_incomplete")
        body = {
            "schema_version": 1,
            "work_id": grant["work_id"],
            "grant_id": grant["grant_id"],
            "grant_token": grant["grant_token"],
            "execution_id": execution_id,
            "nonce": nonce,
            "claim_ref": claim_ref,
            "request_sha256": request_sha256,
            "source_sha256": grant["source_sha256"],
            "policy_revision": grant["policy_revision"],
            "operation": grant["operation"],
            "timeout_seconds": int(min(float(timeout), float(grant["max_timeout_seconds"]))),
        }
        raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        try:
            code, payload = self.transport(
                self.endpoint + "/room-hop/execute", raw, self.credential,
                min(self.timeout, max(1.0, float(timeout) + 5.0)),
            )
            data = json.loads(payload.decode("utf-8"))
        except W10ProviderError:
            raise
        except (ValueError, UnicodeError, TypeError) as exc:
            raise W10ProviderError("w10_provider_invalid_response:" + type(exc).__name__) from None
        if not isinstance(data, dict):
            raise W10ProviderError("w10_provider_invalid_response_shape")
        if code < 200 or code >= 300:
            if data.get("status") == "IN_DOUBT":
                return data
            raise W10ProviderError("w10_provider_rejected:" + str(data.get("reason", code)))
        if data.get("execution_id") != execution_id:
            raise W10ProviderError("w10_provider_execution_id_mismatch")
        status = data.get("status")
        if status not in {"PASS", "FAILED", "BLOCKED", "TIMEOUT", "DENIED", "CANCELLED", "IN_DOUBT"}:
            raise W10ProviderError("w10_provider_invalid_result_status")
        return data
