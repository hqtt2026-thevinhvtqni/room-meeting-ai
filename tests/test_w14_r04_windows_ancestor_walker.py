from __future__ import annotations

import os
import ctypes
from ctypes import wintypes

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


def test_ancestor_chain_retains_handles_until_reverse_order_close(monkeypatch):
    from execution_host import windows_ancestor_walker as walker

    closed = []
    class FakeKernel:
        def CloseHandle(self, handle):
            closed.append(handle)
            return 1

    monkeypatch.setattr(walker, "_native", lambda: (None, FakeKernel()))
    chain = walker.TrustedAncestorChain([11, 22, 33], [])
    assert chain.leaf_handle == 33
    assert closed == []
    chain.close()
    assert closed == [33, 22, 11]
    with pytest.raises(AncestorWalkError, match="ancestor_chain_closed"):
        _ = chain.leaf_handle
    chain.close()
    assert closed == [33, 22, 11]


def test_relative_open_uses_supplied_parent_handle_and_no_reparse_flags(monkeypatch):
    from execution_host import windows_ancestor_walker as walker

    captured = {}
    class FakeFunction:
        def __init__(self, callback):
            self.callback = callback
        def __call__(self, *args):
            return self.callback(*args)

    class FakeNtdll:
        pass

    ntdll = FakeNtdll()
    def nt_create_file(out_handle, desired_access, object_attributes, io_status,
                       allocation_size, file_attributes, share_access,
                       disposition, options, ea_buffer, ea_length):
        attrs = ctypes.cast(
            object_attributes, ctypes.POINTER(walker._OBJECT_ATTRIBUTES)
        ).contents
        captured["root"] = attrs.RootDirectory
        captured["name"] = attrs.ObjectName.contents.Buffer
        captured["attributes"] = attrs.Attributes
        captured["options"] = options
        ctypes.cast(out_handle, ctypes.POINTER(wintypes.HANDLE))[0] = wintypes.HANDLE(555)
        return 0

    ntdll.NtCreateFile = FakeFunction(nt_create_file)
    ntdll.RtlNtStatusToDosError = FakeFunction(lambda status: 0)
    monkeypatch.setattr(walker, "_native", lambda: (ntdll, None))
    child = walker._open_child_relative(0x1234, "child")
    assert child.value == 555
    assert captured["root"] == 0x1234
    assert captured["name"] == "child"
    assert captured["attributes"] & walker._OBJ_DONT_REPARSE
    assert captured["options"] & walker._FILE_OPEN_REPARSE_POINT


def test_directory_identity_rejects_reparse_point(monkeypatch):
    from execution_host import windows_ancestor_walker as walker

    class FakeKernel:
        def GetFileInformationByHandleEx(self, handle, info_class, output, size):
            if info_class == walker._FILE_ATTRIBUTE_TAG_INFO_CLASS:
                info = ctypes.cast(
                    output, ctypes.POINTER(walker._FILE_ATTRIBUTE_TAG_INFO)
                ).contents
                info.FileAttributes = walker._FILE_ATTRIBUTE_DIRECTORY | walker._FILE_ATTRIBUTE_REPARSE_POINT
                return 1
            raise AssertionError("file identity must not be queried for reparse points")

    monkeypatch.setattr(walker, "_native", lambda: (None, FakeKernel()))
    with pytest.raises(AncestorWalkError, match="ancestor_is_reparse_point"):
        walker._verify_directory_identity(123)


def test_directory_identity_rejects_volume_change(monkeypatch):
    from execution_host import windows_ancestor_walker as walker

    class FakeKernel:
        def GetFileInformationByHandleEx(self, handle, info_class, output, size):
            if info_class == walker._FILE_ATTRIBUTE_TAG_INFO_CLASS:
                info = ctypes.cast(
                    output, ctypes.POINTER(walker._FILE_ATTRIBUTE_TAG_INFO)
                ).contents
                info.FileAttributes = walker._FILE_ATTRIBUTE_DIRECTORY
                return 1
            identity = ctypes.cast(output, ctypes.POINTER(walker._FILE_ID_INFO)).contents
            identity.VolumeSerialNumber = 999
            for i in range(16):
                identity.FileId[i] = i + 1
            return 1

    monkeypatch.setattr(walker, "_native", lambda: (None, FakeKernel()))
    with pytest.raises(AncestorWalkError, match="ancestor_volume_changed"):
        walker._verify_directory_identity(123, expected_volume=100)
