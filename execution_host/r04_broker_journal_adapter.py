"""Fail-closed typed adapter from validated R-04 IPC objects to SQLite receipts.

This adapter is not an IPC server and does not authenticate Windows peers.
Its caller MUST obtain PeerBinding and Request fields from authenticated
Named Pipe / Windows token / process-handle evidence and authoritative Core
lease/grant data. It verifies structural binding equality, derives both
unkeyed digests itself, then calls the durable journal.
"""
from __future__ import annotations

from execution_host.r04_broker_ipc_contract import (
    Operation,
    PeerBinding,
    Request,
)
from execution_host.r04_canonical_request_digest import (
    canonical_request_digest,
    durable_binding_from_peer,
)
from execution_host.r04_durable_lease_journal import (
    LeaseRecord,
    SQLiteLeaseJournal,
)


class BrokerAdapterError(ValueError):
    """Request cannot be safely committed through this typed adapter."""


_OPERATION_NAMES = {
    Operation.USE: "USE",
    Operation.FINALIZE_BEGIN: "FINALIZE_BEGIN",
    Operation.FINALIZE_COMMIT: "FINALIZE_COMMIT",
    Operation.REVOKE: "REVOKE",
}


def _require_request_matches_binding(
    binding: PeerBinding,
    request: Request,
) -> None:
    binding.validate()
    request.validate_shape()
    expected = (
        binding.grant_id,
        binding.execution_id,
        binding.policy_epoch,
        binding.machine_enrollment_id,
        binding.lease_id,
        binding.lease_generation,
        binding.snapshot_id,
        binding.workspace_root_id,
        binding.job_identity,
        binding.channel_nonce,
    )
    actual = (
        request.grant_id,
        request.execution_id,
        request.policy_epoch,
        request.machine_enrollment_id,
        request.lease_id,
        request.lease_generation,
        request.snapshot_id,
        request.workspace_root_id,
        request.job_identity,
        request.channel_nonce,
    )
    if actual != expected:
        raise BrokerAdapterError("request_durable_binding_mismatch")
    if request.peer != binding.w14:
        raise BrokerAdapterError("request_peer_binding_mismatch")


def commit_validated_ipc_request(
    journal: SQLiteLeaseJournal,
    binding: PeerBinding,
    request: Request,
) -> LeaseRecord:
    """Derive binding/digest internally and commit one supported request.

    ACQUIRE is sequence 1 and uses create_request(). Subsequent supported
    lifecycle requests must be exactly head.sequence + 1 and use the current
    durable generation. RELEASE and RECOVER are intentionally not dispatched
    through this request-receipt adapter.
    """
    if not isinstance(journal, SQLiteLeaseJournal):
        raise BrokerAdapterError("journal_invalid")
    if not isinstance(binding, PeerBinding):
        raise BrokerAdapterError("peer_binding_invalid")
    if not isinstance(request, Request):
        raise BrokerAdapterError("request_invalid")

    _require_request_matches_binding(binding, request)
    durable = durable_binding_from_peer(binding)
    fingerprint = durable.fingerprint()
    request_digest = canonical_request_digest(request)

    if request.operation is Operation.ACQUIRE:
        if request.sequence != 1:
            raise BrokerAdapterError("acquire_sequence_must_be_one")
        return journal.create_request(
            request.lease_id,
            request.grant_id,
            request.execution_id,
            request.policy_epoch,
            binding_fingerprint=fingerprint,
            request_id=request.request_id,
            nonce=request.nonce,
            request_digest=request_digest,
        )

    operation = _OPERATION_NAMES.get(request.operation)
    if operation is None:
        raise BrokerAdapterError("request_operation_not_supported")

    head = journal.get(request.lease_id)
    if (
        head.grant_id != binding.grant_id
        or head.execution_id != binding.execution_id
        or head.policy_epoch != binding.policy_epoch
        or head.generation != binding.lease_generation
    ):
        raise BrokerAdapterError("durable_lease_head_binding_mismatch")
    if request.sequence != head.sequence + 1:
        raise BrokerAdapterError("request_sequence_not_next")

    return journal.commit_request(
        request.lease_id,
        expected_sequence=head.sequence,
        generation=head.generation,
        request_id=request.request_id,
        nonce=request.nonce,
        operation=operation,
        binding_fingerprint=fingerprint,
        request_digest=request_digest,
    )



def reconcile_validated_ipc_request(
    journal: SQLiteLeaseJournal,
    binding: PeerBinding,
    request: Request,
):
    """Classify a possibly lost IPC response using only verified durable receipts.

    This is read-only. COMMITTED_MATCH is not permission to dispatch again or
    resume a worker; after restart the journal may still be fenced UNKNOWN.
    """
    from execution_host.r04_lease_binding_reconciliation import RequestIntent

    if not isinstance(journal, SQLiteLeaseJournal):
        raise BrokerAdapterError("journal_invalid")
    if not isinstance(binding, PeerBinding):
        raise BrokerAdapterError("peer_binding_invalid")
    if not isinstance(request, Request):
        raise BrokerAdapterError("request_invalid")

    _require_request_matches_binding(binding, request)
    fingerprint = durable_binding_from_peer(binding).fingerprint()
    try:
        persisted_fingerprint = journal.get_binding_fingerprint(request.lease_id)
    except Exception as exc:
        raise BrokerAdapterError("durable_binding_unverified") from exc
    if persisted_fingerprint != fingerprint:
        raise BrokerAdapterError("durable_lease_binding_mismatch")
    digest = canonical_request_digest(request)
    intent = RequestIntent(
        lease_id=request.lease_id,
        lease_generation=request.lease_generation,
        sequence=request.sequence,
        request_id=request.request_id,
        nonce=request.nonce,
        operation=request.operation.value,
        binding_fingerprint=fingerprint,
        request_digest=digest,
    )
    return journal.reconcile_request(intent)
