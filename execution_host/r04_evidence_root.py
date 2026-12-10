from __future__ import annotations

"""Native Evidence Root verifier built on pinned, no-follow ancestor handles.

This verifies a fixed local NTFS evidence root and retains all ancestor handles.
It is a source-stage primitive: caller token provenance and machine policy must
be established by a separate trusted broker boundary before production use.
"""

import ctypes
import os
from ctypes import wintypes
from dataclasses import dataclass

from execution_host.windows_ancestor_walker import (
    AncestorWalkError,
    TrustedAncestorChain,
    _FILE_ATTRIBUTE_DIRECTORY,
    _FILE_ATTRIBUTE_REPARSE_POINT,
    _FILE_ATTRIBUTE_TAG_INFO,
    _FILE_ATTRIBUTE_TAG_INFO_CLASS,
    _FILE_ID_INFO,
    _FILE_ID_INFO_CLASS,
    _GENERIC_MAPPING,
    _OWNER_SECURITY_INFORMATION,
    _DACL_SECURITY_INFORMATION,
    _SE_FILE_OBJECT,
    _native,
    _open_child_relative,
    _verify_directory_identity,
    _verify_no_write_access,
    _require_impersonation_token,
    parse_broker_root_path,
)


class EvidenceRootError(RuntimeError):
    """Evidence root validation failed closed."""


@dataclass(frozen=True)
class EvidenceRootIdentity:
    volume_serial: int
    file_id: bytes
    owner_sid: str
    dacl_protected: bool


class VerifiedEvidenceRoot:
    """Owns the pinned ancestor chain and a separately authorized create handle."""

    def __init__(self, chain: TrustedAncestorChain, writer_handle: int, identity: EvidenceRootIdentity):
        self._chain = chain
        self._writer_handle = writer_handle
        self.identity = identity
        self._closed = False

    @property
    def directory_handle(self) -> int:
        """Handle opened with FILE_ADD_FILE against the verified leaf identity."""
        if self._closed:
            raise EvidenceRootError("evidence_root_lease_closed")
        return int(self._writer_handle)

    @property
    def identities(self):
        if self._closed:
            raise EvidenceRootError("evidence_root_lease_closed")
        return self._chain.identities

    def close(self):
        if self._closed:
            return
        self._closed = True
        errors = []
        if self._writer_handle:
            if not _native()[1].CloseHandle(wintypes.HANDLE(self._writer_handle)):
                errors.append(f"writer_handle_close_failed_{ctypes.get_last_error()}")
            self._writer_handle = 0
        try:
            self._chain.close()
        except Exception as exc:
            errors.append(str(exc))
        if errors:
            raise EvidenceRootError("evidence_root_close_failed:" + ";".join(errors))

    def __enter__(self):
        if self._closed:
            raise EvidenceRootError("evidence_root_lease_closed")
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()


def _security_apis():
    _, kernel = _native()
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    advapi.GetSecurityInfo.argtypes = [
        wintypes.HANDLE, ctypes.c_int, wintypes.DWORD,
        ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    advapi.GetSecurityInfo.restype = wintypes.DWORD
    advapi.GetSecurityDescriptorControl.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(wintypes.WORD), ctypes.POINTER(wintypes.DWORD)
    ]
    advapi.GetSecurityDescriptorControl.restype = wintypes.BOOL
    advapi.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
    advapi.ConvertSidToStringSidW.restype = wintypes.BOOL
    return kernel, advapi


def _verify_leaf_security(handle, expected_owner_sid: str) -> tuple[str, bool]:
    kernel, advapi = _security_apis()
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
        raise EvidenceRootError(f"evidence_root_security_query_failed_winerror_{result}")
    owner_string = ctypes.c_void_p()
    try:
        if not owner.value or not dacl.value:
            raise EvidenceRootError("evidence_root_owner_or_dacl_missing")
        if not advapi.ConvertSidToStringSidW(owner, ctypes.byref(owner_string)):
            raise EvidenceRootError(f"evidence_root_owner_sid_conversion_failed_{ctypes.get_last_error()}")
        actual_owner = ctypes.wstring_at(owner_string.value)
        if actual_owner != expected_owner_sid:
            raise EvidenceRootError("evidence_root_owner_sid_mismatch")
        control = wintypes.WORD()
        revision = wintypes.DWORD()
        if not advapi.GetSecurityDescriptorControl(
            descriptor, ctypes.byref(control), ctypes.byref(revision)
        ):
            raise EvidenceRootError(f"evidence_root_security_control_query_failed_{ctypes.get_last_error()}")
        protected = bool(control.value & 0x1000)  # SE_DACL_PROTECTED
        if not protected:
            raise EvidenceRootError("evidence_root_dacl_not_protected")
        return actual_owner, protected
    finally:
        if owner_string.value:
            kernel.LocalFree(owner_string)
        if descriptor.value:
            kernel.LocalFree(descriptor)


