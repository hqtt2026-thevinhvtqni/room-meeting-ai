from __future__ import annotations

import ctypes
import os
import tempfile
import threading
from ctypes import wintypes
from pathlib import Path

import pytest

from execution_host.windows_ancestor_walker import (
    AncestorWalkError,
    open_trusted_ancestor_chain,
)
from execution_host.windows_workspace_acl import (
    _advapi,
    _current_user_is_system,
    _kernel,
    _verify_handle_profile,
    build_broker_namespace_dacl_sddl,
)


_SYSTEM_REQUIRED = "native_ancestor_acceptance_requires_local_system"
_WORKER_SID = "S-1-5-21-700000000-700000000-700000000-17001"
_W14_RESTRICTING_SID = "S-1-5-21-700000000-700000000-700000000-17002"
_TOKEN_QUERY = 0x0008
_TOKEN_DUPLICATE = 0x0002
_TOKEN_IMPERSONATE = 0x0004
_TOKEN_PRIMARY = 1
_TOKEN_IMPERSONATION = 2
_SECURITY_IMPERSONATION = 2
_DISABLE_MAX_PRIVILEGE = 0x1
_WRITE_RESTRICTED = 0x8
_DACL_SECURITY_INFORMATION = 0x4
_PROTECTED_DACL_SECURITY_INFORMATION = 0x80000000
_SE_FILE_OBJECT = 1
_ERROR_SHARING_VIOLATION = 32


class _SID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", wintypes.DWORD)]


class _SECURITY_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("nLength", wintypes.DWORD),
        ("lpSecurityDescriptor", ctypes.c_void_p),
        ("bInheritHandle", wintypes.BOOL),
    ]


def _require_local_system():
    if os.name != "nt":
        pytest.skip("Windows native acceptance only")
    # A failed identity query is a test failure, not evidence that the runner
    # is merely non-SYSTEM. Only a positively identified non-SYSTEM token skips.
    if not _current_user_is_system():
        pytest.skip(_SYSTEM_REQUIRED)


def _create_restricted_impersonation_pair(worker_sid: str):
    """Create distinct W14 and worker write-restricted impersonation tokens.

    Both test tokens originate from LocalSystem, but each has a different
    restricting SID. The W14 SID is intentionally absent from the broker
    namespace DACL; the worker SID has traverse-only access. This is a native
    AccessCheck fixture, not the production identity provisioning design.
    """
    advapi = _advapi()
    kernel = _kernel()
    advapi.CreateRestrictedToken.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD,
        ctypes.POINTER(_SID_AND_ATTRIBUTES), wintypes.DWORD,
        ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(_SID_AND_ATTRIBUTES), ctypes.POINTER(wintypes.HANDLE),
    ]
    advapi.CreateRestrictedToken.restype = wintypes.BOOL
    advapi.DuplicateTokenEx.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p,
        wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE),
    ]
    advapi.DuplicateTokenEx.restype = wintypes.BOOL

    process_token = wintypes.HANDLE()
    if not advapi.OpenProcessToken(
        kernel.GetCurrentProcess(),
        _TOKEN_QUERY | _TOKEN_DUPLICATE,
        ctypes.byref(process_token),
    ):
        raise OSError(ctypes.get_last_error(), "OpenProcessToken failed")

    tokens = []
    try:
        for restricting_sid in (_W14_RESTRICTING_SID, worker_sid):
            sid = ctypes.c_void_p()
            restricted_primary = wintypes.HANDLE()
            try:
                if not advapi.ConvertStringSidToSidW(
                    restricting_sid, ctypes.byref(sid)
                ):
                    raise OSError(
                        ctypes.get_last_error(), "ConvertStringSidToSidW failed"
                    )
                restricted_entry = _SID_AND_ATTRIBUTES(sid, 0)
                if not advapi.CreateRestrictedToken(
                    process_token,
                    _DISABLE_MAX_PRIVILEGE | _WRITE_RESTRICTED,
                    0, None, 0, None, 1,
                    ctypes.byref(restricted_entry),
                    ctypes.byref(restricted_primary),
                ):
                    raise OSError(
                        ctypes.get_last_error(), "CreateRestrictedToken failed"
                    )

                token = wintypes.HANDLE()
                if not advapi.DuplicateTokenEx(
                    restricted_primary,
                    _TOKEN_QUERY | _TOKEN_DUPLICATE | _TOKEN_IMPERSONATE,
                    None,
                    _SECURITY_IMPERSONATION,
                    _TOKEN_IMPERSONATION,
                    ctypes.byref(token),
                ):
                    raise OSError(
                        ctypes.get_last_error(), "DuplicateTokenEx failed"
                    )
                tokens.append(token)
            finally:
                if restricted_primary:
                    kernel.CloseHandle(restricted_primary)
                if sid:
                    kernel.LocalFree(sid)
        return tuple(tokens)
    except Exception:
        for token in tokens:
            kernel.CloseHandle(token)
        raise
    finally:
        kernel.CloseHandle(process_token)

