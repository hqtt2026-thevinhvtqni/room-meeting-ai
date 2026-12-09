from __future__ import annotations

import os

import pytest

from execution_host.windows_workspace_acl import (
    WorkspaceAclError,
    build_protected_dacl_sddl,
    build_broker_namespace_dacl_sddl,
    build_output_root_dacl_sddl,
    protect_snapshot_tree,
    _expected_ace_inheritance_flags,
    validate_broker_child_name,
    create_broker_directory,
)


def test_builds_protected_system_owned_directory_dacl():
    assert build_protected_dacl_sddl(
        "S-1-5-21-111-222-333-1001", is_directory=True
    ) == (
        "O:SYD:P"
        "(A;OICI;FA;;;SY)"
        "(A;OICI;GRGX;;;S-1-5-21-111-222-333-1001)"
    )


def test_builds_non_inheriting_file_dacl():
    assert build_protected_dacl_sddl(
        "S-1-5-21-111-222-333-1001", is_directory=False
    ) == (
        "O:SYD:P"
        "(A;;FA;;;SY)"
        "(A;;GRGX;;;S-1-5-21-111-222-333-1001)"
    )


@pytest.mark.parametrize(
    "worker_sid",
    [
        "",
        "SYSTEM",
        "S-1-5-18",
        "S-1-5-32-544",
        "S-1-5-21-1-2-3-1001;D:(A;;FA;;;WD)",
        "S-1-5-21-not-a-sid",
    ],
)
def test_rejects_invalid_or_privileged_worker_sid(worker_sid):
    with pytest.raises(WorkspaceAclError):
        build_protected_dacl_sddl(worker_sid, is_directory=True)



def test_broker_namespace_dacl_is_system_only_with_worker_traverse():
    assert build_broker_namespace_dacl_sddl(
        "S-1-5-21-111-222-333-1001"
    ) == (
        "O:SYD:P"
        "(A;;FA;;;SY)"
        "(A;;GX;;;S-1-5-21-111-222-333-1001)"
    )


def test_output_root_dacl_is_separate_and_excludes_delete_acl_owner():
    assert build_output_root_dacl_sddl(
        "S-1-5-21-111-222-333-1001"
    ) == (
        "O:SYD:P"
        "(A;OICI;FA;;;SY)"
        "(A;OICI;GRGWGX;;;S-1-5-21-111-222-333-1001)"
    )

@pytest.mark.parametrize(
    "child_name",
    [
        "", ".", "..", "../escape", "nested/child", r"..\\escape",
        "C:escape", "name:", "trailing.", "trailing ", "name\\x00",
        "a" * 65,
    ],
)
def test_rejects_non_component_or_ambiguous_broker_child_names(child_name):
    with pytest.raises(WorkspaceAclError, match="broker_child_name_invalid"):
        validate_broker_child_name(child_name)


@pytest.mark.parametrize("child_name", ["snapshot-001", "output_cache", "lease.v1"])
def test_accepts_single_safe_broker_child_component(child_name):
    assert validate_broker_child_name(child_name) == child_name


def test_directory_provisioning_fails_closed_without_local_system(tmp_path):
    from execution_host.windows_workspace_acl import _current_user_is_system

    parent = tmp_path / "parent"
    parent.mkdir()
    if os.name == "nt":
        if _current_user_is_system():
            pytest.skip("LocalSystem runner requires dedicated Win10 acceptance")
        expected_reason = "broker_must_run_as_local_system"
    else:
        expected_reason = "windows_only"
    with pytest.raises(WorkspaceAclError, match=expected_reason):
        create_broker_directory(
            parent,
            "snapshot-001",
            worker_sid="S-1-5-21-111-222-333-1001",
        )
    assert list(parent.iterdir()) == []


@pytest.mark.parametrize(
    ("is_directory", "expected_flags"),
    [(True, 0x03), (False, 0)],
)
def test_acl_readback_flags_match_generated_sddl(is_directory, expected_flags):
    # OICI applies to the directory itself and propagates to descendants.
    # File ACEs do not inherit. Neither profile uses INHERIT_ONLY.
    assert _expected_ace_inheritance_flags(is_directory=is_directory) == expected_flags


def test_acl_primitive_fails_closed_off_windows(tmp_path):
    if os.name == "nt":
        pytest.skip("Windows native API path is Windows-only")
    root = tmp_path / "snapshot"
    root.mkdir()
    with pytest.raises(WorkspaceAclError, match="windows_only"):
        protect_snapshot_tree(root, worker_sid="S-1-5-21-111-222-333-1001")



@pytest.mark.skipif(os.name != "nt", reason="Windows security descriptor parser required")
@pytest.mark.parametrize("is_directory", [True, False])
def test_windows_native_sddl_parser_accepts_generated_descriptor(is_directory):
    import ctypes

    from execution_host.windows_workspace_acl import _advapi, _kernel

    advapi = _advapi()
    kernel = _kernel()
    descriptor = ctypes.c_void_p()
    sddl = build_protected_dacl_sddl(
        "S-1-5-21-111-222-333-1001", is_directory=is_directory
    )
    assert advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
        sddl, 1, ctypes.byref(descriptor), None
    )
    assert descriptor.value
    kernel.LocalFree(descriptor)


@pytest.mark.skipif(os.name != "nt", reason="Windows security descriptor parser required")
@pytest.mark.parametrize(
    "builder",
    [build_broker_namespace_dacl_sddl, build_output_root_dacl_sddl],
)
def test_windows_native_sddl_parser_accepts_namespace_and_output_profiles(builder):
    import ctypes

    from execution_host.windows_workspace_acl import _advapi, _kernel

    advapi = _advapi()
    kernel = _kernel()
    descriptor = ctypes.c_void_p()
    sddl = builder("S-1-5-21-111-222-333-1001")
    assert advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
        sddl, 1, ctypes.byref(descriptor), None
    )
    assert descriptor.value
    kernel.LocalFree(descriptor)


@pytest.mark.skipif(os.name != "nt", reason="Windows token APIs required")
def test_windows_acl_primitive_fails_closed_for_non_system_caller():
    from execution_host.windows_workspace_acl import _current_user_is_system

    if _current_user_is_system():
        pytest.skip("SYSTEM runner requires dedicated Win10 acceptance")
    with pytest.raises(WorkspaceAclError, match="broker_must_run_as_local_system"):
        protect_snapshot_tree(
            os.path.abspath("nonexistent-r04-snapshot"),
            worker_sid="S-1-5-21-111-222-333-1001",
        )
