from __future__ import annotations

"""Handle-pinned Windows ancestor walker for the R-04 workspace broker.

The walker starts at a local NTFS volume root and opens every component
relative to the previously opened directory handle. It rejects reparse points,
checks volume/file identity, and uses AccessCheck with real process-token
handles to prove that configured untrusted principals cannot mutate any
ancestor. Handles remain pinned until the returned chain is closed.

This is source-stage code. It requires dedicated Win10 19045 LocalSystem
acceptance and adversarial race testing before any security claim.
"""

import ctypes
import os
import re
from ctypes import wintypes
from dataclasses import dataclass


class AncestorWalkError(RuntimeError):
    """The broker ancestor walk failed closed."""


_FILE_OPEN = 1
_FILE_DIRECTORY_FILE = 0x00000001
_FILE_OPEN_REPARSE_POINT = 0x00200000
_FILE_SYNCHRONOUS_IO_NONALERT = 0x00000020
_FILE_SHARE_READ_WRITE = 0x00000003
_FILE_READ_ATTRIBUTES = 0x00000080
_FILE_LIST_DIRECTORY = 0x00000001
_FILE_TRAVERSE = 0x00000020
_READ_CONTROL = 0x00020000
_SYNCHRONIZE = 0x00100000
_OBJ_CASE_INSENSITIVE = 0x00000040
_OBJ_DONT_REPARSE = 0x00001000
_FILE_ATTRIBUTE_TAG_INFO_CLASS = 9
_FILE_ID_INFO_CLASS = 18
_FILE_ATTRIBUTE_DIRECTORY = 0x10
_FILE_ATTRIBUTE_REPARSE_POINT = 0x400
_SE_FILE_OBJECT = 1
_OWNER_SECURITY_INFORMATION = 0x1
_DACL_SECURITY_INFORMATION = 0x4

_FORBIDDEN_DIRECTORY_RIGHTS = (
    0x00000002,  # FILE_ADD_FILE / FILE_WRITE_DATA
    0x00000004,  # FILE_ADD_SUBDIRECTORY / FILE_APPEND_DATA
    0x00000010,  # FILE_WRITE_EA
    0x00000040,  # FILE_DELETE_CHILD
    0x00000100,  # FILE_WRITE_ATTRIBUTES
    0x00010000,  # DELETE
    0x00040000,  # WRITE_DAC
    0x00080000,  # WRITE_OWNER
)


class _UNICODE_STRING(ctypes.Structure):
    _fields_ = [
        ("Length", wintypes.USHORT),
        ("MaximumLength", wintypes.USHORT),
        ("Buffer", wintypes.LPWSTR),
    ]


class _OBJECT_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("Length", wintypes.ULONG),
        ("RootDirectory", wintypes.HANDLE),
        ("ObjectName", ctypes.POINTER(_UNICODE_STRING)),
        ("Attributes", wintypes.ULONG),
        ("SecurityDescriptor", ctypes.c_void_p),
        ("SecurityQualityOfService", ctypes.c_void_p),
    ]


class _IO_STATUS_BLOCK(ctypes.Structure):
    _fields_ = [("Status", ctypes.c_void_p), ("Information", ctypes.c_size_t)]


class _FILE_ATTRIBUTE_TAG_INFO(ctypes.Structure):
    _fields_ = [("FileAttributes", wintypes.DWORD), ("ReparseTag", wintypes.DWORD)]


class _FILE_ID_INFO(ctypes.Structure):
    _fields_ = [
        ("VolumeSerialNumber", ctypes.c_ulonglong),
        ("FileId", ctypes.c_ubyte * 16),
    ]


class _GENERIC_MAPPING(ctypes.Structure):
    _fields_ = [
        ("GenericRead", wintypes.DWORD),
        ("GenericWrite", wintypes.DWORD),
        ("GenericExecute", wintypes.DWORD),
        ("GenericAll", wintypes.DWORD),
    ]


@dataclass(frozen=True)
class AncestorIdentity:
    component: str
    volume_serial: int
    file_id: bytes