def _apply_broker_namespace_acl(path: Path, worker_sid: str):
    advapi = _advapi()
    kernel = _kernel()
    descriptor = ctypes.c_void_p()
    if not advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
        build_broker_namespace_dacl_sddl(worker_sid),
        1,
        ctypes.byref(descriptor),
        None,
    ):
        raise OSError(ctypes.get_last_error(), "SDDL conversion failed")
    try:
        dacl = ctypes.c_void_p()
        if not advapi.GetSecurityDescriptorDacl(
            descriptor, None, ctypes.byref(dacl), None
        ):
            raise OSError(ctypes.get_last_error(), "GetSecurityDescriptorDacl failed")
        result = advapi.SetNamedSecurityInfoW(
            str(path),
            _SE_FILE_OBJECT,
            _DACL_SECURITY_INFORMATION | _PROTECTED_DACL_SECURITY_INFORMATION,
            None,
            None,
            dacl,
            None,
        )
        if result:
            raise OSError(result, "SetNamedSecurityInfoW failed")
    finally:
        kernel.LocalFree(descriptor)


def _make_native_fixture():
    base = Path(tempfile.mkdtemp(prefix="r04-ancestor-native-"))
    outer = base / "outer"
    leaf = outer / "broker"
    outer.mkdir()
    leaf.mkdir()
    _apply_broker_namespace_acl(leaf, _WORKER_SID)
    handle = _open_plain_directory_handle(leaf)
    try:
        _verify_handle_profile(
            handle,
            build_broker_namespace_dacl_sddl(_WORKER_SID),
        )
    finally:
        _kernel().CloseHandle(handle)
    return base, outer, leaf


def _open_plain_directory_handle(path: Path):
    kernel = _kernel()
    kernel.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
        ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    kernel.CreateFileW.restype = wintypes.HANDLE
    handle = kernel.CreateFileW(
        str(path),
        0x00020000 | 0x0080 | 0x0001 | 0x0020,
        0x1 | 0x2,
        None,
        3,
        0x02000000 | 0x00200000,
        None,
    )
    if handle == wintypes.HANDLE(-1).value:
        raise OSError(ctypes.get_last_error(), "CreateFileW directory open failed")
    return handle


def _close_pair(tokens):
    kernel = _kernel()
    for token in tokens:
        if token:
            kernel.CloseHandle(token)




def test_local_system_guard_does_not_hide_identity_api_failure(monkeypatch):
    import sys
    monkeypatch.setattr(os, "name", "nt")

    def broken_identity_probe():
        raise OSError("identity_api_failure")

    monkeypatch.setattr(sys.modules[__name__], "_current_user_is_system", broken_identity_probe)
    with pytest.raises(OSError, match="identity_api_failure"):
        _require_local_system()


def test_local_system_guard_skips_only_confirmed_non_system(monkeypatch):
    import sys
    monkeypatch.setattr(os, "name", "nt")
    monkeypatch.setattr(
        sys.modules[__name__], "_current_user_is_system", lambda: False
    )
    with pytest.raises(pytest.skip.Exception, match=_SYSTEM_REQUIRED):
        _require_local_system()


