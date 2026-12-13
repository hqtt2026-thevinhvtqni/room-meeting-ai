"""Windows Job Object launch mechanics for isolated regression testing.

This module is deliberately NOT a production Broker or security boundary.
It uses the current process token and a default Job DACL. It does not create a
restricted worker token, authenticate a Broker service, verify a machine trust
policy, persist a lease, or authorize execution. Production admission must
supply a separately verified token/security descriptor and Broker-owned
journal/provider composition; this mechanics harness must not be wired to W14.
"""
from __future__ import annotations

import ctypes
import os
import subprocess
from ctypes import wintypes
from dataclasses import dataclass


CREATE_SUSPENDED = 0x00000004
EXTENDED_STARTUPINFO_PRESENT = 0x00080000
PROC_THREAD_ATTRIBUTE_JOB_LIST = 0x0002000D
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
WAIT_OBJECT_0 = 0x00000000
WAIT_TIMEOUT = 0x00000102
INFINITE = 0xFFFFFFFF


class WindowsJobMechanicsError(RuntimeError):
    """A native Job Object launch mechanic failed closed."""


class _STARTUPINFOW(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("lpReserved", wintypes.LPWSTR),
        ("lpDesktop", wintypes.LPWSTR),
        ("lpTitle", wintypes.LPWSTR),
        ("dwX", wintypes.DWORD),
        ("dwY", wintypes.DWORD),
        ("dwXSize", wintypes.DWORD),
        ("dwYSize", wintypes.DWORD),
        ("dwXCountChars", wintypes.DWORD),
        ("dwYCountChars", wintypes.DWORD),
        ("dwFillAttribute", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("wShowWindow", wintypes.WORD),
        ("cbReserved2", wintypes.WORD),
        ("lpReserved2", ctypes.POINTER(ctypes.c_ubyte)),
        ("hStdInput", wintypes.HANDLE),
        ("hStdOutput", wintypes.HANDLE),
        ("hStdError", wintypes.HANDLE),
    ]


class _STARTUPINFOEXW(ctypes.Structure):
    _fields_ = [
        ("StartupInfo", _STARTUPINFOW),
        ("lpAttributeList", ctypes.c_void_p),
    ]


class _PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("hProcess", wintypes.HANDLE),
        ("hThread", wintypes.HANDLE),
        ("dwProcessId", wintypes.DWORD),
        ("dwThreadId", wintypes.DWORD),
    ]


class _JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_longlong),
        ("PerJobUserTimeLimit", ctypes.c_longlong),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    ]


class _IO_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_ulonglong),
        ("WriteOperationCount", ctypes.c_ulonglong),
        ("OtherOperationCount", ctypes.c_ulonglong),
        ("ReadTransferCount", ctypes.c_ulonglong),
        ("WriteTransferCount", ctypes.c_ulonglong),
        ("OtherTransferCount", ctypes.c_ulonglong),
    ]


class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _JOBOBJECT_BASIC_LIMIT_INFORMATION),
        ("IoInfo", _IO_COUNTERS),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


def _require_windows() -> None:
    if os.name != "nt":
        raise WindowsJobMechanicsError("windows_only")


