from __future__ import annotations

import os
import ctypes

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


def test_rejects_primary_token_for_access_check():
    from execution_host.windows_ancestor_walker import _require_impersonation_token

    class FakeAdvapi:
        def GetTokenInformation(self, token, info_class, output, output_size, needed):
            if info_class == 8:
                ctypes.cast(output, ctypes.POINTER(ctypes.c_uint32))[0] = 1
                return 1
            raise AssertionError("impersonation level must not be queried for primary token")

    import ctypes
    with pytest.raises(AncestorWalkError, match="must_be_impersonation_token"):
        _require_impersonation_token(FakeAdvapi(), 123)


@pytest.mark.parametrize("level", [0, 1])
def test_rejects_impersonation_token_below_security_impersonation(level):
    import ctypes
    from execution_host.windows_ancestor_walker import _require_impersonation_token

    class FakeAdvapi:
        def GetTokenInformation(self, token, info_class, output, output_size, needed):
            ctypes.cast(output, ctypes.POINTER(ctypes.c_uint32))[0] = (
                2 if info_class == 8 else level
            )
            return 1

    with pytest.raises(AncestorWalkError, match="impersonation_level_insufficient"):
        _require_impersonation_token(FakeAdvapi(), 123)


def test_accepts_security_impersonation_token():
    import ctypes
    from execution_host.windows_ancestor_walker import _require_impersonation_token

    class FakeAdvapi:
        def GetTokenInformation(self, token, info_class, output, output_size, needed):
            ctypes.cast(output, ctypes.POINTER(ctypes.c_uint32))[0] = (
                2 if info_class == 8 else 2
            )
            return 1

    assert _require_impersonation_token(FakeAdvapi(), 123) is None


def test_effective_access_uses_handle_configured_security_api_and_checks_both_tokens(monkeypatch):
    from execution_host import windows_ancestor_walker as walker

    class FakeFunction:
        def __init__(self, callback):
            self.callback = callback

        def __call__(self, *args):
            return self.callback(*args)

    access_calls = []
    class FakeAdvapi:
        pass

    advapi = FakeAdvapi()

    def get_security_info(handle, object_type, info, owner, group, dacl, sacl, descriptor):
        ctypes.cast(dacl, ctypes.POINTER(ctypes.c_void_p))[0] = ctypes.c_void_p(0x100)
        ctypes.cast(descriptor, ctypes.POINTER(ctypes.c_void_p))[0] = ctypes.c_void_p(0x200)
        return 0

    def get_token_information(token, info_class, output, output_size, needed):
        value = 2
        ctypes.cast(output, ctypes.POINTER(ctypes.c_uint32))[0] = value
        return 1

    def access_check(descriptor, token, desired, mapping, privileges, privilege_length, granted, status):
        access_calls.append((token, desired))
        ctypes.cast(status, ctypes.POINTER(ctypes.c_int))[0] = 0
        return 1

    advapi.GetSecurityInfo = FakeFunction(get_security_info)
    advapi.GetTokenInformation = FakeFunction(get_token_information)
    advapi.AccessCheck = FakeFunction(access_check)

    class FakeKernel:
        def LocalFree(self, pointer):
            return None

    from execution_host import windows_workspace_acl as acl

    monkeypatch.setattr(
        acl,
        "_configure_namespace_apis",
        lambda: (FakeKernel(), advapi),
    )
    walker._verify_no_write_access(123, (111, 222), "broker-parent")
    assert len(access_calls) == len(walker._FORBIDDEN_DIRECTORY_RIGHTS) * 2
    assert {token for token, _ in access_calls} == {111, 222}
    assert {right for _, right in access_calls} == set(walker._FORBIDDEN_DIRECTORY_RIGHTS)
