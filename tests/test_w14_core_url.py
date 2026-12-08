from urllib.request import Request

import pytest

from execution_host.core_url import (
    CoreURLConfigurationError,
    _RejectRedirects,
    validate_core_base_url,
)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("http://127.0.0.1:8000", "http://127.0.0.1:8000"),
        ("http://localhost:8000/", "http://localhost:8000"),
        ("https://core.internal.example:8443", "https://core.internal.example:8443"),
    ],
)
def test_core_url_accepts_loopback_http_or_https(raw, expected):
    assert validate_core_base_url(raw) == expected


@pytest.mark.parametrize(
    "raw, reason",
    [
        ("http://core.example:8000", "core_transport_must_use_https"),
        ("http://192.0.2.10:8000", "core_transport_must_use_https"),
        ("https://user:secret@core.example:8000", "core_url_invalid"),
        ("https://core.example:bad-port", "core_url_invalid"),
        ("https://core.example/path?token=x", "core_url_invalid"),
        ("https://core.example/path#fragment", "core_url_invalid"),
        ("", "core_url_invalid"),
        (" https://core.example", "core_url_invalid"),
    ],
)
def test_core_url_rejects_unsafe_destinations(raw, reason):
    with pytest.raises(CoreURLConfigurationError, match=reason):
        validate_core_base_url(raw)


def test_core_http_redirects_are_not_followed():
    handler = _RejectRedirects()
    request = Request("https://core.example/validate")
    assert handler.redirect_request(
        request,
        None,
        302,
        "Found",
        {},
        "http://attacker.example/collect",
    ) is None
