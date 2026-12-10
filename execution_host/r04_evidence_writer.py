from __future__ import annotations

"""Low-level exclusive evidence-file creation beneath a pinned Windows HANDLE.

This module is only a native primitive. It does not authenticate the parent
handle, policy, security descriptor, or caller. Production use is forbidden
until a trusted evidence-root verifier supplies those objects and retains the
root handle for the complete write/finalize lifecycle.
"""

import ctypes
import hashlib
import os
import re
from dataclasses import dataclass
from ctypes import wintypes


class EvidenceWriterError(RuntimeError):
    """Evidence creation failed closed."""


_FILE_CREATE = 2
_FILE_NON_DIRECTORY_FILE = 0x00000040
_FILE_SYNCHRONOUS_IO_NONALERT = 0x00000020
_FILE_OPEN_REPARSE_POINT = 0x00200000
_FILE_ATTRIBUTE_NORMAL = 0x80
_FILE_SHARE_READ = 0x1
_OBJ_CASE_INSENSITIVE = 0x40
_OBJ_DONT_REPARSE = 0x1000
_GENERIC_WRITE = 0x40000000
_SYNCHRONIZE = 0x00100000
_FILE_READ_ATTRIBUTES = 0x80
_FILE_WRITE_DATA = 0x2
_FILE_WRITE_ATTRIBUTES = 0x100
_FILE_WRITE_EA = 0x10
_FILE_APPEND_DATA = 0x4
_FILE_READ_DATA = 0x1
_FILE_ID_INFO_CLASS = 18


class _FILE_ID_INFO(ctypes.Structure):
    _fields_ = [
        ("VolumeSerialNumber", ctypes.c_ulonglong),
        ("FileId", ctypes.c_ubyte * 16),
    ]


@dataclass(frozen=True)
class EvidenceFileReceipt:
    volume_serial: int
    file_id: bytes
    size: int
    sha256: str
    owner_sid: str
    dacl_protected: bool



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


def validate_evidence_leaf_name(name: str) -> str:
    """Accept one canonical leaf only; never normalize caller input."""
    if not isinstance(name, str) or not name or "\x00" in name:
        raise EvidenceWriterError("evidence_leaf_name_invalid")
    if len(name) > 180 or name in {".", ".."}:
        raise EvidenceWriterError("evidence_leaf_name_invalid")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,179}", name):
        raise EvidenceWriterError("evidence_leaf_name_not_canonical")
    if name.endswith(".") or name.split(".", 1)[0].upper() in (
        {"CON", "PRN", "AUX", "NUL"}
        | {f"{p}{n}" for p in ("COM", "LPT") for n in range(1, 10)}
    ):
        raise EvidenceWriterError("evidence_leaf_name_reserved")
    return name


