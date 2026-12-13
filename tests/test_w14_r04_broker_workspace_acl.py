from __future__ import annotations

import os

import pytest

from execution_host.r04_broker_workspace_acl import (
    BrokerWorkspaceAclError,
    build_native_broker_namespace_dacl_sddl,
    build_native_broker_output_dacl_sddl,
    build_native_broker_parent_dacl_sddl,
    build_native_broker_snapshot_dacl_sddl,
    validate_broker_service_sid,
    validate_worker_appcontainer_sid,
)


BROKER_SID = "S-1-5-80-1111111111-2222222222-3333333333-4444444444-5555555555"
WORKER_SID = "S-1-15-2-1-2-3-4-5-6-7"


def test_broker_service_and_appcontainer_sid_profiles_are_strict():
    assert validate_broker_service_sid(BROKER_SID) == BROKER_SID
    assert validate_worker_appcontainer_sid(WORKER_SID) == WORKER_SID
    with pytest.raises(BrokerWorkspaceAclError, match="broker_service_sid_invalid"):
        validate_broker_service_sid("S-1-5-21-1-2-3-1001")
    with pytest.raises(BrokerWorkspaceAclError, match="worker_appcontainer_sid_invalid"):
        validate_worker_appcontainer_sid("S-1-5-80-1-2-3-4-5")


def test_parent_acl_is_system_owned_and_grants_only_broker_management():
    sddl = build_native_broker_parent_dacl_sddl(BROKER_SID)
    assert sddl == (
        f"O:SYD:P(A;OICI;FA;;;SY)(A;OICI;GA;;;{BROKER_SID})"
        "(A;OICI;RC;;;OW)"
    )
    assert "LS)" not in sddl
    assert WORKER_SID not in sddl


def test_namespace_acl_gives_worker_traverse_only():
    sddl = build_native_broker_namespace_dacl_sddl(BROKER_SID, WORKER_SID)
    assert sddl == (
        f"O:LSD:P(A;OICI;FA;;;SY)(A;OICI;GA;;;{BROKER_SID})"
        f"(A;OICI;GX;;;{WORKER_SID})(A;OICI;RC;;;OW)"
    )


def test_snapshot_and_output_acl_have_distinct_worker_rights():
    snapshot = build_native_broker_snapshot_dacl_sddl(BROKER_SID, WORKER_SID)
    output = build_native_broker_output_dacl_sddl(BROKER_SID, WORKER_SID)
    assert f"(A;OICI;GRGX;;;{WORKER_SID})" in snapshot
    assert f"(A;OICI;GRGWGX;;;{WORKER_SID})" in output
    assert "O:LSD:P" in snapshot and "O:LSD:P" in output
    assert "(A;OICI;RC;;;OW)" in snapshot
    assert "(A;OICI;RC;;;OW)" in output


@pytest.mark.skipif(os.name != "nt", reason="Windows SDDL parser only")
def test_all_broker_acl_profiles_parse_with_windows_security_descriptor_api():
    import ctypes
    from ctypes import wintypes

    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(wintypes.DWORD),
    ]
    advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = wintypes.BOOL
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p

    descriptors = [
        build_native_broker_parent_dacl_sddl(BROKER_SID),
        build_native_broker_namespace_dacl_sddl(BROKER_SID, WORKER_SID),
        build_native_broker_snapshot_dacl_sddl(BROKER_SID, WORKER_SID),
        build_native_broker_output_dacl_sddl(BROKER_SID, WORKER_SID),
    ]
    for sddl in descriptors:
        descriptor = ctypes.c_void_p()
        assert advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            sddl, 1, ctypes.byref(descriptor), None
        ), f"SDDL parse failed: {sddl}; winerror={ctypes.get_last_error()}"
        kernel.LocalFree(descriptor)
