from __future__ import annotations

"""Windows ACL primitive for the R-04 broker.

This module is deliberately not a complete workspace broker. It applies and
reads back a protected DACL for a broker-owned snapshot tree. It requires a
LocalSystem caller and an already-protected parent namespace. It does not
create a restricted token, authenticate IPC, sign attestations, retain a
lease, or launch a worker. W14's fail-closed dispatch gate must remain closed.
"""

import ctypes
import os
import re
import stat
from ctypes import wintypes
from pathlib import Path


class WorkspaceAclError(RuntimeError):
    """A Windows snapshot ACL could not be established or verified."""


_SYSTEM_SID = "S-1-5-18"
_SE_FILE_OBJECT = 1
_OWNER_SECURITY_INFORMATION = 0x00000001
_DACL_SECURITY_INFORMATION = 0x00000004
_PROTECTED_DACL_SECURITY_INFORMATION = 0x80000000
_TOKEN_QUERY = 0x0008
_TOKEN_USER = 1
_FILE_ATTRIBUTE_REPARSE_POINT = 0x400
_ACL_SIZE_INFORMATION_CLASS = 2
_SE_DACL_PROTECTED = 0x1000
_GENERIC_READ = 0x80000000
_GENERIC_EXECUTE = 0x20000000
_GENERIC_ALL = 0x10000000
_OBJECT_AND_CONTAINER_INHERIT_FLAGS = 0x03  # OBJECT_INHERIT_ACE | CONTAINER_INHERIT_ACE


class _ACL_SIZE_INFORMATION_STRUCT(ctypes.Structure):
    _fields_ = [
        ("AceCount", wintypes.DWORD),
        ("AclBytesInUse", wintypes.DWORD),
        ("AclBytesFree", wintypes.DWORD),
    ]


class _ACE_HEADER(ctypes.Structure):
    _fields_ = [
        ("AceType", ctypes.c_ubyte),
        ("AceFlags", ctypes.c_ubyte),
        ("AceSize", wintypes.WORD),
    ]


class _ACCESS_ALLOWED_ACE(ctypes.Structure):
    _fields_ = [
        ("Header", _ACE_HEADER),
        ("Mask", wintypes.DWORD),
        ("SidStart", wintypes.DWORD),
    ]


def _expected_ace_inheritance_flags(*, is_directory: bool) -> int:
    """Return ACE inheritance flags matching the generated OICI SDDL."""
    return _OBJECT_AND_CONTAINER_INHERIT_FLAGS if is_directory else 0


def _validate_sid(worker_sid: str) -> str:
    if not isinstance(worker_sid, str) or not re.fullmatch(
        r"S-1-(?:[0-9]+-){1,15}[0-9]+", worker_sid
    ):
        raise WorkspaceAclError("worker_sid_invalid")
    if worker_sid == _SYSTEM_SID or worker_sid == "S-1-5-32-544":
        raise WorkspaceAclError("worker_sid_must_be_dedicated_non_admin_identity")
    return worker_sid


def build_protected_dacl_sddl(worker_sid: str, *, is_directory: bool) -> str:
    """Build the only accepted DACL: SYSTEM full control, worker read/execute.

    The worker is never the owner. The DACL is protected from parent
    inheritance; directory ACEs propagate read/execute to descendants.
    """
    sid = _validate_sid(worker_sid)
    flags = "OICI" if is_directory else ""
    return f"O:SYD:P(A;{flags};FA;;;SY)(A;{flags};GRGX;;;{sid})"



def build_broker_namespace_dacl_sddl(worker_sid: str) -> str:
    """SYSTEM-only broker namespace; worker may traverse but not enumerate/write."""
    sid = _validate_sid(worker_sid)
    return f"O:SYD:P(A;;FA;;;SY)(A;;GX;;;{sid})"


def build_output_root_dacl_sddl(worker_sid: str) -> str:
    """Separate output root: worker read/write/execute, but no delete or ACL control."""
    sid = _validate_sid(worker_sid)
    return f"O:SYD:P(A;OICI;FA;;;SY)(A;OICI;GRGWGX;;;{sid})"



