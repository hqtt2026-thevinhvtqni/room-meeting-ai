from __future__ import annotations

import os

import pytest

from execution_host.windows_workspace_acl import (
    WorkspaceAclError,
    build_protected_dacl_sddl,
    protect_snapshot_tree,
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


def test_acl_primitive_fails_closed_off_windows(tmp_path):
    if os.name == "nt":
        pytest.skip("Windows native API path is exercised by Windows acceptance")
    root = tmp_path / "snapshot"
    root.mkdir()
    with pytest.raises(WorkspaceAclError, match="windows_only"):
        protect_snapshot_tree(root, worker_sid="S-1-5-21-111-222-333-1001")