def _kernel():
    _require_windows()
    dll = ctypes.WinDLL("kernel32", use_last_error=True)
    dll.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    dll.CreateJobObjectW.restype = wintypes.HANDLE
    dll.SetInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
    ]
    dll.SetInformationJobObject.restype = wintypes.BOOL
    dll.QueryInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    dll.QueryInformationJobObject.restype = wintypes.BOOL
    dll.InitializeProcThreadAttributeList.argtypes = [
        ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD,
        ctypes.POINTER(ctypes.c_size_t),
    ]
    dll.InitializeProcThreadAttributeList.restype = wintypes.BOOL
    dll.UpdateProcThreadAttribute.argtypes = [
        ctypes.c_void_p, wintypes.DWORD, ctypes.c_size_t, ctypes.c_void_p,
        ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p,
    ]
    dll.UpdateProcThreadAttribute.restype = wintypes.BOOL
    dll.DeleteProcThreadAttributeList.argtypes = [ctypes.c_void_p]
    dll.DeleteProcThreadAttributeList.restype = None
    dll.CreateProcessW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p,
        wintypes.BOOL, wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR,
        ctypes.c_void_p, ctypes.POINTER(_PROCESS_INFORMATION),
    ]
    dll.CreateProcessW.restype = wintypes.BOOL
    dll.IsProcessInJob.argtypes = [
        wintypes.HANDLE, wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL),
    ]
    dll.IsProcessInJob.restype = wintypes.BOOL
    dll.ResumeThread.argtypes = [wintypes.HANDLE]
    dll.ResumeThread.restype = wintypes.DWORD
    dll.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    dll.WaitForSingleObject.restype = wintypes.DWORD
    dll.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    dll.GetExitCodeProcess.restype = wintypes.BOOL
    dll.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    dll.TerminateProcess.restype = wintypes.BOOL
    dll.CloseHandle.argtypes = [wintypes.HANDLE]
    dll.CloseHandle.restype = wintypes.BOOL
    return dll


def _raise_last_error(code: str) -> WindowsJobMechanicsError:
    return WindowsJobMechanicsError(f"{code}:winerror={ctypes.get_last_error()}")


@dataclass
class SuspendedWorker:
    """Test-only process handles; not an execution capability."""

    _kernel32: object
    _process: wintypes.HANDLE
    _thread: wintypes.HANDLE
    pid: int
    _closed: bool = False

    def is_in_job(self, job_handle) -> bool:
        in_job = wintypes.BOOL()
        if not self._kernel32.IsProcessInJob(
            self._process, job_handle, ctypes.byref(in_job)
        ):
            raise _raise_last_error("is_process_in_job_failed")
        return bool(in_job.value)

    def resume_once(self) -> int:
        if self._closed:
            raise WindowsJobMechanicsError("worker_handles_closed")
        previous = int(self._kernel32.ResumeThread(self._thread))
        if previous == 0xFFFFFFFF:
            error = ctypes.get_last_error()
            self._kernel32.TerminateProcess(self._process, 0xE002)
            self._kernel32.WaitForSingleObject(self._process, 5000)
            raise WindowsJobMechanicsError(
                f"resume_thread_failed:winerror={error}"
            )
        if previous != 1:
            self._kernel32.TerminateProcess(self._process, 0xE003)
            self._kernel32.WaitForSingleObject(self._process, 5000)
            raise WindowsJobMechanicsError(
                f"resume_thread_suspend_count_unexpected:{previous}"
            )
        return previous

    def wait_for_exit(self, timeout_ms: int = 5000) -> bool:
        if self._closed:
            raise WindowsJobMechanicsError("worker_handles_closed")
        result = int(self._kernel32.WaitForSingleObject(self._process, timeout_ms))
        if result == WAIT_TIMEOUT:
            return False
        if result != WAIT_OBJECT_0:
            raise _raise_last_error("wait_for_worker_failed")
        return True

    def exit_code(self) -> int:
        if self._closed:
            raise WindowsJobMechanicsError("worker_handles_closed")
        code = wintypes.DWORD()
        if not self._kernel32.GetExitCodeProcess(
            self._process, ctypes.byref(code)
        ):
            raise _raise_last_error("get_worker_exit_code_failed")
        return int(code.value)

    def close(self) -> None:
        if self._closed:
            return
        self._kernel32.CloseHandle(self._thread)
        self._kernel32.CloseHandle(self._process)
        self._closed = True