def _advapi():
    dll = ctypes.WinDLL("advapi32", use_last_error=True)
    dll.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    dll.OpenProcessToken.restype = wintypes.BOOL
    dll.GetTokenInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    dll.GetTokenInformation.restype = wintypes.BOOL
    dll.ConvertStringSidToSidW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p)]
    dll.ConvertStringSidToSidW.restype = wintypes.BOOL
    dll.EqualSid.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    dll.EqualSid.restype = wintypes.BOOL
    dll.GetLengthSid.argtypes = [ctypes.c_void_p]
    dll.GetLengthSid.restype = wintypes.DWORD
    dll.GetSecurityDescriptorOwner.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.BOOL)]
    dll.GetSecurityDescriptorOwner.restype = wintypes.BOOL
    dll.GetSecurityDescriptorDacl.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.BOOL), ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.BOOL)]
    dll.GetSecurityDescriptorDacl.restype = wintypes.BOOL
    dll.GetSecurityDescriptorControl.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.WORD), ctypes.POINTER(wintypes.DWORD)]
    dll.GetSecurityDescriptorControl.restype = wintypes.BOOL
    dll.GetAclInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.c_int]
    dll.GetAclInformation.restype = wintypes.BOOL
    dll.GetAce.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p)]
    dll.GetAce.restype = wintypes.BOOL
    dll.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.DWORD)]
    dll.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = wintypes.BOOL
    dll.GetNamedSecurityInfoW.argtypes = [wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p)]
    dll.GetNamedSecurityInfoW.restype = wintypes.DWORD
    dll.SetNamedSecurityInfoW.argtypes = [wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    dll.SetNamedSecurityInfoW.restype = wintypes.DWORD
    return dll


def _kernel():
    dll = ctypes.WinDLL("kernel32", use_last_error=True)
    dll.GetCurrentProcess.restype = wintypes.HANDLE
    dll.CloseHandle.argtypes = [wintypes.HANDLE]
    dll.CloseHandle.restype = wintypes.BOOL
    dll.LocalFree.argtypes = [ctypes.c_void_p]
    dll.LocalFree.restype = ctypes.c_void_p
    dll.GetVolumePathNameW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
    dll.GetVolumePathNameW.restype = wintypes.BOOL
    dll.GetVolumeInformationW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, wintypes.LPWSTR, wintypes.DWORD]
    dll.GetVolumeInformationW.restype = wintypes.BOOL
    return dll

def _require_windows() -> None:
    if os.name != "nt":
        raise WorkspaceAclError("windows_only")


def _last_error(reason: str) -> WorkspaceAclError:
    return WorkspaceAclError(f"{reason}:winerror={ctypes.get_last_error()}")


def _current_user_is_system() -> bool:
    advapi = _advapi()
    kernel = _kernel()
    token = wintypes.HANDLE()
    if not advapi.OpenProcessToken(
        kernel.GetCurrentProcess(), _TOKEN_QUERY, ctypes.byref(token)
    ):
        raise _last_error("open_process_token_failed")
    try:
        needed = wintypes.DWORD()
        advapi.GetTokenInformation(token, _TOKEN_USER, None, 0, ctypes.byref(needed))
        if not needed.value:
            raise _last_error("token_user_size_failed")
        buffer = ctypes.create_string_buffer(needed.value)
        if not advapi.GetTokenInformation(
            token, _TOKEN_USER, buffer, needed.value, ctypes.byref(needed)
        ):
            raise _last_error("token_user_query_failed")
        sid_pointer = ctypes.cast(buffer, ctypes.POINTER(ctypes.c_void_p))[0]
        system_sid = ctypes.c_void_p()
        if not advapi.ConvertStringSidToSidW(
            _SYSTEM_SID, ctypes.byref(system_sid)
        ):
            raise _last_error("system_sid_parse_failed")
        try:
            return bool(advapi.EqualSid(sid_pointer, system_sid))
        finally:
            kernel.LocalFree(system_sid)
    finally:
        kernel.CloseHandle(token)


