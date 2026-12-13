"""ACL profile builders for a LocalService Native Broker + AppContainer worker.

Pure SDDL construction only. This module does not apply ACLs or establish
service identity. A production caller must obtain the Broker Service SID from
verified SCM/token evidence and the worker AppContainer SID from the verified
per-execution token, then apply/read back the descriptors through native APIs.
"""
from __future__ import annotations

import re


class BrokerWorkspaceAclError(ValueError):
    pass


_BROKER_SERVICE_SID = re.compile(r"S-1-5-80-(?:[0-9]+-){4}[0-9]+\\Z")
_APPCONTAINER_SID = re.compile(r"S-1-15-2-(?:[0-9]+-){6}[0-9]+\\Z")


def validate_broker_service_sid(value: str) -> str:
    if not isinstance(value, str) or not _BROKER_SERVICE_SID.fullmatch(value):
        raise BrokerWorkspaceAclError("broker_service_sid_invalid")
    return value


def validate_worker_appcontainer_sid(value: str) -> str:
    if not isinstance(value, str) or not _APPCONTAINER_SID.fullmatch(value):
        raise BrokerWorkspaceAclError("worker_appcontainer_sid_invalid")
    return value


def _inherit(is_directory: bool) -> str:
    return "OICI" if is_directory else ""


def build_native_broker_parent_dacl_sddl(
    broker_service_sid: str, *, is_directory: bool = True
) -> str:
    """SYSTEM-owned parent; Broker can manage children; Owner Rights is RC only."""
    broker = validate_broker_service_sid(broker_service_sid)
    flags = _inherit(is_directory)
    return (
        f"O:SYD:P"
        f"(A;{flags};FA;;;SY)"
        f"(A;{flags};GA;;;{broker})"
        f"(A;{flags};RC;;;OW)"
    )


def build_native_broker_namespace_dacl_sddl(
    broker_service_sid: str, worker_appcontainer_sid: str,
    *, is_directory: bool = True,
) -> str:
    """Per-execution namespace; Worker gets traverse only, not enumeration/write."""
    broker = validate_broker_service_sid(broker_service_sid)
    worker = validate_worker_appcontainer_sid(worker_appcontainer_sid)
    flags = _inherit(is_directory)
    return (
        f"O:LSD:P"
        f"(A;{flags};FA;;;SY)"
        f"(A;{flags};GA;;;{broker})"
        f"(A;{flags};GX;;;{worker})"
        f"(A;{flags};RC;;;OW)"
    )


def build_native_broker_snapshot_dacl_sddl(
    broker_service_sid: str, worker_appcontainer_sid: str,
    *, is_directory: bool = True,
) -> str:
    """Broker full control; exact AppContainer SID read/execute; LocalService owner limited."""
    broker = validate_broker_service_sid(broker_service_sid)
    worker = validate_worker_appcontainer_sid(worker_appcontainer_sid)
    flags = _inherit(is_directory)
    return (
        f"O:LSD:P"
        f"(A;{flags};FA;;;SY)"
        f"(A;{flags};GA;;;{broker})"
        f"(A;{flags};GRGX;;;{worker})"
        f"(A;{flags};RC;;;OW)"
    )


def build_native_broker_output_dacl_sddl(
    broker_service_sid: str, worker_appcontainer_sid: str,
    *, is_directory: bool = True,
) -> str:
    """Worker can write output but cannot delete the root or change its ACL."""
    broker = validate_broker_service_sid(broker_service_sid)
    worker = validate_worker_appcontainer_sid(worker_appcontainer_sid)
    flags = _inherit(is_directory)
    return (
        f"O:LSD:P"
        f"(A;{flags};FA;;;SY)"
        f"(A;{flags};GA;;;{broker})"
        f"(A;{flags};GRGWGX;;;{worker})"
        f"(A;{flags};RC;;;OW)"
    )
