"""AppContainer + restricted-primary-token worker creation mechanics.

Test/acceptance harness only. A production caller must supply a verified
Broker service SID to disable, a policy-approved capability set, a protected
workspace DACL, and a durable Broker journal. This module does not authenticate
the caller, provision SCM services, or authorize dispatch.
"""
from __future__ import annotations

import ctypes
import os
import subprocess
import uuid
from ctypes import wintypes
from dataclasses import dataclass

from execution_host.r04_windows_job_mechanics import (
    CREATE_SUSPENDED,
    EXTENDED_STARTUPINFO_PRESENT,
    PROC_THREAD_ATTRIBUTE_JOB_LIST,
    SuspendedWorker,
    WindowsJobMechanics,
    WindowsJobMechanicsError,
    _PROCESS_INFORMATION,
    _STARTUPINFOEXW,
)

PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES = 0x00020009
DISABLE_MAX_PRIVILEGE = 0x00000001
TOKEN_QUERY = 0x0008
TOKEN_DUPLICATE = 0x0002
TOKEN_ASSIGN_PRIMARY = 0x0001
TOKEN_USER_CLASS = 1
TOKEN_GROUPS_CLASS = 2
TOKEN_TYPE_CLASS = 8
TOKEN_INTEGRITY_LEVEL_CLASS = 25
TOKEN_IS_APP_CONTAINER_CLASS = 29
TOKEN_APP_CONTAINER_SID_CLASS = 31
TOKEN_PRIMARY = 1
SE_GROUP_ENABLED = 0x00000004
SE_GROUP_USE_FOR_DENY_ONLY = 0x00000010
HRESULT_ALREADY_EXISTS = 0x800700B7


class AppContainerWorkerError(RuntimeError):
    pass


class _SID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", wintypes.DWORD)]


class _SECURITY_CAPABILITIES(ctypes.Structure):
    _fields_ = [
        ("AppContainerSid", ctypes.c_void_p),
        ("Capabilities", ctypes.POINTER(_SID_AND_ATTRIBUTES)),
        ("CapabilityCount", wintypes.DWORD),
        ("Reserved", wintypes.DWORD),
    ]


class _TOKEN_APPCONTAINER_INFORMATION(ctypes.Structure):
    _fields_ = [("TokenAppContainer", ctypes.c_void_p)]


class _TOKEN_GROUPS_HEAD(ctypes.Structure):
    _fields_ = [("GroupCount", wintypes.DWORD)]


class _TOKEN_TYPE(ctypes.Structure):
    _fields_ = [("TokenType", ctypes.c_int)]


class _LUID(ctypes.Structure):
    _fields_ = [("LowPart", wintypes.DWORD), ("HighPart", wintypes.LONG)]


class _LUID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Luid", _LUID), ("Attributes", wintypes.DWORD)]


class _TOKEN_PRIVILEGES_HEAD(ctypes.Structure):
    _fields_ = [("PrivilegeCount", wintypes.DWORD)]


class _TOKEN_MANDATORY_LABEL(ctypes.Structure):
    _fields_ = [("Label", _SID_AND_ATTRIBUTES)]


def _require_windows():
    if os.name != "nt":
        raise AppContainerWorkerError("windows_only")


def _winerror(code: str) -> AppContainerWorkerError:
    return AppContainerWorkerError(f"{code}:winerror={ctypes.get_last_error()}")


def _apis(kernel):
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    userenv = ctypes.WinDLL("userenv", use_last_error=True)

    advapi.OpenProcessToken.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE),
    ]
    advapi.OpenProcessToken.restype = wintypes.BOOL
    advapi.CreateRestrictedToken.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD,
        ctypes.POINTER(_SID_AND_ATTRIBUTES), wintypes.DWORD,
        ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(_SID_AND_ATTRIBUTES), ctypes.POINTER(wintypes.HANDLE),
    ]
    advapi.CreateRestrictedToken.restype = wintypes.BOOL
    advapi.ConvertStringSidToSidW.argtypes = [
        wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p),
    ]
    advapi.ConvertStringSidToSidW.restype = wintypes.BOOL
    advapi.ConvertSidToStringSidW.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR),
    ]
    advapi.ConvertSidToStringSidW.restype = wintypes.BOOL
    advapi.GetTokenInformation.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
        wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
    ]
    advapi.GetTokenInformation.restype = wintypes.BOOL
    advapi.LookupPrivilegeValueW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.POINTER(_LUID),
    ]
    advapi.LookupPrivilegeValueW.restype = wintypes.BOOL
    advapi.CreateProcessAsUserW.argtypes = [
        wintypes.HANDLE, wintypes.LPCWSTR, wintypes.LPWSTR,
        ctypes.c_void_p, ctypes.c_void_p, wintypes.BOOL, wintypes.DWORD,
        ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_void_p,
        ctypes.POINTER(_PROCESS_INFORMATION),
    ]
    advapi.CreateProcessAsUserW.restype = wintypes.BOOL
    advapi.FreeSid.argtypes = [ctypes.c_void_p]
    advapi.FreeSid.restype = ctypes.c_void_p

    userenv.CreateAppContainerProfile.argtypes = [
        wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR,
        ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p),
    ]
    userenv.CreateAppContainerProfile.restype = ctypes.c_long
    userenv.DeleteAppContainerProfile.argtypes = [wintypes.LPCWSTR]
    userenv.DeleteAppContainerProfile.restype = ctypes.c_long
    return advapi, userenv