def _check_ntfs(path: Path) -> None:
    kernel = _kernel()
    volume_path = ctypes.create_unicode_buffer(32768)
    if not kernel.GetVolumePathNameW(
        str(path), volume_path, len(volume_path)
    ):
        raise _last_error("volume_path_query_failed")
    filesystem = ctypes.create_unicode_buffer(64)
    if not kernel.GetVolumeInformationW(
        volume_path.value,
        None,
        0,
        None,
        None,
        None,
        filesystem,
        len(filesystem),
    ):
        raise _last_error("volume_information_query_failed")
    if filesystem.value.upper() != "NTFS":
        raise WorkspaceAclError("snapshot_filesystem_not_ntfs")


def _get_security_descriptor(path: Path):
    advapi = _advapi()
    owner = ctypes.c_void_p()
    dacl = ctypes.c_void_p()
    descriptor = ctypes.c_void_p()
    result = advapi.GetNamedSecurityInfoW(
        str(path),
        _SE_FILE_OBJECT,
        _OWNER_SECURITY_INFORMATION | _DACL_SECURITY_INFORMATION,
        ctypes.byref(owner),
        None,
        ctypes.byref(dacl),
        None,
        ctypes.byref(descriptor),
    )
    if result:
        raise WorkspaceAclError(f"security_readback_failed:winerror={result}")
    return advapi, owner, dacl, descriptor


def _verify_acl(path: Path, worker_sid: str, *, is_directory: bool) -> None:
    advapi, owner, dacl, descriptor = _get_security_descriptor(path)
    kernel = _kernel()
    try:
        system_sid = ctypes.c_void_p()
        worker_sid_ptr = ctypes.c_void_p()
        if not advapi.ConvertStringSidToSidW(_SYSTEM_SID, ctypes.byref(system_sid)):
            raise _last_error("system_sid_parse_failed")
        if not advapi.ConvertStringSidToSidW(worker_sid, ctypes.byref(worker_sid_ptr)):
            kernel.LocalFree(system_sid)
            raise _last_error("worker_sid_parse_failed")
        try:
            if not advapi.EqualSid(owner, system_sid):
                raise WorkspaceAclError("snapshot_owner_not_system")
            control = wintypes.WORD()
            revision = wintypes.DWORD()
            if not advapi.GetSecurityDescriptorControl(
                descriptor, ctypes.byref(control), ctypes.byref(revision)
            ):
                raise _last_error("security_control_query_failed")
            if not (control.value & _SE_DACL_PROTECTED):
                raise WorkspaceAclError("snapshot_dacl_not_protected")
            present = wintypes.BOOL()
            defaulted = wintypes.BOOL()
            dacl_pointer = ctypes.c_void_p()
            if not advapi.GetSecurityDescriptorDacl(
                descriptor,
                ctypes.byref(present),
                ctypes.byref(dacl_pointer),
                ctypes.byref(defaulted),
            ) or not present.value or not dacl_pointer.value:
                raise WorkspaceAclError("snapshot_dacl_missing")
            acl_info = _ACL_SIZE_INFORMATION_STRUCT()
            if not advapi.GetAclInformation(
                dacl_pointer,
                ctypes.byref(acl_info),
                ctypes.sizeof(acl_info),
                _ACL_SIZE_INFORMATION_CLASS,
            ):
                raise _last_error("acl_information_query_failed")
            if acl_info.AceCount != 2:
                raise WorkspaceAclError("snapshot_dacl_has_unexpected_aces")
            observed = []
            for index in range(acl_info.AceCount):
                ace_pointer = ctypes.c_void_p()
                if not advapi.GetAce(dacl_pointer, index, ctypes.byref(ace_pointer)):
                    raise _last_error("acl_ace_query_failed")
                header = ctypes.cast(
                    ace_pointer, ctypes.POINTER(_ACE_HEADER)
                ).contents
                if header.AceType != 0:  # ACCESS_ALLOWED_ACE_TYPE
                    raise WorkspaceAclError("snapshot_dacl_has_non_allow_ace")
                ace = ctypes.cast(
                    ace_pointer, ctypes.POINTER(_ACCESS_ALLOWED_ACE)
                ).contents
                sid_address = ace_pointer.value + _ACCESS_ALLOWED_ACE.SidStart.offset
                sid_length = advapi.GetLengthSid(ctypes.c_void_p(sid_address))
                sid_bytes = ctypes.string_at(sid_address, sid_length)
                observed.append((ace.Mask, header.AceFlags, sid_bytes))
            system_len = advapi.GetLengthSid(system_sid)
            worker_len = advapi.GetLengthSid(worker_sid_ptr)
            expected = {
                (_GENERIC_ALL, _expected_ace_inheritance_flags(is_directory=is_directory),
                 ctypes.string_at(system_sid, system_len)),
                (_GENERIC_READ | _GENERIC_EXECUTE,
                 _expected_ace_inheritance_flags(is_directory=is_directory),
                 ctypes.string_at(worker_sid_ptr, worker_len)),
            }
            if set(observed) != expected:
                raise WorkspaceAclError("snapshot_dacl_readback_mismatch")
        finally:
            kernel.LocalFree(system_sid)
            kernel.LocalFree(worker_sid_ptr)
    finally:
        kernel.LocalFree(descriptor)