def _verify_broker_write_access(handle, broker_token: int) -> None:
    _, advapi = _security_apis()
    advapi.AccessCheck.argtypes = [
        ctypes.c_void_p, wintypes.HANDLE, wintypes.DWORD,
        ctypes.POINTER(_GENERIC_MAPPING), ctypes.c_void_p,
        ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD),
        ctypes.POINTER(wintypes.BOOL),
    ]
    advapi.AccessCheck.restype = wintypes.BOOL
    _require_impersonation_token(advapi, broker_token)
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
        raise EvidenceRootError(f"evidence_root_access_query_failed_winerror_{result}")
    try:
        mapping = _GENERIC_MAPPING(0x00120089, 0x00120116, 0x001200A0, 0x001F01FF)
        for right in (0x00000002, 0x00000004):  # add file / add subdirectory
            privilege_buffer = ctypes.create_string_buffer(1024)
            privilege_length = wintypes.DWORD(ctypes.sizeof(privilege_buffer))
            granted = wintypes.DWORD()
            status = wintypes.BOOL()
            ok = advapi.AccessCheck(
                descriptor, broker_token, right, ctypes.byref(mapping),
                privilege_buffer, ctypes.byref(privilege_length),
                ctypes.byref(granted), ctypes.byref(status),
            )
            if not ok:
                raise EvidenceRootError(f"evidence_root_broker_access_check_failed_{ctypes.get_last_error()}")
            if not status.value:
                raise EvidenceRootError(f"evidence_root_broker_write_access_missing_0x{right:08x}")
        for right in (0x00000010, 0x00000040, 0x00000100, 0x00010000, 0x00040000, 0x00080000):
            privilege_buffer = ctypes.create_string_buffer(1024)
            privilege_length = wintypes.DWORD(ctypes.sizeof(privilege_buffer))
            granted = wintypes.DWORD()
            status = wintypes.BOOL()
            ok = advapi.AccessCheck(
                descriptor, broker_token, right, ctypes.byref(mapping),
                privilege_buffer, ctypes.byref(privilege_length),
                ctypes.byref(granted), ctypes.byref(status),
            )
            if not ok:
                raise EvidenceRootError(f"evidence_root_broker_restriction_check_failed_{ctypes.get_last_error()}")
            if status.value:
                raise EvidenceRootError(f"evidence_root_broker_excessive_right_0x{right:08x}")
    finally:
        if descriptor.value:
            _native()[1].LocalFree(descriptor)


def _open_evidence_writer_directory_handle(parent_handle, leaf_name: str) -> int:
    """Open the already-verified leaf with FILE_ADD_FILE, relative to its pinned parent."""
    ntdll, _ = _native()
    class UnicodeString(ctypes.Structure):
        _fields_ = [
            ("Length", wintypes.USHORT),
            ("MaximumLength", wintypes.USHORT),
            ("Buffer", wintypes.LPWSTR),
        ]
    class ObjectAttributes(ctypes.Structure):
        _fields_ = [
            ("Length", wintypes.ULONG),
            ("RootDirectory", wintypes.HANDLE),
            ("ObjectName", ctypes.POINTER(UnicodeString)),
            ("Attributes", wintypes.ULONG),
            ("SecurityDescriptor", ctypes.c_void_p),
            ("SecurityQualityOfService", ctypes.c_void_p),
        ]
    class IoStatusBlock(ctypes.Structure):
        _fields_ = [("Status", ctypes.c_void_p), ("Information", ctypes.c_size_t)]

    ntdll.NtCreateFile.argtypes = [
        ctypes.POINTER(wintypes.HANDLE), wintypes.DWORD,
        ctypes.POINTER(ObjectAttributes), ctypes.POINTER(IoStatusBlock),
        ctypes.c_void_p, wintypes.ULONG, wintypes.ULONG, wintypes.ULONG,
        wintypes.ULONG, ctypes.c_void_p, wintypes.ULONG,
    ]
    ntdll.NtCreateFile.restype = ctypes.c_long
    ntdll.RtlNtStatusToDosError.argtypes = [ctypes.c_long]
    ntdll.RtlNtStatusToDosError.restype = wintypes.ULONG
    name_buffer = ctypes.create_unicode_buffer(leaf_name)
    name_bytes = len(leaf_name.encode("utf-16-le"))
    name = UnicodeString(name_bytes, name_bytes + 2, ctypes.cast(name_buffer, wintypes.LPWSTR))
    attributes = ObjectAttributes(
        ctypes.sizeof(ObjectAttributes), wintypes.HANDLE(parent_handle),
        ctypes.pointer(name), 0x40 | 0x1000, None, None,
    )
    io_status = IoStatusBlock()
    opened = wintypes.HANDLE()
    desired_access = (
        0x00000002 | 0x00000020 | 0x00020000 | 0x00000080
        | 0x00000001 | 0x00100000
    )
    status = ntdll.NtCreateFile(
        ctypes.byref(opened), desired_access, ctypes.byref(attributes),
        ctypes.byref(io_status), None, 0, 0x00000003, 1,
        0x00000001 | 0x00200000 | 0x00000020, None, 0,
    )
    if status < 0:
        error = int(ntdll.RtlNtStatusToDosError(status))
        raise EvidenceRootError(f"evidence_root_writer_handle_open_failed_{error}")
    if not opened.value:
        raise EvidenceRootError("evidence_root_writer_handle_null")
    return int(opened.value)