def _sid_string(kernel, advapi, sid_ptr) -> str:
    value = wintypes.LPWSTR()
    if not advapi.ConvertSidToStringSidW(sid_ptr, ctypes.byref(value)):
        raise _winerror("convert_sid_to_string_failed")
    try:
        return value.value
    finally:
        kernel.LocalFree(ctypes.cast(value, ctypes.c_void_p))


def _token_info(advapi, token, info_class, struct_type):
    needed = wintypes.DWORD()
    advapi.GetTokenInformation(token, info_class, None, 0, ctypes.byref(needed))
    if ctypes.get_last_error() != 122 or needed.value == 0:
        raise _winerror(f"token_info_size_failed_{info_class}")
    storage = ctypes.create_string_buffer(needed.value)
    if not advapi.GetTokenInformation(
        token, info_class, storage, needed.value, ctypes.byref(needed)
    ):
        raise _winerror(f"token_info_query_failed_{info_class}")
    return ctypes.cast(storage, ctypes.POINTER(struct_type)).contents, storage


def _verify_appcontainer_token(kernel, advapi, process, expected_sid: str,
                               disabled_sid: str | None) -> None:
    token = wintypes.HANDLE()
    if not advapi.OpenProcessToken(process, TOKEN_QUERY, ctypes.byref(token)):
        raise _winerror("open_worker_token_failed")
    try:
        app_flag, _ = _token_info(
            advapi, token, TOKEN_IS_APP_CONTAINER_CLASS, wintypes.BOOL
        )
        if not bool(app_flag.value):
            raise AppContainerWorkerError("worker_token_not_appcontainer")

        app_sid_info, _ = _token_info(
            advapi, token, TOKEN_APP_CONTAINER_SID_CLASS,
            _TOKEN_APPCONTAINER_INFORMATION,
        )
        actual_sid = _sid_string(kernel, advapi, app_sid_info.TokenAppContainer)
        if actual_sid != expected_sid:
            raise AppContainerWorkerError("worker_appcontainer_sid_mismatch")
        # AppContainer tokens are constrained by their package SID and
        # capabilities; IsTokenRestricted only reports a restricted-SID list
        # and is not a valid AppContainer predicate. Verify the privilege
        # reduction requested by DISABLE_MAX_PRIVILEGE instead.
        privilege_size = wintypes.DWORD()
        advapi.GetTokenInformation(
            token, 3, None, 0, ctypes.byref(privilege_size)
        )
        if ctypes.get_last_error() != 122 or privilege_size.value == 0:
            raise _winerror("token_privileges_size_failed")
        privilege_buffer = ctypes.create_string_buffer(privilege_size.value)
        if not advapi.GetTokenInformation(
            token, 3, privilege_buffer, privilege_size.value,
            ctypes.byref(privilege_size),
        ):
            raise _winerror("token_privileges_query_failed")
        privilege_count = ctypes.cast(
            privilege_buffer, ctypes.POINTER(_TOKEN_PRIVILEGES_HEAD)
        ).contents.PrivilegeCount
        privilege_offset = ctypes.sizeof(wintypes.DWORD)
        privilege_array_type = _LUID_AND_ATTRIBUTES * privilege_count
        privileges = ctypes.cast(
            ctypes.addressof(privilege_buffer) + privilege_offset,
            ctypes.POINTER(privilege_array_type),
        ).contents
        change_notify = _LUID()
        if not advapi.LookupPrivilegeValueW(
            None, "SeChangeNotifyPrivilege", ctypes.byref(change_notify)
        ):
            raise _winerror("lookup_change_notify_privilege_failed")
        for privilege in privileges:
            if privilege.Attributes & 0x00000002:
                if (privilege.Luid.LowPart != change_notify.LowPart
                        or privilege.Luid.HighPart != change_notify.HighPart):
                    raise AppContainerWorkerError(
                        "worker_has_unexpected_enabled_privilege"
                    )

        token_type, _ = _token_info(
            advapi, token, TOKEN_TYPE_CLASS, _TOKEN_TYPE
        )
        if token_type.TokenType != TOKEN_PRIMARY:
            raise AppContainerWorkerError("worker_token_not_primary")

        integrity, _ = _token_info(
            advapi, token, TOKEN_INTEGRITY_LEVEL_CLASS,
            _TOKEN_MANDATORY_LABEL,
        )
        integrity_sid = _sid_string(kernel, advapi, integrity.Label.Sid)
        integrity_rid = int(integrity_sid.rsplit("-", 1)[1])
        if integrity_rid > 0x1000:
            raise AppContainerWorkerError("worker_integrity_not_low")

        if disabled_sid is not None:
            groups_size = wintypes.DWORD()
            advapi.GetTokenInformation(
                token, TOKEN_GROUPS_CLASS, None, 0, ctypes.byref(groups_size)
            )
            if ctypes.get_last_error() != 122 or groups_size.value == 0:
                raise _winerror("token_groups_size_failed")
            groups_buffer = ctypes.create_string_buffer(groups_size.value)
            if not advapi.GetTokenInformation(
                token, TOKEN_GROUPS_CLASS, groups_buffer, groups_size.value,
                ctypes.byref(groups_size),
            ):
                raise _winerror("token_groups_query_failed")
            groups_head = ctypes.cast(
                groups_buffer, ctypes.POINTER(_TOKEN_GROUPS_HEAD)
            ).contents
            alignment = ctypes.alignment(_SID_AND_ATTRIBUTES)
            offset = (
                (ctypes.sizeof(wintypes.DWORD) + alignment - 1) // alignment
            ) * alignment
            array_type = _SID_AND_ATTRIBUTES * groups_head.GroupCount
            groups = ctypes.cast(
                ctypes.addressof(groups_buffer) + offset,
                ctypes.POINTER(array_type),
            ).contents
            disabled_found = False
            for group in groups:
                if _sid_string(kernel, advapi, group.Sid) == disabled_sid:
                    disabled_found = bool(
                        group.Attributes & SE_GROUP_USE_FOR_DENY_ONLY
                    ) and not bool(group.Attributes & SE_GROUP_ENABLED)
                    break
            if not disabled_found:
                raise AppContainerWorkerError("broker_service_sid_not_disabled")
    finally:
        kernel.CloseHandle(token)