# Win32 directory provisioning and handle-based verification.
_FILE_READ_ATTRIBUTES = 0x0080
_FILE_TRAVERSE = 0x0020
_READ_CONTROL = 0x00020000
_FILE_SHARE_READ = 0x00000001
_OPEN_EXISTING = 3
_FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
_FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
_FILE_ATTRIBUTE_TAG_INFO_CLASS = 9
_ERROR_ALREADY_EXISTS = 183
_ERROR_FILE_EXISTS = 80
_SE_DACL_SECURITY_INFORMATION = 0x00000004


class _SECURITY_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("nLength", wintypes.DWORD),
        ("lpSecurityDescriptor", ctypes.c_void_p),
        ("bInheritHandle", wintypes.BOOL),
    ]


class _FILE_ATTRIBUTE_TAG_INFO(ctypes.Structure):
    _fields_ = [
        ("FileAttributes", wintypes.DWORD),
        ("ReparseTag", wintypes.DWORD),
    ]


def _configure_namespace_apis():
    kernel = _kernel()
    advapi = _advapi()
    kernel.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
        ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.GetFileInformationByHandleEx.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
    ]
    kernel.GetFileInformationByHandleEx.restype = wintypes.BOOL
    kernel.CreateDirectoryW.argtypes = [
        wintypes.LPCWSTR, ctypes.POINTER(_SECURITY_ATTRIBUTES),
    ]
    kernel.CreateDirectoryW.restype = wintypes.BOOL
    advapi.GetSecurityInfo.argtypes = [
        wintypes.HANDLE, ctypes.c_int, wintypes.DWORD,
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_void_p),
    ]
    advapi.GetSecurityInfo.restype = wintypes.DWORD
    return kernel, advapi


def _open_directory_no_write_delete(path: Path):
    kernel, _ = _configure_namespace_apis()
    handle = kernel.CreateFileW(
        str(path),
        _READ_CONTROL | _FILE_READ_ATTRIBUTES | _FILE_TRAVERSE,
        _FILE_SHARE_READ,
        None,
        _OPEN_EXISTING,
        _FILE_FLAG_BACKUP_SEMANTICS | _FILE_FLAG_OPEN_REPARSE_POINT,
        None,
    )
    if handle == wintypes.HANDLE(-1).value:
        raise _last_error("directory_handle_open_failed")
    return handle


