from __future__ import annotations

import ipaddress
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from typing import Any


class CoreURLConfigurationError(ValueError):
    pass


def validate_core_base_url(raw_base: str) -> str:
    """Validate Core destination before any service credential or grant token is sent."""
    if not isinstance(raw_base, str) or not raw_base or raw_base != raw_base.strip():
        raise CoreURLConfigurationError("core_url_invalid")
    try:
        parts = urlsplit(raw_base)
        hostname = parts.hostname
        _ = parts.port
    except ValueError:
        raise CoreURLConfigurationError("core_url_invalid") from None
    if (
        parts.scheme.lower() not in {"http", "https"}
        or not hostname
        or parts.username is not None
        or parts.password is not None
        or parts.query
        or parts.fragment
    ):
        raise CoreURLConfigurationError("core_url_invalid")
    is_loopback = hostname.lower() == "localhost"
    if not is_loopback:
        try:
            is_loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            is_loopback = False
    if parts.scheme.lower() == "http" and not is_loopback:
        raise CoreURLConfigurationError("core_transport_must_use_https")
    return raw_base.rstrip("/")


class _RejectRedirects(HTTPRedirectHandler):
    def redirect_request(
        self,
        req: Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> None:
        # Core credentials and grant tokens must never follow an untrusted redirect.
        return None


def open_core_url(req: Request, timeout: float):
    """Open a prevalidated Core request without following HTTP redirects."""
    return build_opener(_RejectRedirects()).open(req, timeout=timeout)
