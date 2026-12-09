import ctypes
import json
import os
import struct
import sys
import threading
import time
import unittest
import secrets
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from execution_host import w10_pipe_client


@unittest.skipUnless(os.name == "nt", "requires Windows Named Pipe and process token APIs")
class W14W10PipeClientTests(unittest.TestCase):
    def _server(self, pipe_name, response, errors):
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
        kernel32.CreateNamedPipeW.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
            wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
        ]
        kernel32.CreateNamedPipeW.restype = wintypes.HANDLE
        kernel32.ConnectNamedPipe.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
        kernel32.ConnectNamedPipe.restype = wintypes.BOOL
        kernel32.DisconnectNamedPipe.argtypes = [wintypes.HANDLE]
        kernel32.DisconnectNamedPipe.restype = wintypes.BOOL
        kernel32.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        kernel32.ReadFile.restype = wintypes.BOOL
        kernel32.WriteFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        kernel32.WriteFile.restype = wintypes.BOOL
        kernel32.PeekNamedPipe.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        kernel32.PeekNamedPipe.restype = wintypes.BOOL
        kernel32.FlushFileBuffers.argtypes = [wintypes.HANDLE]
        kernel32.FlushFileBuffers.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p),
            ctypes.POINTER(wintypes.DWORD),
        ]
        advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = wintypes.BOOL
        class SECURITY_ATTRIBUTES(ctypes.Structure):
            _fields_ = [("nLength", wintypes.DWORD), ("lpSecurityDescriptor", ctypes.c_void_p), ("bInheritHandle", wintypes.BOOL)]
        sd = ctypes.c_void_p()
        sid = w10_pipe_client._process_sid(os.getpid(), *w10_pipe_client._apis())
        sddl = f"D:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;GRGW;;;{sid})"
        if not advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl, 1, ctypes.byref(sd), None):
            errors.append(RuntimeError("SDDL conversion failed"))
            return
        sa = SECURITY_ATTRIBUTES()
        sa.nLength = ctypes.sizeof(sa)
        sa.lpSecurityDescriptor = sd
        pipe = kernel32.CreateNamedPipeW(
            pipe_name, 0x00000003, 0x00000004 | 0x00000002 | 0x00000000 | 0x00000008,
            1, 65540, 65540, 0, ctypes.byref(sa),
        )
        try:
            connected = kernel32.ConnectNamedPipe(pipe, None)
            if not connected and ctypes.get_last_error() != 535:
                raise RuntimeError("ConnectNamedPipe failed")
            buffer = ctypes.create_string_buffer(65540)
            read = wintypes.DWORD()
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                available = wintypes.DWORD()
                if not kernel32.PeekNamedPipe(pipe, None, 0, None, ctypes.byref(available), None):
                    raise RuntimeError("W14 test client disconnected before request")
                if available.value:
                    if not kernel32.ReadFile(pipe, buffer, len(buffer), ctypes.byref(read), None):
                        raise RuntimeError("fake W10 server read failed")
                    break
                time.sleep(0.01)
            else:
                raise RuntimeError("fake W10 server request timed out")
            frame = buffer.raw[:read.value]
            length = struct.unpack("<I", frame[:4])[0]
            request = json.loads(frame[4:4 + length].decode("utf-8"))
            payload = json.dumps(response(request), sort_keys=True, separators=(",", ":")).encode()
            framed = struct.pack("<I", len(payload)) + payload
            out = ctypes.create_string_buffer(framed)
            written = wintypes.DWORD()
            if not kernel32.WriteFile(pipe, out, len(framed), ctypes.byref(written), None):
                raise RuntimeError("fake W10 server write failed")
            if not kernel32.FlushFileBuffers(pipe):
                raise RuntimeError("fake W10 server flush failed")
        except Exception as exc:
            errors.append(exc)
        finally:
            kernel32.DisconnectNamedPipe(pipe)
            kernel32.CloseHandle(pipe)
            kernel32.LocalFree(sd)

    def _envelope(self):
        return {
            "schema_version": 1, "execution_id": "exec-" + secrets.token_hex(8),
            "grant_ref": "GRANT-" + "a" * 32, "claim_ref": "CLAIM-" + "b" * 32,
            "work_id": "W70", "operation": "browser.observe.blank.v1", "params": {},
            "nonce": "n" * 43, "expires_at": "2099-01-01T00:00:00+00:00",
            "source_sha256": "c" * 64, "policy_revision": "d" * 64,
            "request_sha256": "e" * 64,
            "lease_attestation": {"lease_id": "LEASE-" + "f" * 16},
        }

    def test_w14_client_authenticates_w10_server_token_sid_and_receipt(self):
        import ctypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        sid = w10_pipe_client._process_sid(os.getpid(), *w10_pipe_client._apis())
        pipe_name = rf"\\.\pipe\ROOMHOP.W14.TEST.{os.getpid()}.{secrets.token_hex(4)}"
        old_name = w10_pipe_client.PIPE_NAME
        w10_pipe_client.PIPE_NAME = pipe_name
        envelope = self._envelope()
        errors = []
        response = lambda req: {
            "status": "COMPLETED",
            "receipt": {
                "execution_id": req["execution_id"],
                "request_sha256": req["request_sha256"],
                "state": "COMPLETED",
            },
        }
        thread = threading.Thread(target=self._server, args=(pipe_name, response, errors), daemon=True)
        thread.start()
        try:
            client = w10_pipe_client.W10NamedPipeClient(sid, timeout_ms=5000)
            result = client.send(envelope)
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive())
            self.assertFalse(errors, str(errors))
            self.assertEqual(result["status"], "COMPLETED")
            self.assertEqual(result["receipt"]["execution_id"], envelope["execution_id"])
        finally:
            w10_pipe_client.PIPE_NAME = old_name

    def test_w14_client_rejects_wrong_w10_server_sid_before_request_write(self):
        sid = w10_pipe_client._process_sid(os.getpid(), *w10_pipe_client._apis())
        pipe_name = rf"\\.\pipe\ROOMHOP.W14.TEST.{os.getpid()}.{secrets.token_hex(4)}"
        old_name = w10_pipe_client.PIPE_NAME
        w10_pipe_client.PIPE_NAME = pipe_name
        errors = []
        thread = threading.Thread(
            target=self._server,
            args=(pipe_name, lambda req: {"status": "SHOULD_NOT_RUN"}, errors),
            daemon=True,
        )
        thread.start()
        try:
            client = w10_pipe_client.W10NamedPipeClient("S-1-5-18", timeout_ms=5000)
            with self.assertRaises(w10_pipe_client.W10PipeIdentityRejected):
                client.send(self._envelope())
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive())
        finally:
            w10_pipe_client.PIPE_NAME = old_name


if __name__ == "__main__":
    unittest.main(verbosity=2)
