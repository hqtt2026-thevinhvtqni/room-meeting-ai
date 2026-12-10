"""Non-authoritative B2b.5M broker IPC and lease lifecycle contract.

Pure protocol/state model only. It performs no IPC, OS identity lookup, crypto,
HANDLE operation, persistence, clock access, or authorization.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
import re


class ProtocolError(ValueError):
    """Malformed, stale, replayed, or out-of-state protocol input."""


_MAX_IDENTIFIER_TEXT = 256
_MAX_REQUEST_ID = 128
_MAX_NONCE = 256
_MAX_IMAGE_FILE_ID = 512
_MAX_RESOURCE_ID = 512


def _require_text(value: object, code: str, *, maximum: int = _MAX_IDENTIFIER_TEXT,
                  allow_empty: bool = False) -> None:
    if not isinstance(value, str) or len(value) > maximum:
        raise ProtocolError(code)
    if not allow_empty and not value.strip():
        raise ProtocolError(code)
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ProtocolError(code)


class LeaseState(str, Enum):
    NEW = "NEW"
    ACTIVE = "ACTIVE"
    FINALIZING = "FINALIZING"
    FINALIZED = "FINALIZED"
    REVOKING = "REVOKING"
    RELEASED = "RELEASED"
    UNKNOWN = "UNKNOWN"


class Operation(str, Enum):
    ACQUIRE = "ACQUIRE"
    USE = "USE"
    FINALIZE_BEGIN = "FINALIZE_BEGIN"
    FINALIZE_COMMIT = "FINALIZE_COMMIT"
    REVOKE = "REVOKE"
    RELEASE = "RELEASE"
    RECOVER = "RECOVER"


@dataclass(frozen=True)
class ProcessIdentity:
    """Claim shape; values must be supplied by a future trusted OS adapter."""
    pid: int
    creation_time: int
    image_file_id: str
    user_sid: str
    session_id: int

    def validate(self) -> None:
        if (type(self.pid) is not int or self.pid <= 0
                or type(self.creation_time) is not int or self.creation_time <= 0
                or type(self.session_id) is not int or self.session_id < 0):
            raise ProtocolError("process_identity_numeric_field_invalid")
        _require_text(
            self.image_file_id, "process_identity_binding_missing",
            maximum=_MAX_IMAGE_FILE_ID,
        )
        _require_text(
            self.user_sid, "process_identity_binding_missing", maximum=184,
        )
        if re.fullmatch(r"S-1-[0-9]+(?:-[0-9]+){1,15}", self.user_sid) is None:
            raise ProtocolError("process_identity_sid_invalid")


@dataclass(frozen=True)
class PeerBinding:
    broker: ProcessIdentity
    w14: ProcessIdentity
    grant_id: str
    execution_id: str
    policy_epoch: int
    machine_enrollment_id: str
    lease_id: str
    lease_generation: int
    snapshot_id: str
    workspace_root_id: str
    job_identity: str
    channel_nonce: str

    def validate(self) -> None:
        if not isinstance(self.broker, ProcessIdentity) or not isinstance(self.w14, ProcessIdentity):
            raise ProtocolError("peer_process_identity_invalid")
        self.broker.validate()
        self.w14.validate()
        if self.broker == self.w14:
            raise ProtocolError("broker_and_w14_identity_must_differ")
        for name, value in (
            ("grant_id", self.grant_id),
            ("execution_id", self.execution_id),
            ("machine_enrollment_id", self.machine_enrollment_id),
            ("lease_id", self.lease_id),
            ("snapshot_id", self.snapshot_id),
            ("workspace_root_id", self.workspace_root_id),
            ("job_identity", self.job_identity),
            ("channel_nonce", self.channel_nonce),
        ):
            _require_text(value, f"{name}_required")
        if type(self.policy_epoch) is not int or self.policy_epoch <= 0:
            raise ProtocolError("policy_epoch_invalid")
        if type(self.lease_generation) is not int or self.lease_generation <= 0:
            raise ProtocolError("lease_generation_invalid")


@dataclass(frozen=True)
class Request:
    operation: Operation
    sequence: int
    request_id: str
    nonce: str
    grant_id: str
    execution_id: str
    policy_epoch: int
    machine_enrollment_id: str
    lease_id: str
    lease_generation: int
    snapshot_id: str
    workspace_root_id: str
    job_identity: str
    channel_nonce: str
    peer: ProcessIdentity
    resource_id: str = ""

    def validate_shape(self) -> None:
        if not isinstance(self.operation, Operation):
            raise ProtocolError("operation_invalid")
        if (type(self.sequence) is not int or self.sequence <= 0
                or type(self.policy_epoch) is not int or self.policy_epoch <= 0
                or type(self.lease_generation) is not int or self.lease_generation <= 0):
            raise ProtocolError("sequence_epoch_or_generation_invalid")
        for name, value in (("request_id", self.request_id), ("nonce", self.nonce),
                            ("grant_id", self.grant_id), ("execution_id", self.execution_id),
                            ("machine_enrollment_id", self.machine_enrollment_id),
                            ("lease_id", self.lease_id), ("snapshot_id", self.snapshot_id),
                            ("workspace_root_id", self.workspace_root_id),
                            ("job_identity", self.job_identity),
                            ("channel_nonce", self.channel_nonce)):
            maximum = _MAX_REQUEST_ID if name == "request_id" else (
                _MAX_NONCE if name in ("nonce", "channel_nonce") else _MAX_IDENTIFIER_TEXT
            )
            _require_text(value, f"{name}_required", maximum=maximum)
        if not isinstance(self.peer, ProcessIdentity):
            raise ProtocolError("request_peer_identity_invalid")
        self.peer.validate()
        if not isinstance(self.resource_id, str):
            raise ProtocolError("resource_id_type_invalid")
        _require_text(
            self.resource_id, "resource_id_invalid",
            maximum=_MAX_RESOURCE_ID, allow_empty=True,
        )
        if self.operation in (Operation.USE, Operation.FINALIZE_COMMIT):
            if not isinstance(self.resource_id, str) or not self.resource_id.strip():
                raise ProtocolError("resource_id_required_for_operation")


@dataclass(frozen=True)
class Lease:
    binding: PeerBinding
    state: LeaseState = LeaseState.NEW
    last_sequence: int = 0
    seen_nonces: tuple[str, ...] = ()
    seen_request_ids: tuple[str, ...] = ()
    finalized_resources: tuple[str, ...] = ()


def apply_request(lease: Lease, request: Request, *,
                  evidence_sealed: bool = False,
                  all_writer_handles_closed: bool = False,
                  job_terminated: bool = False,
                  durable_release_recorded: bool = False) -> Lease:
    """Apply a deterministic transition; it does not authenticate the peer."""
    request.validate_shape()
    if not isinstance(lease, Lease) or not isinstance(lease.binding, PeerBinding):
        raise ProtocolError("lease_binding_invalid")
    lease.binding.validate()
    if (not isinstance(lease.state, LeaseState)
            or type(lease.last_sequence) is not int or lease.last_sequence < 0
            or not isinstance(lease.seen_nonces, tuple)
            or not isinstance(lease.seen_request_ids, tuple)
            or not isinstance(lease.finalized_resources, tuple)
            or any(not isinstance(item, str) or not item.strip()
                   for item in lease.seen_nonces + lease.seen_request_ids
                   + lease.finalized_resources)):
        raise ProtocolError("lease_state_shape_invalid")
    if request.sequence != lease.last_sequence + 1:
        raise ProtocolError("sequence_gap_or_replay")
    if request.nonce in lease.seen_nonces:
        raise ProtocolError("nonce_replay")
    if request.request_id in lease.seen_request_ids:
        raise ProtocolError("request_id_replay")
    if (
        request.grant_id, request.execution_id, request.policy_epoch,
        request.machine_enrollment_id, request.lease_id, request.lease_generation,
        request.snapshot_id, request.workspace_root_id, request.job_identity,
        request.channel_nonce,
    ) != (
        lease.binding.grant_id, lease.binding.execution_id, lease.binding.policy_epoch,
        lease.binding.machine_enrollment_id, lease.binding.lease_id,
        lease.binding.lease_generation, lease.binding.snapshot_id,
        lease.binding.workspace_root_id, lease.binding.job_identity,
        lease.binding.channel_nonce,
    ):
        raise ProtocolError("lease_machine_execution_binding_mismatch")
    if request.peer != lease.binding.w14:
        raise ProtocolError("ipc_peer_binding_mismatch")

    state = lease.state
    resources = lease.finalized_resources
    op = request.operation

    if op == Operation.ACQUIRE and state == LeaseState.NEW:
        state = LeaseState.ACTIVE
    elif op == Operation.USE and state == LeaseState.ACTIVE:
        if request.resource_id in resources:
            raise ProtocolError("resource_already_finalized")
    elif op == Operation.FINALIZE_BEGIN and state == LeaseState.ACTIVE:
        state = LeaseState.FINALIZING
    elif op == Operation.FINALIZE_COMMIT and state == LeaseState.FINALIZING:
        if request.resource_id in resources:
            raise ProtocolError("resource_already_finalized")
        resources = resources + (request.resource_id,)
        state = LeaseState.FINALIZED
    elif op == Operation.REVOKE and state in (LeaseState.ACTIVE, LeaseState.FINALIZED):
        state = LeaseState.REVOKING
    elif op == Operation.RELEASE and state == LeaseState.REVOKING:
        release_predicates = (
            evidence_sealed, all_writer_handles_closed,
            job_terminated, durable_release_recorded,
        )
        if any(type(value) is not bool for value in release_predicates):
            raise ProtocolError("release_predicate_type_invalid")
        if not all(release_predicates):
            raise ProtocolError("release_predicates_not_proven")
        state = LeaseState.RELEASED
    elif op == Operation.RECOVER and state not in (LeaseState.RELEASED, LeaseState.UNKNOWN):
        # Recovery never infers release from PID absence or broker restart.
        state = LeaseState.UNKNOWN
    else:
        raise ProtocolError("operation_not_allowed_in_state")

    return replace(
        lease, state=state, last_sequence=request.sequence,
        seen_nonces=lease.seen_nonces + (request.nonce,),
        seen_request_ids=lease.seen_request_ids + (request.request_id,),
        finalized_resources=resources,
    )


def validate_operation_allowlist(operations: tuple[Operation, ...]) -> None:
    if not isinstance(operations, tuple) or not operations:
        raise ProtocolError("operation_allowlist_empty_or_duplicate")
    if any(not isinstance(item, Operation) for item in operations):
        raise ProtocolError("operation_allowlist_contains_unknown")
    if len(set(operations)) != len(operations):
        raise ProtocolError("operation_allowlist_empty_or_duplicate")
    if Operation.RECOVER in operations and len(operations) != 1:
        raise ProtocolError("recovery_must_be_isolated_operation")