def _handle_is_plain_directory(handle) -> None:
    kernel, _ = _configure_namespace_apis()
    info = _FILE_ATTRIBUTE_TAG_INFO()
    if not kernel.GetFileInformationByHandleEx(
        handle, _FILE_ATTRIBUTE_TAG_INFO_CLASS, ctypes.byref(info), ctypes.sizeof(info)
    ):
        raise _last_error("directory_handle_attribute_query_failed")
    if not (info.FileAttributes & 0x10) or (info.FileAttributes & _FILE_ATTRIBUTE_REPARSE_POINT):
        raise WorkspaceAclError("directory_handle_is_reparse_or_not_directory")


def _sid_bytes(advapi, sid_text: str) -> bytes:
    kernel = _kernel()
    sid = ctypes.c_void_p()
    if not advapi.ConvertStringSidToSidW(sid_text, ctypes.byref(sid)):
        raise _last_error("sid_parse_failed")
    try:
        return ctypes.string_at(sid, advapi.GetLengthSid(sid))
    finally:
        kernel.LocalFree(sid)


def _read_handle_security(handle):
    _, advapi = _configure_namespace_apis()
    owner = ctypes.c_void_p()
    dacl = ctypes.c_void_p()
    descriptor = ctypes.c_void_p()
    result = advapi.GetSecurityInfo(
        handle, _SE_FILE_OBJECT,
        _OWNER_SECURITY_INFORMATION | _DACL_SECURITY_INFORMATION,
        ctypes.byref(owner), None, ctypes.byref(dacl), None,
        ctypes.byref(descriptor),
    )
    if result:
        raise WorkspaceAclError(f"handle_security_readback_failed:winerror={result}")
    return advapi, owner, dacl, descriptor


def _acl_entries(advapi, dacl) -> set[tuple[int, int, bytes]]:
    info = _ACL_SIZE_INFORMATION_STRUCT()
    if not advapi.GetAclInformation(
        dacl, ctypes.byref(info), ctypes.sizeof(info), _ACL_SIZE_INFORMATION_CLASS
    ):
        raise _last_error("handle_acl_information_failed")
    entries = set()
    for index in range(info.AceCount):
        ace_pointer = ctypes.c_void_p()
        if not advapi.GetAce(dacl, index, ctypes.byref(ace_pointer)):
            raise _last_error("handle_acl_ace_query_failed")
        header = ctypes.cast(ace_pointer, ctypes.POINTER(_ACE_HEADER)).contents
        if header.AceType != 0:
            raise WorkspaceAclError("handle_acl_has_non_allow_ace")
        ace = ctypes.cast(ace_pointer, ctypes.POINTER(_ACCESS_ALLOWED_ACE)).contents
        sid_address = ace_pointer.value + _ACCESS_ALLOWED_ACE.SidStart.offset
        sid_length = advapi.GetLengthSid(ctypes.c_void_p(sid_address))
        entries.add((
            int(ace.Mask), int(header.AceFlags),
            ctypes.string_at(sid_address, sid_length),
        ))
    return entries


def _verify_handle_profile(handle, expected_sddl: str) -> None:
    advapi, owner, dacl, actual_descriptor = _read_handle_security(handle)
    kernel = _kernel()
    expected_descriptor = ctypes.c_void_p()
    try:
        if not advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            expected_sddl, 1, ctypes.byref(expected_descriptor), None
        ):
            raise _last_error("expected_security_descriptor_build_failed")
        expected_owner = ctypes.c_void_p()
        expected_dacl = ctypes.c_void_p()
        if not advapi.GetSecurityDescriptorOwner(
            expected_descriptor, ctypes.byref(expected_owner), None
        ):
            raise _last_error("expected_owner_query_failed")
        if not advapi.GetSecurityDescriptorDacl(
            expected_descriptor, None, ctypes.byref(expected_dacl), None
        ):
            raise _last_error("expected_dacl_query_failed")
        if not advapi.EqualSid(owner, expected_owner):
            raise WorkspaceAclError("directory_owner_profile_mismatch")
        control = wintypes.WORD()
        revision = wintypes.DWORD()
        if not advapi.GetSecurityDescriptorControl(
            actual_descriptor, ctypes.byref(control), ctypes.byref(revision)
        ):
            raise _last_error("directory_security_control_query_failed")
        if not (control.value & _SE_DACL_PROTECTED):
            raise WorkspaceAclError("directory_dacl_not_protected")
        if _acl_entries(advapi, dacl) != _acl_entries(advapi, expected_dacl):
            raise WorkspaceAclError("directory_dacl_profile_mismatch")
    finally:
        if expected_descriptor:
            kernel.LocalFree(expected_descriptor)
        kernel.LocalFree(actual_descriptor)