def parse_broker_root_path(path: str) -> tuple[str, tuple[str, ...]]:
    """Parse a fixed local-drive path without resolving or normalizing it."""
    if not isinstance(path, str) or not path or "\x00" in path:
        raise AncestorWalkError("broker_root_path_invalid")
    match = re.fullmatch(r"([A-Za-z]):\\(.+)", path)
    if not match:
        raise AncestorWalkError("broker_root_must_be_absolute_local_drive_path")
    drive = match.group(1).upper()
    parts = match.group(2).split("\\")
    reserved = {"CON", "PRN", "AUX", "NUL"} | {
        f"{prefix}{number}" for prefix in ("COM", "LPT") for number in range(1, 10)
    }
    if not parts or any(
        not part
        or part in {".", ".."}
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._ -]{0,127}", part)
        or part.endswith((".", " "))
        or part.split(".", 1)[0].upper() in reserved
        for part in parts
    ):
        raise AncestorWalkError("broker_root_component_invalid")
    return f"\\\\?\\{drive}:\\", tuple(parts)


def _native():
    if os.name != "nt":
        raise AncestorWalkError("windows_only")
    ntdll = ctypes.WinDLL("ntdll", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    ntdll.NtCreateFile.argtypes = [
        ctypes.POINTER(wintypes.HANDLE), wintypes.DWORD,
        ctypes.POINTER(_OBJECT_ATTRIBUTES), ctypes.POINTER(_IO_STATUS_BLOCK),
        ctypes.c_void_p, wintypes.ULONG, wintypes.ULONG, wintypes.ULONG,
        wintypes.ULONG, ctypes.c_void_p, wintypes.ULONG,
    ]
    ntdll.NtCreateFile.restype = ctypes.c_long
    ntdll.RtlNtStatusToDosError.argtypes = [ctypes.c_long]
    ntdll.RtlNtStatusToDosError.restype = wintypes.ULONG
    kernel.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
        ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.GetFileInformationByHandleEx.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
    ]
    kernel.GetFileInformationByHandleEx.restype = wintypes.BOOL
    kernel.GetVolumeInformationW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD,
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
        wintypes.LPWSTR, wintypes.DWORD,
    ]
    kernel.GetVolumeInformationW.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    return ntdll, kernel


def _last_error(reason: str) -> AncestorWalkError:
    return AncestorWalkError(f"{reason}:winerror={ctypes.get_last_error()}")


def _valid_handle(handle) -> bool:
    return bool(handle) and handle != wintypes.HANDLE(-1).value


def _verify_directory_identity(handle, expected_volume: int | None = None) -> tuple[int, bytes]:
    _, kernel = _native()
    tag = _FILE_ATTRIBUTE_TAG_INFO()
    if not kernel.GetFileInformationByHandleEx(
        handle, _FILE_ATTRIBUTE_TAG_INFO_CLASS, ctypes.byref(tag), ctypes.sizeof(tag)
    ):
        raise _last_error("ancestor_attribute_query_failed")
    if not (tag.FileAttributes & _FILE_ATTRIBUTE_DIRECTORY):
        raise AncestorWalkError("ancestor_not_directory")
    if tag.FileAttributes & _FILE_ATTRIBUTE_REPARSE_POINT:
        raise AncestorWalkError("ancestor_is_reparse_point")
    identity = _FILE_ID_INFO()
    if not kernel.GetFileInformationByHandleEx(
        handle, _FILE_ID_INFO_CLASS, ctypes.byref(identity), ctypes.sizeof(identity)
    ):
        raise _last_error("ancestor_file_identity_query_failed")
    volume = int(identity.VolumeSerialNumber)
    if expected_volume is not None and volume != expected_volume:
        raise AncestorWalkError("ancestor_volume_changed")
    file_id = bytes(identity.FileId)
    if not any(file_id):
        raise AncestorWalkError("ancestor_file_identity_empty")
    return volume, file_id


_TOKEN_TYPE_INFORMATION = 8
_TOKEN_IMPERSONATION_LEVEL = 9
_TOKEN_TYPE_IMPERSONATION = 2
_SECURITY_IMPERSONATION = 2


