from __future__ import annotations

"""Low-level exclusive evidence-file creation beneath a pinned Windows HANDLE.

This module is only a native primitive. It does not authenticate the parent
handle, policy, security descriptor, or caller. Production use is forbidden
until a trusted evidence-root verifier supplies those objects and retains the
root handle for the complete write/finalize lifecycle.
"""

import ctypes
import os
import re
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
        _GENERIC_WRITE | _SYNCHRONIZE | _FILE_READ_ATTRIBUTES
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
