from __future__ import annotations

"""Handle-relative Windows directory creation primitive for R-04.

This is a low-level primitive only. The caller must supply a verified,
non-reparse directory handle on the intended NTFS volume and keep that handle
open for the transaction. This module never accepts or resolves a parent path.
It does not establish trust in the supplied handle, walk ancestors, provision
the broker root, create a restricted token, or authorize process launch.
"""

import ctypes
import os
import re
from ctypes import wintypes


class HandleRelativeNamespaceError(RuntimeError):
    """A handle-relative namespace operation failed closed."""


_FILE_CREATE = 2
_FILE_DIRECTORY_FILE = 0x00000001
_FILE_OPEN_REPARSE_POINT = 0x00200000
_FILE_SYNCHRONOUS_IO_NONALERT = 0x00000020
_FILE_SHARE_READ = 0x00000001
_FILE_READ_ATTRIBUTES = 0x00000080
_FILE_LIST_DIRECTORY = 0x00000001
_FILE_TRAVERSE = 0x00000020
_READ_CONTROL = 0x00020000
_SYNCHRONIZE = 0x00100000
_OBJ_CASE_INSENSITIVE = 0x00000040
_OBJ_DONT_REPARSE = 0x00001000
_FILE_ATTRIBUTE_TAG_INFO_CLASS = 9
_FILE_ATTRIBUTE_DIRECTORY = 0x10
_FILE_ATTRIBUTE_REPARSE_POINT = 0x400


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
    # The first slot is pointer-sized to preserve native alignment on x64.
    _fields_ = [("Status", ctypes.c_void_p), ("Information", ctypes.c_size_t)]


class _FILE_ATTRIBUTE_TAG_INFO(ctypes.Structure):
    _fields_ = [
        ("FileAttributes", wintypes.DWORD),
        ("ReparseTag", wintypes.DWORD),
    ]


class _FILE_ID_INFO(ctypes.Structure):
    _fields_ = [
        ("VolumeSerialNumber", ctypes.c_ulonglong),
        ("FileId", ctypes.c_ubyte * 16),
    ]


_FILE_ID_INFO_CLASS = 18


def validate_relative_directory_name(name: str) -> str:
    """Validate exactly one inert UTF-16 component (no path parsing)."""
    if (
        not isinstance(name, str)
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", name)
        or name in {".", ".."}
        or name.endswith((".", " "))
        or len(name.encode("utf-16-le")) > 510
    ):
        raise HandleRelativeNamespaceError("relative_child_name_invalid")
    return name


def _native_apis():
    if os.name != "nt":
        raise HandleRelativeNamespaceError("windows_only")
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
    kernel.GetFileInformationByHandleEx.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
    ]
    kernel.GetFileInformationByHandleEx.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    return ntdll, kernel


def _verify_plain_directory(handle) -> None:
    _, kernel = _native_apis()
    info = _FILE_ATTRIBUTE_TAG_INFO()
    if not kernel.GetFileInformationByHandleEx(
        handle, _FILE_ATTRIBUTE_TAG_INFO_CLASS,
        ctypes.byref(info), ctypes.sizeof(info),
    ):
        raise HandleRelativeNamespaceError(
            f"created_directory_attribute_query_failed:winerror={ctypes.get_last_error()}"
        )
    if not (info.FileAttributes & _FILE_ATTRIBUTE_DIRECTORY):
        raise HandleRelativeNamespaceError("created_object_not_directory")
    if info.FileAttributes & _FILE_ATTRIBUTE_REPARSE_POINT:
        raise HandleRelativeNamespaceError("created_object_is_reparse_point")


def _volume_serial(handle) -> int:
    _, kernel = _native_apis()
    info = _FILE_ID_INFO()
    if not kernel.GetFileInformationByHandleEx(
        handle, _FILE_ID_INFO_CLASS, ctypes.byref(info), ctypes.sizeof(info)
    ):
        raise HandleRelativeNamespaceError(
            f"file_id_info_query_failed:winerror={ctypes.get_last_error()}"
        )
    return int(info.VolumeSerialNumber)


class CreatedDirectoryHandle:
    """Owns the verified child handle; caller must close it after its lease."""

    def __init__(self, handle, *, child_name: str):
        self.handle = handle
        self.child_name = child_name
        self._closed = False

    def close(self) -> None:
        if not self._closed:
            _, kernel = _native_apis()
            if not kernel.CloseHandle(self.handle):
                raise HandleRelativeNamespaceError(
                    f"created_directory_close_failed:winerror={ctypes.get_last_error()}"
                )
            self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()


