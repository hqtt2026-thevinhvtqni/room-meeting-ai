from dataclasses import replace
import pytest

from execution_host.r04_lease_binding_reconciliation import (
    CommittedRequest, DurableLeaseBinding, ReconcileOutcome, ReconciliationError,
    RequestIntent, reconcile_committed_request,
)


def binding():
    return DurableLeaseBinding(
        machine_enrollment_id="machine-A",
        lease_id="lease-A",
        lease_generation=3,
        grant_id="grant-A",
        execution_id="exec-A",
        policy_epoch=7,
        snapshot_id="snapshot-A",
        workspace_root_id="root-A",
        job_identity="job-A",
    )


def intent():
    return RequestIntent(
        lease_id="lease-A",
        lease_generation=3,
        sequence=2,
        request_id="request-2",
        nonce="nonce-2",
        operation="USE",
        binding_fingerprint=binding().fingerprint(),
        request_digest="sha256:" + "a" * 64,
    )


def committed():
    i = intent()
    return CommittedRequest(
        lease_id=i.lease_id,
        lease_generation=i.lease_generation,
        sequence=i.sequence,
        request_id=i.request_id,
        nonce=i.nonce,
        operation=i.operation,
        binding_fingerprint=i.binding_fingerprint,
        request_digest=i.request_digest,
        result_state="ACTIVE",
        event_hash="sha256:" + "b" * 64,
    )


def reconcile(i, records=(), **overrides):
    args = {
        "durable_head_sequence": 1,
        "durable_head_generation": 3,
        "durable_head_state": "ACTIVE",
        "head_chain_verified": True,
        "records": records,
    }
    args.update(overrides)
    return reconcile_committed_request(i, **args)


def test_binding_fingerprint_is_canonical_and_stable():
    first = binding()
    second = binding()
    assert first.canonical_bytes() == second.canonical_bytes()
    assert first.fingerprint() == second.fingerprint()
    assert first.fingerprint().startswith("sha256:")


@pytest.mark.parametrize(
    "field,value",
    [
        ("machine_enrollment_id", "machine-B"),
        ("lease_id", "lease-B"),
        ("lease_generation", 4),
        ("grant_id", "grant-B"),
        ("execution_id", "exec-B"),
        ("policy_epoch", 8),
        ("snapshot_id", "snapshot-B"),
        ("workspace_root_id", "root-B"),
        ("job_identity", "job-B"),
    ],
)
def test_each_durable_binding_field_changes_fingerprint(field, value):
    original = binding()
    changed = replace(original, **{field: value})
    assert changed.fingerprint() != original.fingerprint()


@pytest.mark.parametrize("field,value", [
    ("lease_generation", True), ("lease_generation", 3.0),
    ("policy_epoch", False), ("policy_epoch", 7.0),
])
def test_binding_rejects_bool_and_float_epoch_fields(field, value):
    with pytest.raises(ReconciliationError):
        replace(binding(), **{field: value}).fingerprint()


def test_exact_committed_request_match_returns_prior_result_without_dispatch():
    record = committed()
    result = reconcile(intent(), (record,), durable_head_sequence=2)
    assert result.outcome == ReconcileOutcome.COMMITTED_MATCH
    assert result.record == record
    assert result.reason == "exact_committed_request_match"


def test_exact_record_is_not_trusted_when_head_chain_is_unverified():
    result = reconcile(
        intent(), (committed(),), durable_head_sequence=2,
        head_chain_verified=False,
    )
    assert result.outcome == ReconcileOutcome.UNKNOWN
    assert result.reason == "durable_head_chain_not_verified"


def test_record_ahead_of_verified_head_is_unknown():
    result = reconcile(intent(), (committed(),), durable_head_sequence=1)
    assert result.outcome == ReconcileOutcome.UNKNOWN
    assert result.reason == "committed_record_ahead_of_verified_head"


def test_historical_commit_can_be_matched_but_nonresumable_head_stays_fenced():
    result = reconcile(
        intent(), (committed(),), durable_head_sequence=2,
        durable_head_state="UNKNOWN",
    )
    assert result.outcome == ReconcileOutcome.COMMITTED_MATCH
    assert result.reason == "exact_committed_request_match_lease_now_nonresumable"


@pytest.mark.parametrize(
    "field,value",
    [
        ("request_id", "other-request"),
        ("nonce", "other-nonce"),
        ("operation", "FINALIZE"),
        ("binding_fingerprint", "sha256:" + "c" * 64),
        ("request_digest", "sha256:" + "d" * 64),
    ],
)
def test_same_sequence_with_different_request_is_conflict(field, value):
    record = replace(committed(), **{field: value})
    result = reconcile(intent(), (record,), durable_head_sequence=2)
    assert result.outcome == ReconcileOutcome.SEQUENCE_CONFLICT


def test_request_id_reused_at_another_sequence_is_conflict():
    record = replace(committed(), sequence=1)
    result = reconcile(intent(), (record,), durable_head_sequence=1)
    assert result.outcome == ReconcileOutcome.SEQUENCE_CONFLICT


def test_verified_head_one_sequence_before_request_is_not_committed():
    result = reconcile(intent(), ())
    assert result.outcome == ReconcileOutcome.NOT_COMMITTED


def test_head_advanced_without_matching_record_is_unknown():
    result = reconcile(intent(), (), durable_head_sequence=3)
    assert result.outcome == ReconcileOutcome.UNKNOWN


def test_unverified_head_or_generation_mismatch_is_unknown():
    assert reconcile(intent(), (), head_chain_verified=False).outcome == ReconcileOutcome.UNKNOWN
    assert reconcile(intent(), (), durable_head_generation=4).outcome == ReconcileOutcome.UNKNOWN


@pytest.mark.parametrize("state", ["UNKNOWN", "RELEASED"])
def test_nonresumable_head_state_is_unknown(state):
    result = reconcile(intent(), (), durable_head_state=state)
    assert result.outcome == ReconcileOutcome.UNKNOWN


def test_duplicate_durable_records_for_one_sequence_are_unknown():
    record = committed()
    result = reconcile(intent(), (record, record), durable_head_sequence=2)
    assert result.outcome == ReconcileOutcome.UNKNOWN
    assert result.reason == "duplicate_durable_sequence_record"


def test_invalid_durable_record_is_unknown():
    record = replace(committed(), event_hash="not-a-hash")
    result = reconcile(intent(), (record,), durable_head_sequence=2)
    assert result.outcome == ReconcileOutcome.UNKNOWN
    assert result.reason == "committed_record_invalid"


def test_unknown_durable_head_state_is_not_treated_as_resumable():
    result = reconcile(intent(), (), durable_head_state="MADE_UP_STATE")
    assert result.outcome == ReconcileOutcome.UNKNOWN
    assert result.reason == "durable_head_state_invalid"


def test_malformed_head_arguments_are_rejected():
    with pytest.raises(ReconciliationError, match="durable_head_sequence_invalid"):
        reconcile(intent(), (), durable_head_sequence=True)
    with pytest.raises(ReconciliationError, match="head_chain_verified_must_be_bool"):
        reconcile(intent(), (), head_chain_verified=1)
