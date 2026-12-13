"""OS-derived named-pipe peer observations for Windows-only acceptance.

This module is an observation primitive, not an authorization provider. It
obtains the client PID from the connected pipe, pins the process handle,
captures process/token metadata, impersonates the last pipe client message,
and always reverts. It does not decide whether the peer is the approved W14
service, verify image signatures, or authorize a Broker operation.
"""
from __future__ import annotations

import ctypes
import os
from ctypes import wintypes
from dataclasses import dataclass


TOKEN_QUERY = 0x0008
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
SYNCHRONIZE = 0x00100000
TOKEN_USER_CLASS = 1
TOKEN_SESSION_ID_CLASS = 12
ERROR_INSUFFICIENT_BUFFER = 122
ERROR_NO_TOKEN = 1008


class PipePeerObservationError(RuntimeError):
    pass


@dataclass(frozen=True)
class PipePeerObservation:
    client_pid: int
    process_creation_time_100ns: int
    process_image_path: str
    process_token_user_sid: str
    process_token_session_id: int
    impersonated_user_sid: str
    impersonated_session_id: int
    impersonation_reverted: bool
    image_provenance: str = "PATH_METADATA_ONLY_NOT_AUTHENTICATED"


class _FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD),
                ("dwHighDateTime", wintypes.DWORD)]


class _SID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", wintypes.DWORD)]


class _TOKEN_USER(ctypes.Structure):
    _fields_ = [("User", _SID_AND_ATTRIBUTES)]


def _require_windows() -> None:
    if os.name != "nt":
        raise PipePeerObservationError("windows_only")


def _error(code: str) -> PipePeerObservationError:
    return PipePeerObservationError(f"{code}:winerror={ctypes.get_last_error()}")


def _apis():
    _require_windows()
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)

    kernel.GetNamedPipeClientProcessId.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(wintypes.ULONG),
    ]
    kernel.GetNamedPipeClientProcessId.restype = wintypes.BOOL
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetProcessTimes.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(_FILETIME), ctypes.POINTER(_FILETIME),
        ctypes.POINTER(_FILETIME), ctypes.POINTER(_FILETIME),
    ]
    kernel.GetProcessTimes.restype = wintypes.BOOL
    kernel.GetProcessId.argtypes = [wintypes.HANDLE]
    kernel.GetProcessId.restype = wintypes.DWORD
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD),
    ]
    kernel.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel.GetCurrentThread.argtypes = []
    kernel.GetCurrentThread.restype = wintypes.HANDLE
    kernel.GetCurrentProcess.argtypes = []
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    kernel.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel.TerminateProcess.restype = wintypes.BOOL

    advapi.OpenProcessToken.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE),
    ]
    advapi.OpenProcessToken.restype = wintypes.BOOL
    advapi.OpenThreadToken.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL,
        ctypes.POINTER(wintypes.HANDLE),
    ]
    advapi.OpenThreadToken.restype = wintypes.BOOL
    advapi.GetTokenInformation.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
        wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
    ]
    advapi.GetTokenInformation.restype = wintypes.BOOL
    advapi.ConvertSidToStringSidW.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR),
    ]
    advapi.ConvertSidToStringSidW.restype = wintypes.BOOL
    advapi.ImpersonateNamedPipeClient.argtypes = [wintypes.HANDLE]
    advapi.ImpersonateNamedPipeClient.restype = wintypes.BOOL
    advapi.RevertToSelf.argtypes = []
    advapi.RevertToSelf.restype = wintypes.BOOL
    return kernel, advapi


def _token_sid_and_session(kernel, advapi, token) -> tuple[str, int]:
    needed = wintypes.DWORD()
    advapi.GetTokenInformation(
        token, TOKEN_USER_CLASS, None, 0, ctypes.byref(needed)
    )
    if ctypes.get_last_error() != ERROR_INSUFFICIENT_BUFFER or needed.value == 0:
        raise _error("token_user_size_failed")
    storage = ctypes.create_string_buffer(needed.value)
    if not advapi.GetTokenInformation(
        token, TOKEN_USER_CLASS, storage, needed.value, ctypes.byref(needed)
    ):
        raise _error("token_user_query_failed")
    token_user = ctypes.cast(storage, ctypes.POINTER(_TOKEN_USER)).contents
    sid_text = wintypes.LPWSTR()
    if not advapi.ConvertSidToStringSidW(
        token_user.User.Sid, ctypes.byref(sid_text)
    ):
        raise _error("token_user_sid_format_failed")
    try:
        sid = sid_text.value
    finally:
        kernel.LocalFree(ctypes.cast(sid_text, ctypes.c_void_p))

    session = wintypes.DWORD()
    returned = wintypes.DWORD()
    if not advapi.GetTokenInformation(
        token, TOKEN_SESSION_ID_CLASS, ctypes.byref(session),
        ctypes.sizeof(session), ctypes.byref(returned),
    ):
        raise _error("token_session_query_failed")
    return sid, int(session.value)