def test_local_system_native_walk_and_ancestor_rename_pin():
    _require_local_system()
    base, outer, leaf = _make_native_fixture()
    tokens = _create_restricted_impersonation_pair(_WORKER_SID)
    kernel = _kernel()
    kernel.MoveFileExW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD]
    kernel.MoveFileExW.restype = wintypes.BOOL
    renamed = outer.with_name(outer.name + "-renamed")
    try:
        with open_trusted_ancestor_chain(
            str(leaf),
            w14_impersonation_token_handle=tokens[0],
            worker_impersonation_token_handle=tokens[1],
            worker_sid=_WORKER_SID,
        ) as chain:
            assert chain.leaf_handle
            assert chain.identities[-1].component == "broker"
            rename_result = {"ok": None, "error": None}

            def attempt_rename():
                rename_result["ok"] = bool(
                    kernel.MoveFileExW(str(outer), str(renamed), 0)
                )
                if not rename_result["ok"]:
                    rename_result["error"] = ctypes.get_last_error()

            thread = threading.Thread(target=attempt_rename)
            thread.start()
            thread.join(timeout=5)
            assert not thread.is_alive(), "rename attempt did not finish"
            assert rename_result["ok"] is False, "ancestor rename unexpectedly succeeded while handles were pinned"
            assert rename_result["error"] == _ERROR_SHARING_VIOLATION, (
                f"expected ERROR_SHARING_VIOLATION, got {rename_result['error']}"
            )

        assert kernel.MoveFileExW(str(outer), str(renamed), 0), (
            f"rename should succeed after lease handles close; winerror={ctypes.get_last_error()}"
        )
    finally:
        _close_pair(tokens)
        # The temporary tree is owned by the test's SYSTEM process.
        import shutil
        shutil.rmtree(base, ignore_errors=True)




def test_local_system_native_walk_pins_each_named_ancestor_component():
    _require_local_system()
    base, outer, leaf = _make_native_fixture()
    tokens = _create_restricted_impersonation_pair(_WORKER_SID)
    kernel = _kernel()
    kernel.MoveFileExW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD]
    kernel.MoveFileExW.restype = wintypes.BOOL
    renamed_outer = outer.with_name(outer.name + "-renamed")
    renamed_leaf = leaf.with_name(leaf.name + "-renamed")
    try:
        with open_trusted_ancestor_chain(
            str(leaf),
            w14_impersonation_token_handle=tokens[0],
            worker_impersonation_token_handle=tokens[1],
            worker_sid=_WORKER_SID,
        ):
            for original, replacement in (
                (outer, renamed_outer),
                (leaf, renamed_leaf),
            ):
                assert not kernel.MoveFileExW(str(original), str(replacement), 0), (
                    f"rename unexpectedly succeeded for {original}; winerror={ctypes.get_last_error()}"
                )
                assert ctypes.get_last_error() == _ERROR_SHARING_VIOLATION

        assert kernel.MoveFileExW(str(leaf), str(renamed_leaf), 0), (
            f"leaf rename after close failed; winerror={ctypes.get_last_error()}"
        )
        assert kernel.MoveFileExW(str(outer), str(renamed_outer), 0), (
            f"ancestor rename after close failed; winerror={ctypes.get_last_error()}"
        )
    finally:
        _close_pair(tokens)
        import shutil
        shutil.rmtree(base, ignore_errors=True)


def test_local_system_native_walk_rejects_reparse_ancestor():
    _require_local_system()
    base, outer, _leaf = _make_native_fixture()
    target = base / "target"
    target.mkdir()
    link = outer / "junction-like-link"
    try:
        try:
            os.symlink(str(target), str(link), target_is_directory=True)
        except OSError as exc:
            pytest.skip(f"LocalSystem symlink creation unavailable: {exc}")
        tokens = _create_restricted_impersonation_pair(_WORKER_SID)
        try:
            with pytest.raises(AncestorWalkError):
                open_trusted_ancestor_chain(
                    str(link / "broker"),
                    w14_impersonation_token_handle=tokens[0],
                    worker_impersonation_token_handle=tokens[1],
                    worker_sid=_WORKER_SID,
                )
        finally:
            _close_pair(tokens)
    finally:
        import shutil
        shutil.rmtree(base, ignore_errors=True)