def validate_broker_child_name(child_name: str) -> str:
    """Accept one inert Windows directory component, never a path."""
    if (
        not isinstance(child_name, str)
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", child_name)
        or child_name in {".", ".."}
        or child_name.endswith((".", " "))
    ):
        raise WorkspaceAclError("broker_child_name_invalid")
    return child_name


def create_broker_directory(
    parent_path: str | Path,
    child_name: str,
    *,
    worker_sid: str,
    profile: str = "namespace",
) -> dict[str, object]:
    """Atomically create a broker directory with its DACL already attached.

    The configured parent must be a SYSTEM-owned namespace directory with the
    exact protected namespace DACL. Its handle is held without write/delete
    sharing while CreateDirectoryW creates the child. The child is then opened
    with the same restrictive sharing and its owner/DACL are verified by handle.
    """
    _require_windows()
    worker_sid = _validate_sid(worker_sid)
    child_name = validate_broker_child_name(child_name)
    if not _current_user_is_system():
        raise WorkspaceAclError("broker_must_run_as_local_system")
    if profile == "namespace":
        child_sddl = build_broker_namespace_dacl_sddl(worker_sid)
    elif profile == "output":
        child_sddl = build_output_root_dacl_sddl(worker_sid)
    elif profile == "snapshot":
        child_sddl = build_protected_dacl_sddl(worker_sid, is_directory=True)
    else:
        raise WorkspaceAclError("broker_directory_profile_invalid")

    parent = Path(parent_path)
    if not parent.is_absolute() or not parent.exists():
        raise WorkspaceAclError("broker_parent_must_be_existing_absolute_directory")
    _check_ntfs(parent)
    parent_handle = _open_directory_no_write_delete(parent)
    child_handle = None
    kernel, advapi = _configure_namespace_apis()
    try:
        _handle_is_plain_directory(parent_handle)
        _verify_handle_profile(
            parent_handle, build_broker_namespace_dacl_sddl(worker_sid)
        )
        descriptor = ctypes.c_void_p()
        if not advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            child_sddl, 1, ctypes.byref(descriptor), None
        ):
            raise _last_error("child_security_descriptor_build_failed")
        try:
            attributes = _SECURITY_ATTRIBUTES(
                ctypes.sizeof(_SECURITY_ATTRIBUTES), descriptor, False
            )
            child_path = parent / child_name
            if not kernel.CreateDirectoryW(str(child_path), ctypes.byref(attributes)):
                error = ctypes.get_last_error()
                if error in (_ERROR_ALREADY_EXISTS, _ERROR_FILE_EXISTS):
                    raise WorkspaceAclError("broker_child_already_exists")
                raise WorkspaceAclError(f"broker_child_create_failed:winerror={error}")
        finally:
            kernel.LocalFree(descriptor)

        child_path = parent / child_name
        child_handle = _open_directory_no_write_delete(child_path)
        _handle_is_plain_directory(child_handle)
        _verify_handle_profile(child_handle, child_sddl)
        return {
            "status": "CREATED_AND_HANDLE_VERIFIED",
            "child_name": child_name,
            "profile": profile,
            "owner_sid": _SYSTEM_SID,
            "worker_sid": worker_sid,
            "parent_handle_held_during_create": True,
            "child_acl_verified_by_handle": True,
        }
    finally:
        if child_handle is not None:
            kernel.CloseHandle(child_handle)
        kernel.CloseHandle(parent_handle)