def observe_connected_pipe_client(pipe_handle) -> PipePeerObservation:
    """Observe the OS-reported peer after the server has read a client message.

    The caller must invoke this on the pipe-server thread after a successful
    ReadFile. ImpersonateNamedPipeClient applies to the last message read.
    """
    kernel, advapi = _apis()
    pid = wintypes.ULONG()
    if not kernel.GetNamedPipeClientProcessId(pipe_handle, ctypes.byref(pid)):
        raise _error("get_named_pipe_client_pid_failed")
    if pid.value == 0:
        raise PipePeerObservationError("named_pipe_client_pid_zero")

    process = kernel.OpenProcess(
        PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, False, pid.value
    )
    if not process:
        raise _error("open_pipe_client_process_failed")
    if int(kernel.GetProcessId(process)) != int(pid.value):
        kernel.CloseHandle(process)
        raise PipePeerObservationError("pipe_client_pid_handle_mismatch")
    process_token = wintypes.HANDLE()
    thread_token = wintypes.HANDLE()
    impersonating = False
    try:
        creation = _FILETIME()
        exit_time = _FILETIME()
        kernel_time = _FILETIME()
        user_time = _FILETIME()
        if not kernel.GetProcessTimes(
            process, ctypes.byref(creation), ctypes.byref(exit_time),
            ctypes.byref(kernel_time), ctypes.byref(user_time),
        ):
            raise _error("pipe_client_creation_time_failed")
        creation_value = (
            (int(creation.dwHighDateTime) << 32) | int(creation.dwLowDateTime)
        )
        if creation_value <= 0:
            raise PipePeerObservationError("pipe_client_creation_time_invalid")

        image_buffer = ctypes.create_unicode_buffer(32768)
        image_length = wintypes.DWORD(len(image_buffer))
        if not kernel.QueryFullProcessImageNameW(
            process, 0, image_buffer, ctypes.byref(image_length)
        ):
            raise _error("pipe_client_image_path_query_failed")
        image_path = image_buffer.value

        if not advapi.OpenProcessToken(
            process, TOKEN_QUERY, ctypes.byref(process_token)
        ):
            raise _error("open_pipe_client_process_token_failed")
        process_sid, process_session = _token_sid_and_session(
            kernel, advapi, process_token
        )
        current_pipe_pid = wintypes.ULONG()
        if (not kernel.GetNamedPipeClientProcessId(
                pipe_handle, ctypes.byref(current_pipe_pid))
                or int(current_pipe_pid.value) != int(pid.value)):
            raise PipePeerObservationError("pipe_client_pid_changed")
        if int(kernel.WaitForSingleObject(process, 0)) != 0x00000102:
            raise PipePeerObservationError("pipe_client_process_not_active")

        if not advapi.ImpersonateNamedPipeClient(pipe_handle):
            raise _error("impersonate_named_pipe_client_failed")
        impersonating = True
        if not advapi.OpenThreadToken(
            kernel.GetCurrentThread(), TOKEN_QUERY, True,
            ctypes.byref(thread_token),
        ):
            raise _error("open_impersonated_thread_token_failed")
        peer_sid, peer_session = _token_sid_and_session(
            kernel, advapi, thread_token
        )
    finally:
        if thread_token:
            kernel.CloseHandle(thread_token)
        if impersonating and not advapi.RevertToSelf():
            # Continuing a privileged Broker thread under a client token is
            # unsafe. Terminate this process rather than returning to service.
            kernel.TerminateProcess(kernel.GetCurrentProcess(), 0xE0F1)
            raise PipePeerObservationError("revert_to_self_failed_process_terminated")
        if process_token:
            kernel.CloseHandle(process_token)
        # The process handle remains pinned until after the final liveness check.
        if int(kernel.WaitForSingleObject(process, 0)) != 0x00000102:
            kernel.CloseHandle(process)
            raise PipePeerObservationError("pipe_client_process_exited_during_observation")
        final_pipe_pid = wintypes.ULONG()
        if (not kernel.GetNamedPipeClientProcessId(
                pipe_handle, ctypes.byref(final_pipe_pid))
                or int(final_pipe_pid.value) != int(pid.value)):
            kernel.CloseHandle(process)
            raise PipePeerObservationError("pipe_client_pid_changed_after_impersonation")
        kernel.CloseHandle(process)

    if process_sid != peer_sid or process_session != peer_session:
        raise PipePeerObservationError("pipe_peer_process_token_mismatch")
    return PipePeerObservation(
        client_pid=int(pid.value),
        process_creation_time_100ns=creation_value,
        process_image_path=image_path,
        process_token_user_sid=process_sid,
        process_token_session_id=process_session,
        impersonated_user_sid=peer_sid,
        impersonated_session_id=peer_session,
        impersonation_reverted=True,
    )