def create_exclusive_evidence_file(
    parent_directory_handle: int,
    leaf_name: str,
    *,
    security_descriptor: bytes,
) -> int:
    """Create a new file relative to an already-pinned trusted directory HANDLE.

    FILE_CREATE guarantees collision rejection (no replace/truncate). The
    caller must provide a security descriptor from authenticated machine
    policy and must retain/validate the parent handle. This function cannot
    establish either trust property itself.
    """
    leaf = validate_evidence_leaf_name(leaf_name)
    if os.name != "nt":
        raise EvidenceWriterError("windows_only")
    if isinstance(parent_directory_handle, bool) or not isinstance(parent_directory_handle, int) or parent_directory_handle in (0, -1):
        raise EvidenceWriterError("pinned_parent_handle_required")
    if not isinstance(security_descriptor, bytes) or not security_descriptor:
        raise EvidenceWriterError("trusted_security_descriptor_required")

    ntdll = ctypes.WinDLL("ntdll", use_last_error=True)
    ntdll.NtCreateFile.argtypes = [
        ctypes.POINTER(wintypes.HANDLE), wintypes.DWORD,
        ctypes.POINTER(_OBJECT_ATTRIBUTES), ctypes.POINTER(_IO_STATUS_BLOCK),
        ctypes.c_void_p, wintypes.ULONG, wintypes.ULONG, wintypes.ULONG,
        wintypes.ULONG, ctypes.c_void_p, wintypes.ULONG,
    ]
    ntdll.NtCreateFile.restype = ctypes.c_long
    ntdll.RtlNtStatusToDosError.argtypes = [ctypes.c_long]
    ntdll.RtlNtStatusToDosError.restype = wintypes.ULONG

    name_buffer = ctypes.create_unicode_buffer(leaf)
    unicode_name = _UNICODE_STRING(
        len(leaf) * 2, (len(leaf) + 1) * 2, ctypes.cast(name_buffer, wintypes.LPWSTR)
    )
    root = wintypes.HANDLE(parent_directory_handle)
    sd_buffer = ctypes.create_string_buffer(security_descriptor)
    attributes = _OBJECT_ATTRIBUTES(
        ctypes.sizeof(_OBJECT_ATTRIBUTES), root,
        ctypes.pointer(unicode_name), _OBJ_CASE_INSENSITIVE | _OBJ_DONT_REPARSE,
        ctypes.cast(sd_buffer, ctypes.c_void_p), None
    )
    io_status = _IO_STATUS_BLOCK()
    result_handle = wintypes.HANDLE()
    desired_access = (
        _GENERIC_WRITE | _SYNCHRONIZE | _FILE_READ_ATTRIBUTES | _FILE_READ_DATA
        | _FILE_WRITE_DATA | _FILE_APPEND_DATA | _FILE_WRITE_ATTRIBUTES | _FILE_WRITE_EA
    )
    status = ntdll.NtCreateFile(
        ctypes.byref(result_handle), desired_access,
        ctypes.byref(attributes), ctypes.byref(io_status), None,
        _FILE_ATTRIBUTE_NORMAL, _FILE_SHARE_READ, _FILE_CREATE,
        _FILE_NON_DIRECTORY_FILE | _FILE_OPEN_REPARSE_POINT | _FILE_SYNCHRONOUS_IO_NONALERT,
        None, 0
    )
    if status < 0:
        error = int(ntdll.RtlNtStatusToDosError(status))
        raise EvidenceWriterError(f"exclusive_evidence_create_failed_winerror_{error}")
    if not result_handle.value:
        raise EvidenceWriterError("exclusive_evidence_create_returned_null_handle")
    return int(result_handle.value)