@dataclass
class AppContainerWorker:
    worker: SuspendedWorker
    profile_name: str
    appcontainer_sid: str
    _userenv: object
    _profile_deleted: bool = False

    def delete_profile_after_exit(self) -> None:
        if self._profile_deleted:
            return
        if not self.worker.wait_for_exit(0):
            raise AppContainerWorkerError("cannot_delete_profile_while_worker_active")
        result = int(self._userenv.DeleteAppContainerProfile(self.profile_name))
        if result != 0:
            raise AppContainerWorkerError(
                f"delete_appcontainer_profile_failed:hresult=0x{result & 0xFFFFFFFF:08x}"
            )
        self._profile_deleted = True


def create_suspended_appcontainer_worker(
    job: WindowsJobMechanics,
    application: str,
    arguments: list[str],
    *,
    broker_service_sid: str | None,
    test_only_allow_missing_broker_sid: bool = False,
) -> AppContainerWorker:
    """Create a restricted AppContainer primary token inside the supplied Job.

    A production call must provide broker_service_sid from a verified SCM
    service token and leave test_only_allow_missing_broker_sid=False.
    """
    _require_windows()
    if broker_service_sid is None and not test_only_allow_missing_broker_sid:
        raise AppContainerWorkerError("broker_service_sid_required")
    if not application or not isinstance(arguments, list) or any(
        not isinstance(item, str) for item in arguments
    ):
        raise ValueError("worker_command_invalid")

    kernel = job._kernel32
    advapi, userenv = _apis(kernel)
    profile_name = "RoomHopWkr-" + uuid.uuid4().hex
    profile_sid = ctypes.c_void_p()
    hr = int(userenv.CreateAppContainerProfile(
        profile_name, profile_name, "Room-HOP per-execution restricted worker",
        None, 0, ctypes.byref(profile_sid),
    ))
    if hr != 0:
        raise AppContainerWorkerError(
            f"create_appcontainer_profile_failed:hresult=0x{hr & 0xFFFFFFFF:08x}"
        )

    base_token = wintypes.HANDLE()
    restricted_token = wintypes.HANDLE()
    disabled_sid_ptr = ctypes.c_void_p()
    worker = None
    try:
        app_sid = _sid_string(kernel, advapi, profile_sid)
        disable_array = None
        disable_count = 0
        if broker_service_sid is not None:
            if not advapi.ConvertStringSidToSidW(
                broker_service_sid, ctypes.byref(disabled_sid_ptr)
            ):
                raise _winerror("convert_broker_service_sid_failed")
            disable_array = (_SID_AND_ATTRIBUTES * 1)(
                _SID_AND_ATTRIBUTES(disabled_sid_ptr, 0)
            )
            disable_count = 1

        if not advapi.OpenProcessToken(
            kernel.GetCurrentProcess(),
            TOKEN_QUERY | TOKEN_DUPLICATE | TOKEN_ASSIGN_PRIMARY,
            ctypes.byref(base_token),
        ):
            raise _winerror("open_broker_primary_token_failed")
        if not advapi.CreateRestrictedToken(
            base_token, DISABLE_MAX_PRIVILEGE, disable_count,
            disable_array, 0, None, 0, None,
            ctypes.byref(restricted_token),
        ):
            raise _winerror("create_restricted_primary_token_failed")

        attr_size = ctypes.c_size_t()
        kernel.InitializeProcThreadAttributeList(
            None, 2, 0, ctypes.byref(attr_size)
        )
        if attr_size.value <= 0:
            raise _winerror("attribute_list_size_failed")
        attr_storage = ctypes.create_string_buffer(attr_size.value)
        attr_list = ctypes.cast(attr_storage, ctypes.c_void_p)
        if not kernel.InitializeProcThreadAttributeList(
            attr_list, 2, 0, ctypes.byref(attr_size)
        ):
            raise _winerror("initialize_attribute_list_failed")

        job_list = (wintypes.HANDLE * 1)(job._job_handle)
        security = _SECURITY_CAPABILITIES(
            profile_sid, None, 0, 0
        )
        try:
            if not kernel.UpdateProcThreadAttribute(
                attr_list, 0, PROC_THREAD_ATTRIBUTE_JOB_LIST,
                ctypes.cast(job_list, ctypes.c_void_p), ctypes.sizeof(job_list),
                None, None,
            ):
                raise _winerror("set_job_list_attribute_failed")
            if not kernel.UpdateProcThreadAttribute(
                attr_list, 0, PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES,
                ctypes.byref(security), ctypes.sizeof(security), None, None,
            ):
                raise _winerror("set_security_capabilities_attribute_failed")

            startup = _STARTUPINFOEXW()
            startup.StartupInfo.cb = ctypes.sizeof(_STARTUPINFOEXW)
            startup.lpAttributeList = attr_list
            info = _PROCESS_INFORMATION()
            command = subprocess.list2cmdline([application, *arguments])
            mutable_command = ctypes.create_unicode_buffer(command)
            if not advapi.CreateProcessAsUserW(
                restricted_token, application, mutable_command,
                None, None, False,
                CREATE_SUSPENDED | EXTENDED_STARTUPINFO_PRESENT,
                None, None, ctypes.byref(startup), ctypes.byref(info),
            ):
                raise _winerror("create_appcontainer_worker_failed")
        finally:
            kernel.DeleteProcThreadAttributeList(attr_list)

        worker = SuspendedWorker(
            _kernel32=kernel, _process=info.hProcess, _thread=info.hThread,
            pid=int(info.dwProcessId),
        )
        if not worker.is_in_job(job._job_handle):
            kernel.TerminateProcess(worker._process, 0xE101)
            kernel.WaitForSingleObject(worker._process, 5000)
            raise AppContainerWorkerError("appcontainer_worker_not_in_job")
        _verify_appcontainer_token(
            kernel, advapi, worker._process, app_sid, broker_service_sid
        )
        return AppContainerWorker(
            worker=worker, profile_name=profile_name,
            appcontainer_sid=app_sid, _userenv=userenv,
        )
    except Exception:
        cleanup_verified = True
        if worker is not None:
            if not kernel.TerminateProcess(worker._process, 0xE102):
                job.close()
            wait_result = int(kernel.WaitForSingleObject(worker._process, 5000))
            if wait_result != 0:
                job.close()
                wait_result = int(kernel.WaitForSingleObject(worker._process, 5000))
            cleanup_verified = wait_result == 0
            worker.close()
        if cleanup_verified:
            userenv.DeleteAppContainerProfile(profile_name)
        # If termination cannot be verified, preserve the AppContainer profile
        # for later reconciliation instead of deleting its identity prematurely.
        raise
    finally:
        if restricted_token:
            kernel.CloseHandle(restricted_token)
        if base_token:
            kernel.CloseHandle(base_token)
        if disabled_sid_ptr:
            kernel.LocalFree(disabled_sid_ptr)
        if profile_sid:
            advapi.FreeSid(profile_sid)
