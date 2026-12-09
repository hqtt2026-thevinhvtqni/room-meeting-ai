"""W14 client for the fixed authenticated W10 local Named Pipe."""
from __future__ import annotations

import ctypes
import json
import re
import struct
from ctypes import wintypes
from typing import Any

PIPE_NAME = r"\\.\pipe\ROOMHOP.W10.EXEC.V1"
MAX_MESSAGE_BYTES = 64 * 1024
GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
OPEN_EXISTING = 3
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
TOKEN_QUERY = 0x0008
TOKEN_USER = 1
TOKEN_TYPE = 8
TOKEN_PRIMARY = 1


class W10PipeError(RuntimeError):
    pass


class W10PipeUnavailable(W10PipeError):
    """No pipe connection was established; no request bytes were sent."""


class W10PipeOutcomeUnknown(W10PipeError):
    """Request may have reached W10; caller must query receipt, never retry."""


class W10PipeIdentityRejected(W10PipeError):
    pass


def _apis():
    import os
    if os.name != "nt":
        raise W10PipeUnavailable("Windows Named Pipe transport is unavailable on this OS")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32.WaitNamedPipeW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD]
    kernel32.WaitNamedPipeW.restype = wintypes.BOOL
    kernel32.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.GetNamedPipeServerProcessId.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.ULONG)]
    kernel32.GetNamedPipeServerProcessId.restype = wintypes.BOOL
    kernel32.WriteFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    kernel32.WriteFile.restype = wintypes.BOOL
    kernel32.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    kernel32.ReadFile.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    advapi32.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    advapi32.OpenProcessToken.restype = wintypes.BOOL
    advapi32.GetTokenInformation.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    advapi32.GetTokenInformation.restype = wintypes.BOOL
    advapi32.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR)]
    advapi32.ConvertSidToStringSidW.restype = wintypes.BOOL
    return kernel32, advapi32


def _process_sid(pid: int, kernel32, advapi32) -> str:
    process = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not process:
        raise W10PipeIdentityRejected("cannot open W10 server process token")
    token = wintypes.HANDLE()
    try:
        if not advapi32.OpenProcessToken(process, TOKEN_QUERY, ctypes.byref(token)):
            raise W10PipeIdentityRejected("cannot open W10 server token")
        needed = wintypes.DWORD()
        advapi32.GetTokenInformation(token, TOKEN_USER, None, 0, ctypes.byref(needed))
        if needed.value <= 0 or needed.value > 65536:
            raise W10PipeIdentityRejected("invalid W10 server TokenUser buffer")
        buf = ctypes.create_string_buffer(needed.value)
        if not advapi32.GetTokenInformation(token, TOKEN_USER, buf, needed.value, ctypes.byref(needed)):
            raise W10PipeIdentityRejected("cannot query W10 server TokenUser")

        class SID_AND_ATTRIBUTES(ctypes.Structure):
            _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", wintypes.DWORD)]

        class TOKEN_USER_STRUCT(ctypes.Structure):
            _fields_ = [("User", SID_AND_ATTRIBUTES)]

        token_user = ctypes.cast(buf, ctypes.POINTER(TOKEN_USER_STRUCT)).contents
        token_type = wintypes.DWORD()
        returned = wintypes.DWORD()
        if not advapi32.GetTokenInformation(token, TOKEN_TYPE, ctypes.byref(token_type), ctypes.sizeof(token_type), ctypes.byref(returned)):
            raise W10PipeIdentityRejected("cannot query W10 server token type")
        if token_type.value != TOKEN_PRIMARY:
            raise W10PipeIdentityRejected("W10 server must use a primary process token")
        sid = wintypes.LPWSTR()
        if not advapi32.ConvertSidToStringSidW(token_user.User.Sid, ctypes.byref(sid)):
            raise W10PipeIdentityRejected("cannot convert W10 server SID")
        try:
            return str(sid.value)
        finally:
            kernel32.LocalFree(ctypes.cast(sid, ctypes.c_void_p))
    finally:
        if token:
            kernel32.CloseHandle(token)
        kernel32.CloseHandle(process)


def _encode(payload: dict[str, Any]) -> bytes:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if not raw or len(raw) > MAX_MESSAGE_BYTES:
        raise W10PipeError("W10 request exceeds protocol limit")
    return struct.pack("<I", len(raw)) + raw


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate response key")
        result[key] = value
    return result