def finalize_evidence_file_handle(
    file_handle: int,
    *,
    expected_owner_sid: str = "S-1-5-18",
) -> EvidenceFileReceipt:
    """Flush and hash the already-open file HANDLE; never reopen by path.

    The caller retains the handle until the durable run manifest references
    this receipt. This validates owner and protected-DACL state, not an exact
    approved ACE matrix; that remains a machine-policy integration requirement.
    """
    if os.name != "nt":
        raise EvidenceWriterError("windows_only")
    if isinstance(file_handle, bool) or not isinstance(file_handle, int) or file_handle in (0, -1):
        raise EvidenceWriterError("evidence_file_handle_required")
    if expected_owner_sid != "S-1-5-18":
        raise EvidenceWriterError("only_system_owned_evidence_file_profile_supported")

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel.FlushFileBuffers.argtypes = [wintypes.HANDLE]
    kernel.FlushFileBuffers.restype = wintypes.BOOL
    kernel.GetFileSizeEx.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_longlong)]
    kernel.GetFileSizeEx.restype = wintypes.BOOL
    kernel.SetFilePointerEx.argtypes = [
        wintypes.HANDLE, ctypes.c_longlong, ctypes.POINTER(ctypes.c_longlong), wintypes.DWORD
    ]
    kernel.SetFilePointerEx.restype = wintypes.BOOL
    kernel.ReadFile.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p
    ]
    kernel.ReadFile.restype = wintypes.BOOL
    kernel.GetFileInformationByHandleEx.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD
    ]
    kernel.GetFileInformationByHandleEx.restype = wintypes.BOOL
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p

    handle = wintypes.HANDLE(file_handle)
    if not kernel.FlushFileBuffers(handle):
        raise EvidenceWriterError(f"evidence_flush_failed_{ctypes.get_last_error()}")
    size_value = ctypes.c_longlong()
    if not kernel.GetFileSizeEx(handle, ctypes.byref(size_value)):
        raise EvidenceWriterError(f"evidence_size_query_failed_{ctypes.get_last_error()}")
    if size_value.value < 0:
        raise EvidenceWriterError("evidence_size_invalid")

    file_identity = _FILE_ID_INFO()
    if not kernel.GetFileInformationByHandleEx(
        handle, _FILE_ID_INFO_CLASS, ctypes.byref(file_identity), ctypes.sizeof(file_identity)
    ):
        raise EvidenceWriterError(f"evidence_file_identity_query_failed_{ctypes.get_last_error()}")

    owner = ctypes.c_void_p()
    dacl = ctypes.c_void_p()
    descriptor = ctypes.c_void_p()
    advapi.GetSecurityInfo.argtypes = [
        wintypes.HANDLE, ctypes.c_int, wintypes.DWORD,
        ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    advapi.GetSecurityInfo.restype = wintypes.DWORD
    advapi.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
    advapi.ConvertSidToStringSidW.restype = wintypes.BOOL
    advapi.GetSecurityDescriptorControl.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(wintypes.WORD), ctypes.POINTER(wintypes.DWORD)
    ]
    advapi.GetSecurityDescriptorControl.restype = wintypes.BOOL
    result = advapi.GetSecurityInfo(
        handle, 1, 0x1 | 0x4, ctypes.byref(owner), None,
        ctypes.byref(dacl), None, ctypes.byref(descriptor)
    )
    if result:
        raise EvidenceWriterError(f"evidence_security_query_failed_{result}")
    owner_text = ctypes.c_void_p()
    try:
        if not owner.value or not dacl.value:
            raise EvidenceWriterError("evidence_owner_or_dacl_missing")
        if not advapi.ConvertSidToStringSidW(owner, ctypes.byref(owner_text)):
            raise EvidenceWriterError(f"evidence_owner_sid_conversion_failed_{ctypes.get_last_error()}")
        actual_owner = ctypes.wstring_at(owner_text.value)
        if actual_owner != expected_owner_sid:
            raise EvidenceWriterError("evidence_owner_sid_mismatch")
        control = wintypes.WORD()
        revision = wintypes.DWORD()
        if not advapi.GetSecurityDescriptorControl(
            descriptor, ctypes.byref(control), ctypes.byref(revision)
        ):
            raise EvidenceWriterError(f"evidence_security_control_query_failed_{ctypes.get_last_error()}")
        protected = bool(control.value & 0x1000)
        if not protected:
            raise EvidenceWriterError("evidence_dacl_not_protected")
    finally:
        if owner_text.value:
            kernel.LocalFree(owner_text)
        if descriptor.value:
            kernel.LocalFree(descriptor)

    if not kernel.SetFilePointerEx(handle, 0, None, 0):
        raise EvidenceWriterError(f"evidence_seek_failed_{ctypes.get_last_error()}")
    digest = hashlib.sha256()
    remaining = size_value.value
    buffer_size = 1024 * 1024
    buffer = ctypes.create_string_buffer(buffer_size)
    while remaining:
        request = min(buffer_size, remaining)
        received = wintypes.DWORD()
        if not kernel.ReadFile(handle, buffer, request, ctypes.byref(received), None):
            raise EvidenceWriterError(f"evidence_read_failed_{ctypes.get_last_error()}")
        if received.value == 0 or received.value > request:
            raise EvidenceWriterError("evidence_unexpected_eof_or_read_length")
        digest.update(buffer.raw[:received.value])
        remaining -= received.value
    if not kernel.SetFilePointerEx(handle, size_value.value, None, 0):
        raise EvidenceWriterError(f"evidence_restore_pointer_failed_{ctypes.get_last_error()}")

    return EvidenceFileReceipt(
        volume_serial=int(file_identity.VolumeSerialNumber),
        file_id=bytes(file_identity.FileId),
        size=int(size_value.value),
        sha256=digest.hexdigest(),
        owner_sid=actual_owner,
        dacl_protected=protected,
    )