def _create_directory_symlink(link: Path, target: Path):
    kernel = _kernel()
    kernel.CreateSymbolicLinkW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD
    ]
    kernel.CreateSymbolicLinkW.restype = wintypes.BOOL
    # DIRECTORY + ALLOW_UNPRIVILEGED_CREATE (supported on Win10 1703+).
    ok = kernel.CreateSymbolicLinkW(str(link), str(target), 0x1 | 0x2)
    if not ok:
        raise OSError(ctypes.get_last_error(), "CreateSymbolicLinkW failed")


def test_local_system_native_walk_rejects_reparse_at_each_broker_depth():
    _require_local_system()
    kernel = _kernel()
    tokens = _create_restricted_impersonation_pair(_WORKER_SID)
    try:
        for depth in range(3):
            base = Path(tempfile.mkdtemp(prefix=f"r04-reparse-depth-{depth}-"))
            root = base / "root"
            level0 = root / "level0"
            level1 = level0 / "level1"
            broker = level1 / "broker"
            broker.mkdir(parents=True)
            _apply_broker_namespace_acl(broker, _WORKER_SID)

            components = (level0, level1, broker)
            target = base / f"reparse-target-{depth}"
            target.mkdir()
            suffix = ("level1", "broker") if depth == 0 else (("broker",) if depth == 1 else ())
            target_leaf = target
            for component in suffix:
                target_leaf = target_leaf / component
                target_leaf.mkdir()
            replacement = components[depth].with_name(
                components[depth].name + "-real"
            )
            try:
                os.rename(components[depth], replacement)
                try:
                    _create_directory_symlink(components[depth], target)
                except OSError as exc:
                    pytest.skip(
                        f"LocalSystem reparse fixture unavailable at depth {depth}: {exc}"
                    )
                with pytest.raises(
                    AncestorWalkError, match="ancestor_is_reparse_point|winerror=4390"
                ):
                    open_trusted_ancestor_chain(
                        str(broker),
                        w14_impersonation_token_handle=tokens[0],
                        worker_impersonation_token_handle=tokens[1],
                        worker_sid=_WORKER_SID,
                    )
            finally:
                import shutil
                shutil.rmtree(base, ignore_errors=True)
    finally:
        _close_pair(tokens)


def test_local_system_native_walk_resists_concurrent_ancestor_substitution():
    _require_local_system()
    base, outer, leaf = _make_native_fixture()
    tokens = _create_restricted_impersonation_pair(_WORKER_SID)
    kernel = _kernel()
    kernel.MoveFileExW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD
    ]
    kernel.MoveFileExW.restype = wintypes.BOOL
    renamed = outer.with_name(outer.name + "-attacker")
    outcomes = []
    barrier = threading.Barrier(9)

    def attacker():
        barrier.wait(timeout=5)
        for _ in range(32):
            ok = bool(kernel.MoveFileExW(str(outer), str(renamed), 0))
            error = 0 if ok else ctypes.get_last_error()
            outcomes.append((ok, error))

    threads = [threading.Thread(target=attacker) for _ in range(8)]
    try:
        with open_trusted_ancestor_chain(
            str(leaf),
            w14_impersonation_token_handle=tokens[0],
            worker_impersonation_token_handle=tokens[1],
            worker_sid=_WORKER_SID,
        ) as chain:
            assert chain.leaf_handle
            for thread in threads:
                thread.start()
            barrier.wait(timeout=5)
            for thread in threads:
                thread.join(timeout=10)
                assert not thread.is_alive(), "concurrent substitution thread did not finish"
            assert len(outcomes) == 8 * 32
            assert not any(ok for ok, _ in outcomes), (
                "an ancestor rename/substitution succeeded while the chain was pinned"
            )
            assert all(
                error == _ERROR_SHARING_VIOLATION for _, error in outcomes
            ), f"unexpected rename errors: {sorted(set(error for _, error in outcomes))}"
            assert chain.identities[-1].file_id
        assert kernel.MoveFileExW(str(outer), str(renamed), 0), (
            f"control rename after close failed: winerror={ctypes.get_last_error()}"
        )
    finally:
        for thread in threads:
            if thread.is_alive():
                thread.join(timeout=1)
        _close_pair(tokens)
        import shutil
        shutil.rmtree(base, ignore_errors=True)