class WindowsJobMechanics:
    """Unnamed KILL_ON_JOB_CLOSE Job and creation-time suspended containment.

    SECURITY LIMITATION: CreateJobObjectW receives a NULL security descriptor
    in this test harness. This is not an approved production DACL/owner profile.
    """

    def __init__(self):
        self._kernel32 = _kernel()
        self._job = self._kernel32.CreateJobObjectW(None, None)
        if not self._job:
            raise _raise_last_error("create_job_object_failed")
        try:
            limits = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
            limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not self._kernel32.SetInformationJobObject(
                self._job,
                JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                ctypes.byref(limits),
                ctypes.sizeof(limits),
            ):
                raise _raise_last_error("set_job_limits_failed")
            verified = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
            returned = wintypes.DWORD()
            if not self._kernel32.QueryInformationJobObject(
                self._job,
                JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                ctypes.byref(verified),
                ctypes.sizeof(verified),
                ctypes.byref(returned),
            ):
                raise _raise_last_error("query_job_limits_failed")
            if not (
                verified.BasicLimitInformation.LimitFlags
                & JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            ):
                raise WindowsJobMechanicsError("kill_on_job_close_readback_mismatch")
        except Exception:
            self.close()
            raise

    @property
    def _job_handle(self):
        if not self._job:
            raise WindowsJobMechanicsError("job_handle_closed")
        return self._job

    def create_suspended(self, application: str, arguments: list[str],
                         *, cwd: str | None = None) -> SuspendedWorker:
        """Create a test process suspended and in this Job at process creation."""
        if not isinstance(application, str) or not application:
            raise ValueError("application_required")
        if not isinstance(arguments, list) or any(
            not isinstance(item, str) for item in arguments
        ):
            raise ValueError("arguments_invalid")
        command_line = subprocess.list2cmdline([application, *arguments])
        mutable_command = ctypes.create_unicode_buffer(command_line)

        required = ctypes.c_size_t()
        self._kernel32.InitializeProcThreadAttributeList(
            None, 1, 0, ctypes.byref(required)
        )
        if required.value <= 0:
            raise _raise_last_error("attribute_list_size_failed")
        storage = ctypes.create_string_buffer(required.value)
        attribute_list = ctypes.cast(storage, ctypes.c_void_p)
        if not self._kernel32.InitializeProcThreadAttributeList(
            attribute_list, 1, 0, ctypes.byref(required)
        ):
            raise _raise_last_error("initialize_attribute_list_failed")

        job_list = (wintypes.HANDLE * 1)(self._job_handle)
        try:
            if not self._kernel32.UpdateProcThreadAttribute(
                attribute_list, 0, PROC_THREAD_ATTRIBUTE_JOB_LIST,
                ctypes.cast(job_list, ctypes.c_void_p), ctypes.sizeof(job_list),
                None, None,
            ):
                raise _raise_last_error("set_job_list_attribute_failed")

            startup = _STARTUPINFOEXW()
            startup.StartupInfo.cb = ctypes.sizeof(_STARTUPINFOEXW)
            startup.lpAttributeList = attribute_list
            info = _PROCESS_INFORMATION()
            flags = CREATE_SUSPENDED | EXTENDED_STARTUPINFO_PRESENT
            if not self._kernel32.CreateProcessW(
                application, mutable_command, None, None, False, flags,
                None, cwd, ctypes.byref(startup), ctypes.byref(info),
            ):
                raise _raise_last_error("create_suspended_worker_failed")
        finally:
            self._kernel32.DeleteProcThreadAttributeList(attribute_list)

        worker = SuspendedWorker(
            _kernel32=self._kernel32,
            _process=info.hProcess,
            _thread=info.hThread,
            pid=int(info.dwProcessId),
        )
        try:
            if not worker.is_in_job(self._job_handle):
                self._kernel32.TerminateProcess(worker._process, 0xE001)
                raise WindowsJobMechanicsError("worker_not_contained_at_creation")
        except Exception:
            # The worker is still expected to be suspended. Attempt direct
            # termination first; closing the Job is the containment fallback.
            terminated = bool(self._kernel32.TerminateProcess(worker._process, 0xE004))
            if not terminated:
                self.close()
            self._kernel32.WaitForSingleObject(worker._process, 5000)
            worker.close()
            raise
        return worker

    def close(self) -> None:
        if self._job:
            self._kernel32.CloseHandle(self._job)
            self._job = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
