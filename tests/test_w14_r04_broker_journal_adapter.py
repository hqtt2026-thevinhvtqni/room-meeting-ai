from dataclasses import replace

import pytest

from execution_host.r04_broker_ipc_contract import (
    Operation, PeerBinding, ProcessIdentity, Request,
)
from execution_host.r04_broker_journal_adapter import (
    BrokerAdapterError, commit_validated_ipc_request,
    reconcile_validated_ipc_request,
)
from execution_host.r04_canonical_request_digest import canonical_request_digest
from execution_host.r04_durable_lease_journal import SQLiteLeaseJournal


def process(pid, created, image, sid, session=0):
    return ProcessIdentity(pid, created, image, sid, session)


def binding():
    return PeerBinding(
        broker=process(200, 2000, "broker-image", "S-1-5-18"),
        w14=process(100, 1000, "w14-image", "S-1-5-21-100"),
        grant_id="grant-1",
        execution_id="exec-1",
        policy_epoch=7,
        machine_enrollment_id="machine-1",
        lease_id="lease-1",
        lease_generation=1,
        snapshot_id="snapshot-1",
        workspace_root_id="root-1",
        job_identity="job-1",
        channel_nonce="channel-1",
    )


def request(operation=Operation.ACQUIRE, sequence=1, **overrides):
    values = dict(
        operation=operation,
        sequence=sequence,
        request_id=f"request-{sequence}",
        nonce=f"nonce-{sequence}",
        grant_id="grant-1",
        execution_id="exec-1",
        policy_epoch=7,
        machine_enrollment_id="machine-1",
        lease_id="lease-1",
        lease_generation=1,
        snapshot_id="snapshot-1",
        workspace_root_id="root-1",
        job_identity="job-1",
        channel_nonce="channel-1",
        peer=binding().w14,
        resource_id="resource-1" if operation in (Operation.USE, Operation.FINALIZE_COMMIT) else "",
    )
    values.update(overrides)
    return Request(**values)


def journal(tmp_path):
    return SQLiteLeaseJournal(tmp_path / "journal" / "leases.sqlite3")


def test_adapter_derives_acquire_binding_and_digest_inside_boundary(tmp_path):
    store = journal(tmp_path)
    req = request()
    result = commit_validated_ipc_request(store, binding(), req)

    assert (result.lease_id, result.state, result.sequence, result.generation) == (
        "lease-1", "ACTIVE", 1, 1
    )
    receipts = store.get_request_receipts("lease-1", generation=1)
    assert len(receipts) == 1
    assert receipts[0]["operation"] == "ACQUIRE"
    assert receipts[0]["request_digest"] == canonical_request_digest(req)
    assert store.verify_chain("lease-1")


def test_adapter_commits_followup_use_against_current_head(tmp_path):
    store = journal(tmp_path)
    commit_validated_ipc_request(store, binding(), request())
    req = request(Operation.USE, 2)
    result = commit_validated_ipc_request(store, binding(), req)

    assert (result.state, result.sequence, result.generation) == ("ACTIVE", 2, 1)
    receipts = store.get_request_receipts("lease-1", generation=1)
    assert [item["operation"] for item in receipts] == ["ACQUIRE", "USE"]
    assert receipts[1]["request_digest"] == canonical_request_digest(req)
    assert store.verify_chain("lease-1")


@pytest.mark.parametrize(
    "field,value",
    [
        ("grant_id", "grant-other"),
        ("execution_id", "exec-other"),
        ("policy_epoch", 8),
        ("machine_enrollment_id", "machine-other"),
        ("lease_id", "lease-other"),
        ("lease_generation", 2),
        ("snapshot_id", "snapshot-other"),
        ("workspace_root_id", "root-other"),
        ("job_identity", "job-other"),
        ("channel_nonce", "channel-other"),
    ],
)
def test_adapter_rejects_any_request_binding_mismatch_before_write(tmp_path, field, value):
    store = journal(tmp_path)
    req = replace(request(), **{field: value})
    with pytest.raises(BrokerAdapterError, match="request_durable_binding_mismatch"):
        commit_validated_ipc_request(store, binding(), req)
    with pytest.raises(RuntimeError, match="lease_not_found"):
        store.get("lease-1")


def test_adapter_rejects_unmatched_ipc_peer_before_write(tmp_path):
    store = journal(tmp_path)
    req = replace(request(), peer=process(101, 1001, "other-image", "S-1-5-21-101"))
    with pytest.raises(BrokerAdapterError, match="request_peer_binding_mismatch"):
        commit_validated_ipc_request(store, binding(), req)
    with pytest.raises(RuntimeError, match="lease_not_found"):
        store.get("lease-1")


def test_adapter_rejects_acquire_sequence_other_than_one(tmp_path):
    store = journal(tmp_path)
    with pytest.raises(BrokerAdapterError, match="acquire_sequence_must_be_one"):
        commit_validated_ipc_request(store, binding(), request(sequence=2))
    with pytest.raises(RuntimeError, match="lease_not_found"):
        store.get("lease-1")