def create_directory_relative(
    verified_parent_handle,
    child_name: str,
    *,
    worker_sid: str,
    profile: str = "namespace",
) -> CreatedDirectoryHandle:
    """Create one child relative to a SYSTEM-owned protected namespace handle.

    The parent handle is never converted back to a path. It must already carry
    the exact broker namespace DACL and is held by the caller throughout the
    operation. The child DACL is generated internally from a fixed profile;
    callers cannot supply a permissive descriptor or expected profile.
    FILE_CREATE prevents opening/reusing an existing name. OBJ_DONT_REPARSE
    and FILE_OPEN_REPARSE_POINT request fail-closed no-reparse semantics.
    This does not prove how the parent handle was originally obtained; the
    broker root/ancestor walk must establish that separately.
    """
    name = validate_relative_directory_name(child_name)
    ntdll, _ = _native_apis()
    from execution_host.windows_workspace_acl import (
        WorkspaceAclError,
        _advapi,
        _current_user_is_system,
        _verify_handle_profile,
        _validate_sid,
        build_broker_namespace_dacl_sddl,
        build_output_root_dacl_sddl,
        build_protected_dacl_sddl,
    )
    try:
        worker_sid = _validate_sid(worker_sid)
    except WorkspaceAclError as exc:
        raise HandleRelativeNamespaceError("worker_sid_invalid") from exc
    if not _current_user_is_system():
        raise HandleRelativeNamespaceError("broker_must_run_as_local_system")
    if profile == "namespace":
        expected_sddl = build_broker_namespace_dacl_sddl(worker_sid)
    elif profile == "output":
        expected_sddl = build_output_root_dacl_sddl(worker_sid)
    elif profile == "snapshot":
        expected_sddl = build_protected_dacl_sddl(worker_sid, is_directory=True)
    else:
        raise HandleRelativeNamespaceError("child_security_profile_invalid")

    _verify_plain_directory(verified_parent_handle)
    parent_volume = _volume_serial(verified_parent_handle)
    # A caller cannot substitute an arbitrary parent handle: it must carry the
    # exact SYSTEM-owned protected namespace profile for this worker identity.
    _verify_handle_profile(
        verified_parent_handle, build_broker_namespace_dacl_sddl(worker_sid)
    )
    advapi = _advapi()
    descriptor = ctypes.c_void_p()
    if not advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
        expected_sddl, 1, ctypes.byref(descriptor), None
    ):
        raise HandleRelativeNamespaceError(
            f"child_security_descriptor_build_failed:winerror={ctypes.get_last_error()}"
        )

    name_buffer = ctypes.create_unicode_buffer(name)
    name_bytes = len(name.encode("utf-16-le"))
    unicode_name = _UNICODE_STRING(
        name_bytes, name_bytes + 2, ctypes.cast(name_buffer, wintypes.LPWSTR)
    )
    attributes = _OBJECT_ATTRIBUTES(
        ctypes.sizeof(_OBJECT_ATTRIBUTES),
        verified_parent_handle,
        ctypes.pointer(unicode_name),
        _OBJ_CASE_INSENSITIVE | _OBJ_DONT_REPARSE,
        descriptor,
        None,
    )
    io_status = _IO_STATUS_BLOCK()
    child_handle = wintypes.HANDLE()
    desired_access = (
        _READ_CONTROL | _FILE_READ_ATTRIBUTES | _FILE_LIST_DIRECTORY
        | _FILE_TRAVERSE | _SYNCHRONIZE
    )
    create_options = (
        _FILE_DIRECTORY_FILE | _FILE_OPEN_REPARSE_POINT
        | _FILE_SYNCHRONOUS_IO_NONALERT
    )
    try:
        status = ntdll.NtCreateFile(
            ctypes.byref(child_handle),
            desired_access,
            ctypes.byref(attributes),
            ctypes.byref(io_status),
            None,
            0,
            _FILE_SHARE_READ,
            _FILE_CREATE,
            create_options,
            None,
            0,
        )
        if status < 0:
            winerror = int(ntdll.RtlNtStatusToDosError(status))
            raise HandleRelativeNamespaceError(
                f"ntcreatefile_relative_create_failed:ntstatus=0x{status & 0xffffffff:08x}:winerror={winerror}"
            )
        _verify_plain_directory(child_handle)
        if _volume_serial(child_handle) != parent_volume:
            raise HandleRelativeNamespaceError("created_child_volume_mismatch")
        # Owner, protected DACL and exact ACE set are checked from the child
        # handle. The expected descriptor is generated here from the fixed
        # broker profile, not accepted as caller-provided policy.
        _verify_handle_profile(child_handle, expected_sddl)
        return CreatedDirectoryHandle(child_handle, child_name=name)
    except Exception:
        if child_handle:
            _, kernel = _native_apis()
            kernel.CloseHandle(child_handle)
        raise
    finally:
        _native_apis()[1].LocalFree(descriptor)