def open_verified_evidence_root(
    evidence_root_path: str,
    *,
    broker_impersonation_token_handle: int,
    w14_impersonation_token_handle: int,
    worker_impersonation_token_handle: int,
    expected_volume_serial: int,
    expected_owner_sid: str = "S-1-5-18",
) -> VerifiedEvidenceRoot:
    """Pin and verify the evidence root; no path-based writes are performed."""
    if os.name != "nt":
        raise EvidenceRootError("windows_only")
    tokens = (
        broker_impersonation_token_handle,
        w14_impersonation_token_handle,
        worker_impersonation_token_handle,
    )
    if any(not token or token == wintypes.HANDLE(-1).value for token in tokens):
        raise EvidenceRootError("three_distinct_impersonation_tokens_required")
    if len(set(int(t) for t in tokens)) != 3:
        raise EvidenceRootError("three_distinct_impersonation_tokens_required")
    if expected_owner_sid != "S-1-5-18":
        raise EvidenceRootError("only_system_owned_evidence_root_profile_supported")
    if isinstance(expected_volume_serial, bool) or not isinstance(expected_volume_serial, int) or expected_volume_serial <= 0:
        raise EvidenceRootError("trusted_expected_volume_serial_required")
    try:
        root_path, components = parse_broker_root_path(evidence_root_path)
    except AncestorWalkError as exc:
        raise EvidenceRootError(f"evidence_root_path_rejected:{exc}") from exc
    ntdll, kernel = _native()
    filesystem_name = ctypes.create_unicode_buffer(64)
    if not kernel.GetVolumeInformationW(
        root_path, None, 0, None, None, None,
        filesystem_name, len(filesystem_name),
    ):
        raise EvidenceRootError(f"evidence_volume_filesystem_query_failed_{ctypes.get_last_error()}")
    if filesystem_name.value.upper() != "NTFS":
        raise EvidenceRootError("evidence_volume_must_be_ntfs")
    root = kernel.CreateFileW(
        root_path, 0x00020000 | 0x0080 | 0x0001 | 0x0020 | 0x00100000,
        0x3, None, 3, 0x02000000 | 0x00200000, None,
    )
    if not root or root == wintypes.HANDLE(-1).value:
        raise EvidenceRootError(f"evidence_volume_root_open_failed_{ctypes.get_last_error()}")
    handles = [root]
    identities = []
    chain = None
    writer_handle = 0
    try:
        volume, _ = _verify_directory_identity(root)
        _verify_no_write_access(
            root,
            (w14_impersonation_token_handle, worker_impersonation_token_handle),
            "volume_root",
        )
        for component in components:
            child = _open_child_relative(handles[-1], component)
            handles.append(child)
            current_volume, file_id = _verify_directory_identity(child, volume)
            identities.append(type("EvidenceAncestorIdentity", (), {
                "component": component, "volume_serial": current_volume, "file_id": file_id
            })())
            _verify_leaf_security(child, expected_owner_sid)
            _verify_no_write_access(
                child,
                (w14_impersonation_token_handle, worker_impersonation_token_handle),
                component,
            )
        if volume != expected_volume_serial:
            raise EvidenceRootError("evidence_root_volume_serial_mismatch")
        owner_sid, protected = _verify_leaf_security(handles[-1], expected_owner_sid)
        _verify_broker_write_access(handles[-1], broker_impersonation_token_handle)
        # The ancestor walker deliberately opens read/traverse handles only.
        # Re-open the exact leaf relative to its still-pinned parent with the
        # minimum FILE_ADD_FILE right required by the exclusive evidence writer.
        writer_handle = _open_evidence_writer_directory_handle(handles[-2], components[-1])
        writer_volume, writer_file_id = _verify_directory_identity(writer_handle, volume)
        if writer_volume != volume or writer_file_id != identities[-1].file_id:
            raise EvidenceRootError("evidence_root_writer_handle_identity_mismatch")
        _verify_leaf_security(writer_handle, expected_owner_sid)
        chain = TrustedAncestorChain(handles, identities)
        identity = EvidenceRootIdentity(
            volume_serial=volume,
            file_id=identities[-1].file_id,
            owner_sid=owner_sid,
            dacl_protected=protected,
        )
        return VerifiedEvidenceRoot(chain, writer_handle, identity)
    except Exception as exc:
        if writer_handle:
            try:
                kernel.CloseHandle(wintypes.HANDLE(writer_handle))
            except Exception:
                pass
        for handle in reversed(handles):
            try:
                kernel.CloseHandle(handle)
            except Exception:
                pass
        if isinstance(exc, EvidenceRootError):
            raise
        if isinstance(exc, AncestorWalkError):
            raise EvidenceRootError(f"evidence_root_ancestor_validation_failed:{exc}") from exc
        raise EvidenceRootError(f"evidence_root_validation_failed:{exc}") from exc