def protect_snapshot_tree(snapshot_root: str | Path, *, worker_sid: str) -> dict[str, object]:
    """Apply and verify SYSTEM-owned protected DACLs to a materialized tree.

    Preconditions: caller is LocalSystem; the snapshot's parent namespace is
    already protected from untrusted writers; the tree is quiescent and its
    entries are already owned by SYSTEM. This function does not take ownership.
    It is not safe against a hostile writer that can
    rename/replace entries in the parent while the broker walks by path.
    """
    _require_windows()
    worker_sid = _validate_sid(worker_sid)
    if not _current_user_is_system():
        raise WorkspaceAclError("broker_must_run_as_local_system")

    root = Path(snapshot_root)
    if not root.is_absolute():
        raise WorkspaceAclError("snapshot_root_must_be_absolute")
    try:
        root_info = root.lstat()
    except OSError as exc:
        raise WorkspaceAclError("snapshot_root_unavailable") from exc
    if (
        stat.S_ISLNK(root_info.st_mode)
        or not stat.S_ISDIR(root_info.st_mode)
        or getattr(root_info, "st_file_attributes", 0) & _FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise WorkspaceAclError("snapshot_root_reparse_or_not_directory")
    _check_ntfs(root)

    entries: list[Path] = []
    def _walk_error(_error):
        raise WorkspaceAclError("snapshot_tree_enumeration_failed")

    for current, dirs, files in os.walk(root, topdown=True, followlinks=False, onerror=_walk_error):
        current_path = Path(current)
        entries.append(current_path)
        for name in list(dirs):
            child = current_path / name
            info = child.lstat()
            if (
                stat.S_ISLNK(info.st_mode)
                or not stat.S_ISDIR(info.st_mode)
                or getattr(info, "st_file_attributes", 0) & _FILE_ATTRIBUTE_REPARSE_POINT
            ):
                raise WorkspaceAclError("snapshot_directory_link_or_reparse")
        for name in files:
            child = current_path / name
            info = child.lstat()
            if (
                stat.S_ISLNK(info.st_mode)
                or not stat.S_ISREG(info.st_mode)
                or getattr(info, "st_file_attributes", 0) & _FILE_ATTRIBUTE_REPARSE_POINT
            ):
                raise WorkspaceAclError("snapshot_file_link_or_reparse")
            if getattr(info, "st_nlink", 1) != 1:
                raise WorkspaceAclError("snapshot_hard_link_rejected")
            entries.append(child)

    advapi = _advapi()
    for entry in sorted(entries, key=lambda p: len(p.parts), reverse=True):
        is_directory = entry.is_dir()
        sddl = build_protected_dacl_sddl(worker_sid, is_directory=is_directory)
        descriptor = ctypes.c_void_p()
        if not advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            sddl, 1, ctypes.byref(descriptor), None
        ):
            raise _last_error("security_descriptor_build_failed")
        try:
            dacl = ctypes.c_void_p()
            if not advapi.GetSecurityDescriptorDacl(
                descriptor, None, ctypes.byref(dacl), None
            ):
                raise _last_error("security_dacl_extract_failed")
            result = advapi.SetNamedSecurityInfoW(
                str(entry),
                _SE_FILE_OBJECT,
                _DACL_SECURITY_INFORMATION
                | _PROTECTED_DACL_SECURITY_INFORMATION,
                None,
                None,
                dacl,
                None,
            )
            if result:
                raise WorkspaceAclError(f"security_apply_failed:winerror={result}")
        finally:
            _kernel().LocalFree(descriptor)
        _verify_acl(entry, worker_sid, is_directory=is_directory)

    return {
        "status": "ACL_APPLIED_AND_READ_BACK",
        "owner_sid": _SYSTEM_SID,
        "worker_sid": worker_sid,
        "entries_verified": len(entries),
        "filesystem": "NTFS",
        "dacl_profile": "SYSTEM_FULL_CONTROL_WORKER_READ_EXECUTE_PROTECTED_V1",
    }