@pytest.mark.parametrize("operation", [Operation.RELEASE, Operation.RECOVER])
def test_adapter_does_not_route_release_or_recovery_through_request_commit(tmp_path, operation):
    store = journal(tmp_path)
    with pytest.raises(BrokerAdapterError, match="request_operation_not_supported"):
        commit_validated_ipc_request(store, binding(), request(operation))
    with pytest.raises(RuntimeError, match="lease_not_found"):
        store.get("lease-1")


def test_adapter_requires_exact_next_sequence_for_followup_request(tmp_path):
    store = journal(tmp_path)
    commit_validated_ipc_request(store, binding(), request())
    with pytest.raises(BrokerAdapterError, match="request_sequence_not_next"):
        commit_validated_ipc_request(store, binding(), request(Operation.USE, 3))
    assert store.get("lease-1").sequence == 1
    assert len(store.get_request_receipts("lease-1", generation=1)) == 1



def test_adapter_reconciles_lost_acquire_response_without_second_commit(tmp_path):
    from execution_host.r04_lease_binding_reconciliation import ReconcileOutcome

    store = journal(tmp_path)
    req = request()
    commit_validated_ipc_request(store, binding(), req)
    result = reconcile_validated_ipc_request(store, binding(), req)

    assert result.outcome == ReconcileOutcome.COMMITTED_MATCH
    assert result.record is not None
    assert result.record.operation == "ACQUIRE"
    assert result.record.request_digest == canonical_request_digest(req)
    assert store.get("lease-1").sequence == 1
    assert len(store.get_request_receipts("lease-1", generation=1)) == 1


def test_adapter_reconciles_lost_use_response_and_detects_mutated_retry(tmp_path):
    from execution_host.r04_lease_binding_reconciliation import ReconcileOutcome

    store = journal(tmp_path)
    commit_validated_ipc_request(store, binding(), request())
    req = request(Operation.USE, 2)
    commit_validated_ipc_request(store, binding(), req)

    result = reconcile_validated_ipc_request(store, binding(), req)
    assert result.outcome == ReconcileOutcome.COMMITTED_MATCH
    assert result.record is not None
    assert result.record.request_digest == canonical_request_digest(req)

    mutated = replace(req, resource_id="different-resource")
    conflict = reconcile_validated_ipc_request(store, binding(), mutated)
    assert conflict.outcome == ReconcileOutcome.SEQUENCE_CONFLICT
    assert store.get("lease-1").sequence == 2
    assert len(store.get_request_receipts("lease-1", generation=1)) == 2


def test_adapter_reconciles_historical_receipt_but_restart_stays_fenced(tmp_path):
    from execution_host.r04_lease_binding_reconciliation import ReconcileOutcome

    store = journal(tmp_path)
    req = request()
    commit_validated_ipc_request(store, binding(), req)
    store.recover_after_restart("boot-after-acquire")

    result = reconcile_validated_ipc_request(store, binding(), req)
    assert result.outcome == ReconcileOutcome.COMMITTED_MATCH
    assert result.reason == "exact_committed_request_match_lease_now_nonresumable"
    assert store.get("lease-1").state == "UNKNOWN"



def test_adapter_routes_finalize_and_revoke_through_receipt_bearing_transitions(tmp_path):
    store = journal(tmp_path)
    commit_validated_ipc_request(store, binding(), request())

    begin = request(Operation.FINALIZE_BEGIN, 2)
    result = commit_validated_ipc_request(store, binding(), begin)
    assert (result.state, result.sequence) == ("FINALIZING", 2)

    commit = request(Operation.FINALIZE_COMMIT, 3, resource_id="resource-final")
    result = commit_validated_ipc_request(store, binding(), commit)
    assert (result.state, result.sequence) == ("FINALIZED", 3)

    revoke = request(Operation.REVOKE, 4)
    result = commit_validated_ipc_request(store, binding(), revoke)
    assert (result.state, result.sequence) == ("REVOKING", 4)

    receipts = store.get_request_receipts("lease-1", generation=1)
    assert [item["operation"] for item in receipts] == [
        "ACQUIRE", "FINALIZE_BEGIN", "FINALIZE_COMMIT", "REVOKE"
    ]
    assert store.verify_chain("lease-1")


def test_adapter_refuses_not_committed_when_durable_binding_differs(tmp_path):
    store = journal(tmp_path)
    commit_validated_ipc_request(store, binding(), request())

    wrong_binding = replace(binding(), snapshot_id="snapshot-other")
    wrong_request = replace(request(Operation.USE, 2), snapshot_id="snapshot-other")
    with pytest.raises(BrokerAdapterError, match="durable_lease_binding_mismatch"):
        reconcile_validated_ipc_request(store, wrong_binding, wrong_request)

    # The mismatched intent must not be misclassified as safe NOT_COMMITTED.
    assert store.get("lease-1").sequence == 1
    assert len(store.get_request_receipts("lease-1", generation=1)) == 1


def test_adapter_refuses_reconciliation_when_durable_chain_is_corrupt(tmp_path):
    import sqlite3

    store = journal(tmp_path)
    commit_validated_ipc_request(store, binding(), request())
    with sqlite3.connect(store.path) as db:
        db.execute(
            "UPDATE lease_events SET payload_json='{}' "
            "WHERE lease_id='lease-1' AND sequence=1"
        )

    with pytest.raises(BrokerAdapterError, match="durable_binding_unverified"):
        reconcile_validated_ipc_request(store, binding(), request())