def _require_impersonation_token(advapi, token) -> None:
    """AccessCheck requires an impersonation token at SecurityImpersonation or higher."""
    token_type = wintypes.DWORD()
    needed = wintypes.DWORD()
    if not advapi.GetTokenInformation(
        token, _TOKEN_TYPE_INFORMATION, ctypes.byref(token_type),
        ctypes.sizeof(token_type), ctypes.byref(needed),
    ):
        raise _last_error("token_type_query_failed")
    if token_type.value != _TOKEN_TYPE_IMPERSONATION:
        raise AncestorWalkError("access_check_token_must_be_impersonation_token")
    level = wintypes.DWORD()
    if not advapi.GetTokenInformation(
        token, _TOKEN_IMPERSONATION_LEVEL, ctypes.byref(level),
        ctypes.sizeof(level), ctypes.byref(needed),
    ):
        raise _last_error("token_impersonation_level_query_failed")
    if level.value < _SECURITY_IMPERSONATION:
        raise AncestorWalkError("access_check_token_impersonation_level_insufficient")


def _verify_no_write_access(handle, token_handles: tuple[int, ...], component: str) -> None:
    from execution_host.windows_workspace_acl import _configure_namespace_apis

    kernel, advapi = _configure_namespace_apis()
    advapi.AccessCheck.argtypes = [
        ctypes.c_void_p, wintypes.HANDLE, wintypes.DWORD,
        ctypes.POINTER(_GENERIC_MAPPING), ctypes.c_void_p,
        ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD),
        ctypes.POINTER(wintypes.BOOL),
    ]
    advapi.AccessCheck.restype = wintypes.BOOL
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
        raise AncestorWalkError(f"ancestor_security_query_failed:winerror={result}")
    try:
        if not dacl.value:
            raise AncestorWalkError("ancestor_dacl_missing_or_null")
        # Requested rights are file-specific; no generic rights are requested.
        mapping = _GENERIC_MAPPING(0x00120089, 0x00120116, 0x001200A0, 0x001F01FF)
        for token in token_handles:
            if not _valid_handle(token):
                raise AncestorWalkError("untrusted_token_handle_invalid")
            _require_impersonation_token(advapi, token)
            for right in _FORBIDDEN_DIRECTORY_RIGHTS:
                privilege_buffer = ctypes.create_string_buffer(1024)
                privilege_length = wintypes.DWORD(ctypes.sizeof(privilege_buffer))
                granted = wintypes.DWORD()
                access_status = wintypes.BOOL()
                ok = advapi.AccessCheck(
                    descriptor, token, right, ctypes.byref(mapping),
                    privilege_buffer, ctypes.byref(privilege_length),
                    ctypes.byref(granted), ctypes.byref(access_status),
                )
                if not ok:
                    raise _last_error("ancestor_effective_access_check_failed")
                if access_status.value:
                    raise AncestorWalkError(
                        f"untrusted_token_has_namespace_write_access:{component}:0x{right:08x}"
                    )
    finally:
        kernel.LocalFree(descriptor)


def _open_child_relative(parent_handle, component: str):
    ntdll, _ = _native()
    name_buffer = ctypes.create_unicode_buffer(component)
    name_bytes = len(component.encode("utf-16-le"))
    unicode_name = _UNICODE_STRING(
        name_bytes, name_bytes + 2, ctypes.cast(name_buffer, wintypes.LPWSTR)
    )
    attributes = _OBJECT_ATTRIBUTES(
        ctypes.sizeof(_OBJECT_ATTRIBUTES), parent_handle,
        ctypes.pointer(unicode_name), _OBJ_CASE_INSENSITIVE | _OBJ_DONT_REPARSE,
        None, None,
    )
    io_status = _IO_STATUS_BLOCK()
    child = wintypes.HANDLE()
    status = ntdll.NtCreateFile(
        ctypes.byref(child),
        _READ_CONTROL | _FILE_READ_ATTRIBUTES | _FILE_LIST_DIRECTORY
        | _FILE_TRAVERSE | _SYNCHRONIZE,
        ctypes.byref(attributes), ctypes.byref(io_status), None, 0,
        _FILE_SHARE_READ_WRITE, _FILE_OPEN,
        _FILE_DIRECTORY_FILE | _FILE_OPEN_REPARSE_POINT
        | _FILE_SYNCHRONOUS_IO_NONALERT,
        None, 0,
    )
    if status < 0:
        winerror = int(ntdll.RtlNtStatusToDosError(status))
        raise AncestorWalkError(
            f"ancestor_relative_open_failed:{component}:ntstatus=0x{status & 0xffffffff:08x}:winerror={winerror}"
        )
    return child


