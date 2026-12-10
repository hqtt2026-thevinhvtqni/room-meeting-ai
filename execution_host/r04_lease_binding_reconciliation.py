"""Non-authoritative canonical lease binding and commit reconciliation model.

Pure deterministic helpers only. No SQLite access, IPC, OS identity lookup,
cryptographic authentication, worker dispatch, persistence or authority.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import re


class ReconciliationError(ValueError):
    pass


class ReconcileOutcome(str, Enum):
    COMMITTED_MATCH = "COMMITTED_MATCH"
    SEQUENCE_CONFLICT = "SEQUENCE_CONFLICT"
    NOT_COMMITTED = "NOT_COMMITTED"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class DurableLeaseBinding:
    machine_enrollment_id: str
    lease_id: str
    lease_generation: int
    grant_id: str
    execution_id: str
    policy_epoch: int
    snapshot_id: str
    workspace_root_id: str
    job_identity: str

    def validate(self) -> None:
        for name in (
            "machine_enrollment_id", "lease_id", "grant_id", "execution_id",
            "snapshot_id", "workspace_root_id", "job_identity",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ReconciliationError(f"{name}_required")
        if type(self.lease_generation) is not int or self.lease_generation <= 0:
            raise ReconciliationError("lease_generation_invalid")
        if type(self.policy_epoch) is not int or self.policy_epoch <= 0:
            raise ReconciliationError("policy_epoch_invalid")

    def canonical_bytes(self) -> bytes:
        self.validate()
        document = {
            "machine_enrollment_id": self.machine_enrollment_id,
            "lease_id": self.lease_id,
            "lease_generation": self.lease_generation,
            "grant_id": self.grant_id,
            "execution_id": self.execution_id,
            "policy_epoch": self.policy_epoch,
            "snapshot_id": self.snapshot_id,
            "workspace_root_id": self.workspace_root_id,
            "job_identity": self.job_identity,
        }
        return json.dumps(
            document, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")

    def fingerprint(self) -> str:
        """Unkeyed consistency fingerprint, not authentication or a trust anchor."""
        return "sha256:" + hashlib.sha256(self.canonical_bytes()).hexdigest()


@dataclass(frozen=True)
class RequestIntent:
    lease_id: str
    lease_generation: int
    sequence: int
    request_id: str
    nonce: str
    operation: str
    binding_fingerprint: str
    request_digest: str

    def validate(self) -> None:
        if not isinstance(self.lease_id, str) or not self.lease_id.strip():
            raise ReconciliationError("lease_id_required")
        if type(self.lease_generation) is not int or self.lease_generation <= 0:
            raise ReconciliationError("lease_generation_invalid")
        if type(self.sequence) is not int or self.sequence <= 0:
            raise ReconciliationError("sequence_invalid")
        for name in ("request_id", "nonce", "operation"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ReconciliationError(f"{name}_required")
        _validate_sha256(self.binding_fingerprint, "binding_fingerprint_invalid")
        _validate_sha256(self.request_digest, "request_digest_invalid")


@dataclass(frozen=True)
class CommittedRequest:
    lease_id: str
    lease_generation: int
    sequence: int
    request_id: str
    nonce: str
    operation: str
    binding_fingerprint: str
    request_digest: str
    result_state: str
    event_hash: str

    def validate(self) -> None:
        intent = RequestIntent(
            lease_id=self.lease_id,
            lease_generation=self.lease_generation,
            sequence=self.sequence,
            request_id=self.request_id,
            nonce=self.nonce,
            operation=self.operation,
            binding_fingerprint=self.binding_fingerprint,
            request_digest=self.request_digest,
        )
        intent.validate()
        if not isinstance(self.result_state, str) or not self.result_state.strip():
            raise ReconciliationError("result_state_required")
        _validate_sha256(self.event_hash, "event_hash_invalid")


@dataclass(frozen=True)
class ReconciliationResult:
    outcome: ReconcileOutcome
    reason: str
    record: CommittedRequest | None = None


def _validate_sha256(value: str, error_code: str) -> None:
    if not isinstance(value, str) or re.fullmatch(r"sha256:[0-9a-f]{64}", value) is None:
        raise ReconciliationError(error_code)


def reconcile_committed_request(
    intent: RequestIntent,
    *,
    durable_head_sequence: int,
    durable_head_generation: int,
    durable_head_state: str,
    head_chain_verified: bool,
    records: tuple[CommittedRequest, ...],
) -> ReconciliationResult:
    """Classify a retry from durable evidence; never dispatches or authorizes work."""
    intent.validate()
    if type(durable_head_sequence) is not int or durable_head_sequence < 0:
        raise ReconciliationError("durable_head_sequence_invalid")
    if type(durable_head_generation) is not int or durable_head_generation <= 0:
        raise ReconciliationError("durable_head_generation_invalid")
    if not isinstance(durable_head_state, str) or not durable_head_state.strip():
        raise ReconciliationError("durable_head_state_required")
    if type(head_chain_verified) is not bool:
        raise ReconciliationError("head_chain_verified_must_be_bool")
    if not isinstance(records, tuple):
        raise ReconciliationError("records_must_be_tuple")

    try:
        for record in records:
            record.validate()
    except ReconciliationError:
        return ReconciliationResult(ReconcileOutcome.UNKNOWN, "committed_record_invalid")

    if not head_chain_verified:
        return ReconciliationResult(ReconcileOutcome.UNKNOWN, "durable_head_chain_not_verified")
    known_states = {"ACTIVE", "FINALIZING", "FINALIZED", "REVOKING", "RELEASED", "UNKNOWN"}
    if durable_head_state not in known_states:
        return ReconciliationResult(ReconcileOutcome.UNKNOWN, "durable_head_state_invalid")

    same_slot = [
        record for record in records
        if (record.lease_id, record.lease_generation, record.sequence)
        == (intent.lease_id, intent.lease_generation, intent.sequence)
    ]
    if len(same_slot) > 1:
        return ReconciliationResult(ReconcileOutcome.UNKNOWN, "duplicate_durable_sequence_record")
    if same_slot:
        record = same_slot[0]
        matches = (
            record.request_id == intent.request_id
            and record.nonce == intent.nonce
            and record.operation == intent.operation
            and record.binding_fingerprint == intent.binding_fingerprint
            and record.request_digest == intent.request_digest
        )
        if matches:
            if durable_head_sequence < intent.sequence or durable_head_generation < intent.lease_generation:
                return ReconciliationResult(
                    ReconcileOutcome.UNKNOWN, "committed_record_ahead_of_verified_head"
                )
            reason = (
                "exact_committed_request_match_lease_now_nonresumable"
                if durable_head_state in ("UNKNOWN", "RELEASED")
                else "exact_committed_request_match"
            )
            return ReconciliationResult(ReconcileOutcome.COMMITTED_MATCH, reason, record)
        return ReconciliationResult(
            ReconcileOutcome.SEQUENCE_CONFLICT, "durable_sequence_has_different_request"
        )

    reused_identity = [
        record for record in records
        if record.lease_id == intent.lease_id
        and record.lease_generation == intent.lease_generation
        and (record.request_id == intent.request_id or record.nonce == intent.nonce)
    ]
    if reused_identity:
        return ReconciliationResult(
            ReconcileOutcome.SEQUENCE_CONFLICT, "request_id_or_nonce_used_at_different_sequence"
        )

    if durable_head_generation != intent.lease_generation:
        return ReconciliationResult(ReconcileOutcome.UNKNOWN, "lease_generation_mismatch")
    if durable_head_state in ("UNKNOWN", "RELEASED"):
        return ReconciliationResult(ReconcileOutcome.UNKNOWN, "lease_state_not_resumable")
    if durable_head_sequence == intent.sequence - 1:
        return ReconciliationResult(ReconcileOutcome.NOT_COMMITTED, "verified_head_precedes_request")
    if durable_head_sequence >= intent.sequence:
        return ReconciliationResult(ReconcileOutcome.UNKNOWN, "head_advanced_without_matching_record")
    return ReconciliationResult(ReconcileOutcome.UNKNOWN, "sequence_gap_or_inconsistent_head")