def _decode(frame: bytes) -> dict[str, Any]:
    if len(frame) < 4:
        raise W10PipeOutcomeUnknown("truncated W10 response frame")
    length = struct.unpack("<I", frame[:4])[0]
    if length <= 0 or length > MAX_MESSAGE_BYTES or len(frame) != length + 4:
        raise W10PipeOutcomeUnknown("invalid W10 response frame")
    try:
        value = json.loads(frame[4:].decode("utf-8"), object_pairs_hook=_unique_pairs)
    except (UnicodeError, json.JSONDecodeError, ValueError):
        raise W10PipeOutcomeUnknown("invalid W10 response JSON") from None
    if type(value) is not dict:
        raise W10PipeOutcomeUnknown("W10 response must be an object")
    return value


class W10NamedPipeClient:
    def __init__(self, expected_server_sid: str, *, timeout_ms: int = 3000):
        if not isinstance(expected_server_sid, str) or not expected_server_sid.startswith("S-1-"):
            raise W10PipeIdentityRejected("configured W10 service SID is required")
        self.expected_server_sid = expected_server_sid
        self.timeout_ms = int(timeout_ms)

    def send(self, envelope: dict[str, Any]) -> dict[str, Any]:
        expected = {
            "schema_version", "execution_id", "grant_ref", "claim_ref", "work_id",
            "operation", "params", "nonce", "expires_at", "source_sha256",
            "policy_revision", "request_sha256", "lease_attestation",
        }
        if type(envelope) is not dict or set(envelope) != expected:
            raise W10PipeError("W10 execution envelope schema invalid")
        if envelope["operation"] != "browser.observe.blank.v1" or envelope["params"] != {}:
            raise W10PipeError("W10 operation is not allow-listed")
        framed = _encode(envelope)
        kernel32, advapi32 = _apis()
        if not kernel32.WaitNamedPipeW(PIPE_NAME, self.timeout_ms):
            raise W10PipeUnavailable("W10 Named Pipe is unavailable")
        pipe = kernel32.CreateFileW(
            PIPE_NAME, GENERIC_READ | GENERIC_WRITE, 0, None, OPEN_EXISTING, 0, None,
        )
        if not pipe or pipe == INVALID_HANDLE_VALUE:
            raise W10PipeUnavailable("cannot open W10 Named Pipe")
        sent = False
        try:
            pid = wintypes.ULONG()
            if not kernel32.GetNamedPipeServerProcessId(pipe, ctypes.byref(pid)):
                raise W10PipeIdentityRejected("cannot identify W10 pipe server process")
            actual_sid = _process_sid(int(pid.value), kernel32, advapi32)
            if actual_sid != self.expected_server_sid:
                raise W10PipeIdentityRejected("W10 service SID mismatch")
            written = wintypes.DWORD()
            out = ctypes.create_string_buffer(framed)
            if not kernel32.WriteFile(pipe, out, len(framed), ctypes.byref(written), None) or written.value != len(framed):
                raise W10PipeOutcomeUnknown("W10 request write outcome unknown")
            sent = True
            buffer = ctypes.create_string_buffer(MAX_MESSAGE_BYTES + 4)
            read = wintypes.DWORD()
            if not kernel32.ReadFile(pipe, buffer, len(buffer), ctypes.byref(read), None):
                raise W10PipeOutcomeUnknown("W10 response read outcome unknown")
            response = _decode(buffer.raw[:read.value])
            status = response.get("status")
            if status not in {"COMPLETED", "REPLAY", "IN_DOUBT", "BLOCKED"}:
                raise W10PipeOutcomeUnknown("W10 response status is unknown")
            receipt = response.get("receipt")
            if status in {"COMPLETED", "REPLAY", "IN_DOUBT"}:
                if (
                    not isinstance(receipt, dict)
                    or receipt.get("execution_id") != envelope["execution_id"]
                    or receipt.get("request_sha256") != envelope["request_sha256"]
                ):
                    raise W10PipeOutcomeUnknown("W10 receipt does not bind to request")
            return response
        except W10PipeOutcomeUnknown:
            raise
        except W10PipeIdentityRejected:
            raise
        except Exception as exc:
            if sent:
                raise W10PipeOutcomeUnknown("W10 pipe outcome unknown") from exc
            raise W10PipeUnavailable("W10 pipe request not sent") from exc
        finally:
            kernel32.CloseHandle(pipe)