class TrustedAncestorChain:
    """Owns every volume/ancestor handle until explicitly closed."""

    def __init__(self, handles, identities):
        self.handles = tuple(handles)
        self.identities = tuple(identities)
        self._closed = False

    @property
    def leaf_handle(self):
        if self._closed or not self.handles:
            raise AncestorWalkError("ancestor_chain_closed")
        return self.handles[-1]

    def close(self):
        if self._closed:
            return
        _, kernel = _native()
        errors = []
        for handle in reversed(self.handles):
            if not kernel.CloseHandle(handle):
                errors.append(ctypes.get_last_error())
        self._closed = True
        if errors:
            raise AncestorWalkError(f"ancestor_handle_close_failed:{errors}")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()


def open_trusted_ancestor_chain(
    broker_root_path: str,
    *,
    w14_impersonation_token_handle,
    worker_impersonation_token_handle,
    worker_sid: str,
) -> TrustedAncestorChain:
    """Walk from volume root using only handle-relative opens.

    Both real impersonation-token handles are mandatory: W14 first, worker second.
    They must be SecurityImpersonation or SecurityDelegation tokens; primary
    tokens are rejected because AccessCheck requires an impersonation token.
    The leaf must also match the fixed broker namespace DACL profile. The caller
    retains this chain for the complete namespace transaction.
    """
    if os.name != "nt":
        raise AncestorWalkError("windows_only")
    tokens = (w14_impersonation_token_handle, worker_impersonation_token_handle)
    if any(not _valid_handle(token) for token in tokens) or w14_impersonation_token_handle == worker_impersonation_token_handle:
        raise AncestorWalkError("distinct_w14_and_worker_token_handles_required")
    from execution_host.windows_workspace_acl import (
        _validate_sid,
        _verify_handle_profile,
        build_broker_namespace_dacl_sddl,
    )
    try:
        worker_sid = _validate_sid(worker_sid)
    except Exception as exc:
        raise AncestorWalkError("worker_sid_invalid") from exc
    root_path, components = parse_broker_root_path(broker_root_path)
    _, kernel = _native()
    root = kernel.CreateFileW(
        root_path,
        _READ_CONTROL | _FILE_READ_ATTRIBUTES | _FILE_LIST_DIRECTORY | _FILE_TRAVERSE | _SYNCHRONIZE,
        _FILE_SHARE_READ_WRITE, None, 3,
        0x02000000 | 0x00200000, None,
    )
    if not _valid_handle(root):
        raise _last_error("volume_root_open_failed")
    handles = [root]
    identities = []
    try:
        filesystem = ctypes.create_unicode_buffer(64)
        if not kernel.GetVolumeInformationW(
            root_path, None, 0, None, None, None, filesystem, len(filesystem)
        ):
            raise _last_error("volume_information_query_failed")
        if filesystem.value.upper() != "NTFS":
            raise AncestorWalkError("broker_volume_not_ntfs")
        volume, file_id = _verify_directory_identity(root)
        _verify_no_write_access(root, tokens, "<volume-root>")
        identities.append(AncestorIdentity("<volume-root>", volume, file_id))
        parent = root
        for component in components:
            child = _open_child_relative(parent, component)
            handles.append(child)
            child_volume, child_id = _verify_directory_identity(child, volume)
            _verify_no_write_access(child, tokens, component)
            identities.append(AncestorIdentity(component, child_volume, child_id))
            parent = child
        _verify_handle_profile(
            handles[-1], build_broker_namespace_dacl_sddl(worker_sid)
        )
        return TrustedAncestorChain(handles, identities)
    except Exception:
        for handle in reversed(handles):
            kernel.CloseHandle(handle)
        raise
