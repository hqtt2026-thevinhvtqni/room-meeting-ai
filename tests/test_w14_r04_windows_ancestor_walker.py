from __future__ import annotations

import os

import pytest

from execution_host.windows_ancestor_walker import (
    AncestorWalkError,
    open_trusted_ancestor_chain,
    parse_broker_root_path,
)


@pytest.mark.parametrize(
    ("path", "expected_root", "expected_parts"),
    [
        (r"D:\ROOM-HOP-BROKER\snapshots", "\\\\?\\D:\\", ("ROOM-HOP-BROKER", "snapshots")),
        (r"c:\ProgramData\RoomHop", "\\\\?\\C:\\", ("ProgramData", "RoomHop")),
    ],
)
def test_parses_fixed_local_drive_root_without_normalization(path, expected_root, expected_parts):
    assert parse_broker_root_path(path) == (expected_root, expected_parts)


@pytest.mark.parametrize(
    "path",
    [
        "", "relative\\path", r"\\server\share\broker",
        r"\\?\D:\broker", r"\??\D:\broker",
        r"D:\broker\..\escape", r"D:\broker\\child",
        r"D:\broker\name:stream", r"D:\broker\NUL",
        r"D:\broker\trailing.", r"D:\broker\trailing ",
    ],
)
def test_rejects_noncanonical_or_ambiguous_root_paths(path):
    with pytest.raises(AncestorWalkError):
        parse_broker_root_path(path)


def test_open_requires_distinct_token_handles_before_native_calls(monkeypatch):
    monkeypatch.setattr("execution_host.windows_ancestor_walker.os.name", "nt")
    with pytest.raises(AncestorWalkError, match="distinct_w14_and_worker_token_handles_required"):
        open_trusted_ancestor_chain(
            r"D:\ROOM-HOP-BROKER",
            w14_impersonation_token_handle=0,
            worker_impersonation_token_handle=0,
            worker_sid="S-1-5-21-111-222-333-1001",
        )


def test_open_fails_closed_off_windows():
    if os.name == "nt":
        pytest.skip("Non-Windows behavior is covered on Ubuntu")
    with pytest.raises(AncestorWalkError, match="windows_only"):
        open_trusted_ancestor_chain(
            r"D:\ROOM-HOP-BROKER",
            w14_impersonation_token_handle=1,
            worker_impersonation_token_handle=2,
            worker_sid="S-1-5-21-111-222-333-1001",
        )
