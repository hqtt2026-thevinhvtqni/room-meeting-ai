from __future__ import annotations

import ctypes
import os
import threading
import uuid
from ctypes import wintypes

import pytest

from execution_host.r04_windows_pipe_peer_observation import (
    observe_connected_pipe_client,
)


pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows named-pipe API only")


def test_pipe_peer_pid_process_token_and_impersonation_are_os_observed_and_reverted():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateNamedPipeW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
        wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
    ]
    kernel.CreateNamedPipeW.restype = wintypes.HANDLE
    kernel.ConnectNamedPipe.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p,
    ]
    kernel.ConnectNamedPipe.restype = wintypes.BOOL
    kernel.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.ReadFile.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p,
    ]
    kernel.ReadFile.restype = wintypes.BOOL
    kernel.WriteFile.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p,
    ]
    kernel.WriteFile.restype = wintypes.BOOL
    kernel.DisconnectNamedPipe.argtypes = [wintypes.HANDLE]
    kernel.DisconnectNamedPipe.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL

    name = r"\\.\pipe\RoomHopR04PeerObservation-" + uuid.uuid4().hex
    server = kernel.CreateNamedPipeW(
        name, 0x00000003, 0x00000000 | 0x00000008, 1,
        4096, 4096, 5000, None,
    )
    invalid = ctypes.c_void_p(-1).value
    assert server and server != invalid

    result = {}
    failure = {}

    def serve():
        try:
            connected = kernel.ConnectNamedPipe(server, None)
            if not connected and ctypes.get_last_error() != 535:
                raise ctypes.WinError(ctypes.get_last_error())
            payload = ctypes.create_string_buffer(1)
            read = wintypes.DWORD()
            if not kernel.ReadFile(server, payload, 1, ctypes.byref(read), None):
                raise ctypes.WinError(ctypes.get_last_error())
            assert read.value == 1
            result["observation"] = observe_connected_pipe_client(server)
        except BaseException as exc:
            failure["error"] = exc
        finally:
            kernel.DisconnectNamedPipe(server)

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    client = kernel.CreateFileW(
        name, 0xC0000000, 0, None, 3, 0x00000080, None
    )
    assert client and client != invalid
    try:
        payload = ctypes.create_string_buffer(b"x")
        written = wintypes.DWORD()
        assert kernel.WriteFile(client, payload, 1, ctypes.byref(written), None)
        assert written.value == 1
    finally:
        kernel.CloseHandle(client)
    thread.join(timeout=10_000)
    kernel.CloseHandle(server)

    assert not thread.is_alive()
    assert "error" not in failure, repr(failure.get("error"))
    observation = result["observation"]
    assert observation.client_pid == os.getpid()
    assert observation.process_creation_time_100ns > 0
    assert observation.process_image_path
    assert observation.process_token_user_sid == observation.impersonated_user_sid
    assert observation.process_token_session_id == observation.impersonated_session_id
    assert observation.impersonation_reverted is True
    assert observation.image_provenance == "PATH_METADATA_ONLY_NOT_AUTHENTICATED"
