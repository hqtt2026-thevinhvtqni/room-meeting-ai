import sqlite3
import pytest

from execution_host.r04_durable_lease_journal import (
    JournalError, SQLiteLeaseJournal, StaleLeaseError,
)
from execution_host.r04_lease_binding_reconciliation import (
    ReconcileOutcome, RequestIntent,
)

BINDING_FINGERPRINT = "sha256:" + "a" * 64
REQUEST_DIGEST = "sha256:" + "b" * 64


def make_journal(tmp_path):
    return SQLiteLeaseJournal(tmp_path / "broker" / "leases.sqlite3")


def test_create_is_durable_and_event_chain_verifies(tmp_path):
    journal = make_journal(tmp_path)
    lease = journal.create("lease-1", "grant-1", "exec-1", 4,
                           binding_fingerprint=BINDING_FINGERPRINT)
    assert (lease.state, lease.sequence, lease.generation) == ("ACTIVE", 1, 1)
    assert journal.verify_chain("lease-1")


@pytest.mark.parametrize("policy_epoch", [True, False, 1.0, "1", 0, -1])
def test_create_rejects_bool_and_non_positive_or_non_integer_policy_epoch(
    tmp_path, policy_epoch
):
    journal = make_journal(tmp_path)
    with pytest.raises(ValueError, match="policy_epoch_invalid"):
        journal.create("lease-invalid", "grant-1", "exec-1", policy_epoch,
                       binding_fingerprint=BINDING_FINGERPRINT)
    with sqlite3.connect(journal.path) as db:
        assert db.execute("SELECT COUNT(*) FROM lease_heads").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM lease_events").fetchone()[0] == 0


def make_request_intent(**overrides):
    values = {
        "lease_id": "lease-1",
        "lease_generation": 1,
        "sequence": 2,
        "request_id": "request-2",
        "nonce": "nonce-2",
        "operation": "USE",
        "binding_fingerprint": BINDING_FINGERPRINT,
        "request_digest": REQUEST_DIGEST,
    }
    values.update(overrides)
    return RequestIntent(**values)


def test_create_request_persists_acquire_receipt_and_reconciles_lost_response(tmp_path):
    journal = make_journal(tmp_path)
    lease = journal.create_request(
        "lease-1", "grant-1", "exec-1", 4,
        binding_fingerprint=BINDING_FINGERPRINT,
        request_id="acquire-request", nonce="acquire-nonce",
        request_digest=REQUEST_DIGEST,
    )
    assert (lease.state, lease.sequence, lease.generation) == ("ACTIVE", 1, 1)
    assert journal.verify_chain("lease-1")

    receipts = journal.get_request_receipts("lease-1", generation=1)
    assert len(receipts) == 1
    assert receipts[0]["operation"] == "ACQUIRE"
    assert receipts[0]["sequence"] == 1
    result = journal.reconcile_request(make_request_intent(
        sequence=1, request_id="acquire-request", nonce="acquire-nonce",
        operation="ACQUIRE",
    ))
    assert result.outcome == ReconcileOutcome.COMMITTED_MATCH
    assert result.record is not None
    assert result.record.result_state == "ACTIVE"


def test_create_request_receipt_survives_restart_fence_without_resuming_lease(tmp_path):
    journal = make_journal(tmp_path)
    journal.create_request(
        "lease-1", "grant-1", "exec-1", 4,
        binding_fingerprint=BINDING_FINGERPRINT,
        request_id="acquire-request", nonce="acquire-nonce",
        request_digest=REQUEST_DIGEST,
    )
    journal.recover_after_restart("boot-after-acquire")
    result = journal.reconcile_request(make_request_intent(
        sequence=1, request_id="acquire-request", nonce="acquire-nonce",
        operation="ACQUIRE",
    ))
    assert result.outcome == ReconcileOutcome.COMMITTED_MATCH
    assert result.reason == "exact_committed_request_match_lease_now_nonresumable"
    assert journal.get("lease-1").state == "UNKNOWN"


def test_reconcile_request_returns_exact_persisted_result_after_lost_response(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="request-2", nonce="nonce-2", operation="USE",
        binding_fingerprint=BINDING_FINGERPRINT, request_digest=REQUEST_DIGEST,
    )

    result = journal.reconcile_request(make_request_intent())
    assert result.outcome == ReconcileOutcome.COMMITTED_MATCH
    assert result.reason == "exact_committed_request_match"
    assert result.record is not None
    assert result.record.event_hash.startswith("sha256:")


def test_reconcile_request_reports_not_committed_only_for_exact_preceding_head(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)

    result = journal.reconcile_request(make_request_intent())
    assert result.outcome == ReconcileOutcome.NOT_COMMITTED
    assert result.reason == "verified_head_precedes_request"


def test_reconcile_request_fails_unknown_when_event_chain_is_corrupt(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    with sqlite3.connect(journal.path) as db:
        db.execute(
            "UPDATE lease_events SET payload_json='{}' WHERE lease_id='lease-1' AND sequence=1"
        )

    result = journal.reconcile_request(make_request_intent())
    assert result.outcome == ReconcileOutcome.UNKNOWN
    assert result.reason == "durable_head_chain_not_verified"


def test_reconcile_request_returns_historical_match_but_keeps_recovered_lease_fenced(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="request-2", nonce="nonce-2", operation="USE",
        binding_fingerprint=BINDING_FINGERPRINT, request_digest=REQUEST_DIGEST,
    )
    journal.recover_after_restart("boot-after-commit")

    result = journal.reconcile_request(make_request_intent())
    assert result.outcome == ReconcileOutcome.COMMITTED_MATCH
    assert result.reason == "exact_committed_request_match_lease_now_nonresumable"


def test_reconcile_request_returns_unknown_for_acquire_without_durable_receipt(tmp_path):
    journal = make_journal(tmp_path)
    # The current create() writes ACQUIRE_COMMITTED but does not yet persist
    # the original ACQUIRE request ID/nonce receipt.
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)

    intent = make_request_intent(
        sequence=1, request_id="acquire-request", nonce="acquire-nonce",
        operation="ACQUIRE",
    )
    result = journal.reconcile_request(intent)
    assert result.outcome == ReconcileOutcome.UNKNOWN
    assert result.reason == "head_advanced_without_matching_record"


def test_request_receipt_commits_atomically_and_survives_reopen(tmp_path):
    path = tmp_path / "leases.sqlite3"
    journal = SQLiteLeaseJournal(path)
    binding = "sha256:" + "a" * 64
    digest = "sha256:" + "b" * 64
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=binding)

    result = journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="request-2", nonce="nonce-2", operation="USE",
        binding_fingerprint=binding, request_digest=digest,
    )
    assert (result.state, result.sequence, result.generation) == ("ACTIVE", 2, 1)
    assert journal.verify_chain("lease-1")

    reopened = SQLiteLeaseJournal(path)
    receipts = reopened.get_request_receipts("lease-1", generation=1)
    assert len(receipts) == 1
    assert receipts[0]["request_id"] == "request-2"
    assert receipts[0]["nonce"] == "nonce-2"
    assert receipts[0]["operation"] == "USE"
    assert receipts[0]["binding_fingerprint"] == binding
    assert receipts[0]["request_digest"] == digest
    assert receipts[0]["result_state"] == "ACTIVE"
    assert receipts[0]["event_hash"] == reopened.get("lease-1").last_event_hash


@pytest.mark.parametrize("identity_field", ["request_id", "nonce"])
def test_request_receipt_replay_conflict_rolls_back_event_and_head(
    tmp_path, identity_field
):
    journal = make_journal(tmp_path)
    binding = "sha256:" + "a" * 64
    digest = "sha256:" + "b" * 64
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=binding)
    journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="request-2", nonce="nonce-2", operation="USE",
        binding_fingerprint=binding, request_digest=digest,
    )
    before = journal.get("lease-1")
    with pytest.raises(JournalError, match="request_receipt_replay_conflict"):
        journal.commit_request(
            "lease-1", expected_sequence=2, generation=1,
            request_id=("request-2" if identity_field == "request_id" else "request-3"),
            nonce=("nonce-2" if identity_field == "nonce" else "nonce-3"),
            operation="USE", binding_fingerprint=binding,
            request_digest="sha256:" + "c" * 64,
        )
    assert journal.get("lease-1") == before
    with sqlite3.connect(journal.path) as db:
        assert db.execute(
            "SELECT COUNT(*) FROM lease_events WHERE lease_id='lease-1'"
        ).fetchone()[0] == 2
        assert db.execute(
            "SELECT COUNT(*) FROM request_receipts WHERE lease_id='lease-1'"
        ).fetchone()[0] == 1
    assert journal.verify_chain("lease-1")


def test_request_receipt_binding_mismatch_fails_without_mutation(tmp_path):
    journal = make_journal(tmp_path)
    binding = "sha256:" + "a" * 64
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=binding)
    before = journal.get("lease-1")
    with pytest.raises(JournalError, match="request_binding_fingerprint_mismatch"):
        journal.commit_request(
            "lease-1", expected_sequence=1, generation=1,
            request_id="request-2", nonce="nonce-2", operation="USE",
            binding_fingerprint="sha256:" + "c" * 64,
            request_digest="sha256:" + "b" * 64,
        )
    assert journal.get("lease-1") == before
    assert journal.verify_chain("lease-1")


def test_receipt_row_tampering_or_deletion_invalidates_verified_chain(tmp_path):
    journal = make_journal(tmp_path)
    binding = "sha256:" + "a" * 64
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=binding)
    journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="request-2", nonce="nonce-2", operation="USE",
        binding_fingerprint=binding, request_digest="sha256:" + "b" * 64,
    )
    with sqlite3.connect(journal.path) as db:
        db.execute(
            "UPDATE request_receipts SET request_id='forged-request' "
            "WHERE lease_id='lease-1' AND sequence=2"
        )
    assert journal.verify_chain("lease-1") is False
    with pytest.raises(JournalError, match="lease_event_chain_invalid"):
        journal.get_request_receipts("lease-1", generation=1)


def test_receipt_operation_must_match_durable_event_type_even_if_rehashed(tmp_path):
    import json

    journal = make_journal(tmp_path)
    binding = "sha256:" + "a" * 64
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=binding)
    journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="request-2", nonce="nonce-2", operation="USE",
        binding_fingerprint=binding, request_digest="sha256:" + "b" * 64,
    )

    with sqlite3.connect(journal.path) as db:
        row = db.execute(
            "SELECT lease_id,sequence,generation,event_type,state_before,state_after,"
            "payload_json,previous_hash FROM lease_events "
            "WHERE lease_id='lease-1' AND sequence=2"
        ).fetchone()
        payload = json.loads(row[6])
        payload["_request_receipt"]["operation"] = "FINALIZE_BEGIN"
        payload_json = journal._canonical(payload)
        body = {
            "lease_id": row[0], "sequence": row[1], "generation": row[2],
            "event_type": row[3], "state_before": row[4], "state_after": row[5],
            "payload_json": payload_json, "previous_hash": row[7],
        }
        digest = journal._hash_event(body)
        db.execute(
            "UPDATE lease_events SET payload_json=?,event_hash=? "
            "WHERE lease_id='lease-1' AND sequence=2",
            (payload_json, digest),
        )
        db.execute(
            "UPDATE request_receipts SET operation='FINALIZE_BEGIN',event_hash=? "
            "WHERE lease_id='lease-1' AND sequence=2", (digest,),
        )
        db.execute(
            "UPDATE lease_heads SET last_event_hash=? WHERE lease_id='lease-1'",
            (digest,),
        )

    assert journal.verify_chain("lease-1") is False
    with pytest.raises(JournalError, match="lease_event_chain_invalid"):
        journal.get_request_receipts("lease-1", generation=1)


def test_request_receipt_rejects_invalid_digest_and_generation_before_write(tmp_path):
    journal = make_journal(tmp_path)
    binding = "sha256:" + "a" * 64
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=binding)
    before = journal.get("lease-1")
    with pytest.raises(ValueError, match="request_digest_invalid"):
        journal.commit_request(
            "lease-1", expected_sequence=1, generation=1,
            request_id="request-2", nonce="nonce-2", operation="USE",
            binding_fingerprint=binding, request_digest="not-a-digest",
        )
    with pytest.raises(ValueError, match="lease_generation_invalid"):
        journal.commit_request(
            "lease-1", expected_sequence=1, generation=True,
            request_id="request-2", nonce="nonce-2", operation="USE",
            binding_fingerprint=binding, request_digest="sha256:" + "b" * 64,
        )
    assert journal.get("lease-1") == before
    assert journal.verify_chain("lease-1")


def test_restart_fences_active_lease_to_unknown_and_never_releases(tmp_path):
    path = tmp_path / "leases.sqlite3"
    journal = SQLiteLeaseJournal(path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="request-restart", nonce="nonce-restart", operation="USE",
        binding_fingerprint=BINDING_FINGERPRINT, request_digest=REQUEST_DIGEST,
    )

    restarted = SQLiteLeaseJournal(path)
    recovered = restarted.recover_after_restart("boot-2")
    assert len(recovered) == 1
    assert recovered[0].state == "UNKNOWN"
    assert recovered[0].generation == 2
    assert restarted.recover_after_restart("boot-2") == []
    with pytest.raises(JournalError, match="transition_not_allowed"):
        restarted.transition("lease-1", expected_sequence=recovered[0].sequence,
                             event_type="RELEASE_COMMITTED", next_state="RELEASED")
    assert restarted.get("lease-1").state == "UNKNOWN"
    assert restarted.verify_chain("lease-1")


def test_sequence_compare_and_swap_rejects_stale_writer(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="request-finalize", nonce="nonce-finalize",
        operation="FINALIZE_BEGIN", binding_fingerprint=BINDING_FINGERPRINT,
        request_digest=REQUEST_DIGEST,
    )
    with pytest.raises(StaleLeaseError, match="lease_sequence_conflict"):
        journal.commit_request(
            "lease-1", expected_sequence=1, generation=1,
            request_id="request-stale", nonce="nonce-stale",
            operation="FINALIZE_BEGIN", binding_fingerprint=BINDING_FINGERPRINT,
            request_digest=REQUEST_DIGEST,
        )


@pytest.mark.parametrize("expected_sequence", [True, False, 1.0, "1", 0, -1])
def test_transition_rejects_bool_and_non_positive_or_non_integer_expected_sequence(
    tmp_path, expected_sequence
):
    journal = make_journal(tmp_path)
    lease = journal.create("lease-1", "grant-1", "exec-1", 4,
                           binding_fingerprint=BINDING_FINGERPRINT)
    with pytest.raises(ValueError, match="expected_sequence_invalid"):
        journal.commit_request(
            "lease-1", expected_sequence=expected_sequence, generation=1,
            request_id="request-invalid-sequence", nonce="nonce-invalid-sequence",
            operation="USE", binding_fingerprint=BINDING_FINGERPRINT,
            request_digest=REQUEST_DIGEST,
        )
    assert journal.get("lease-1") == lease
    with sqlite3.connect(journal.path) as db:
        assert db.execute(
            "SELECT COUNT(*) FROM lease_events WHERE lease_id='lease-1'"
        ).fetchone()[0] == 1


def test_concurrent_writers_with_same_sequence_have_exactly_one_winner(tmp_path):
    import threading

    path = tmp_path / "leases.sqlite3"
    first = SQLiteLeaseJournal(path)
    second = SQLiteLeaseJournal(path)
    lease = first.create("lease-1", "grant-1", "exec-1", 4,
                         binding_fingerprint=BINDING_FINGERPRINT)
    barrier = threading.Barrier(2)
    outcomes = []
    outcome_lock = threading.Lock()

    def writer(journal, marker):
        barrier.wait(timeout=5)
        try:
            result = journal.commit_request(
                "lease-1", expected_sequence=lease.sequence, generation=1,
                request_id=f"request-writer-{marker}", nonce=f"nonce-writer-{marker}",
                operation="USE", binding_fingerprint=BINDING_FINGERPRINT,
                request_digest=REQUEST_DIGEST,
            )
            outcome = ("success", result.sequence)
        except StaleLeaseError:
            outcome = ("stale", None)
        with outcome_lock:
            outcomes.append(outcome)

    threads = [
        threading.Thread(target=writer, args=(first, "a")),
        threading.Thread(target=writer, args=(second, "b")),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert all(not thread.is_alive() for thread in threads)
    assert sorted(item[0] for item in outcomes) == ["stale", "success"]
    final = first.get("lease-1")
    assert final.sequence == lease.sequence + 1
    assert first.verify_chain("lease-1")
    with sqlite3.connect(path) as db:
        count = db.execute("SELECT COUNT(*) FROM lease_events WHERE lease_id='lease-1'").fetchone()[0]
    assert count == 2


def test_request_lifecycle_event_cannot_bypass_receipt_api(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    before = journal.get("lease-1")
    with pytest.raises(JournalError, match="request_receipt_required"):
        journal.transition(
            "lease-1", expected_sequence=1,
            event_type="USE_COMMITTED", next_state="ACTIVE",
        )
    assert journal.get("lease-1") == before
    assert journal.verify_chain("lease-1")
    with sqlite3.connect(journal.path) as db:
        assert db.execute(
            "SELECT COUNT(*) FROM request_receipts WHERE lease_id='lease-1'"
        ).fetchone()[0] == 0


def test_illegal_state_transition_rolls_back_without_event(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    before = journal.get("lease-1")
    with pytest.raises(JournalError, match="transition_not_allowed"):
        journal.transition("lease-1", expected_sequence=1,
                           event_type="RELEASE_COMMITTED", next_state="RELEASED")
    after = journal.get("lease-1")
    assert after == before
    assert journal.verify_chain("lease-1")


def test_event_hash_chain_detects_tampering(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    with sqlite3.connect(journal.path) as db:
        db.execute("UPDATE lease_events SET payload_json='{}' WHERE lease_id='lease-1'")
    assert journal.verify_chain("lease-1") is False


def test_chain_rejects_semantically_illegal_transition_even_if_hashes_are_recomputed(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="request-tamper", nonce="nonce-tamper", operation="USE",
        binding_fingerprint=BINDING_FINGERPRINT, request_digest=REQUEST_DIGEST,
    )

    # Simulate internally consistent but semantically impossible stored history:
    # recompute the unkeyed event hash and materialized head after changing state.
    with sqlite3.connect(journal.path) as db:
        row = db.execute(
            "SELECT lease_id,sequence,generation,event_type,state_before,payload_json,previous_hash "
            "FROM lease_events WHERE lease_id=? AND sequence=2", ("lease-1",)
        ).fetchone()
        body = {
            "lease_id": row[0], "sequence": row[1], "generation": row[2],
            "event_type": row[3], "state_before": row[4], "state_after": "RELEASED",
            "payload_json": row[5], "previous_hash": row[6],
        }
        digest = journal._hash_event(body)
        db.execute(
            "UPDATE lease_events SET state_after='RELEASED',event_hash=? "
            "WHERE lease_id=? AND sequence=2", (digest, "lease-1")
        )
        db.execute(
            "UPDATE request_receipts SET result_state='RELEASED',event_hash=? "
            "WHERE lease_id=? AND generation=1 AND sequence=2",
            (digest, "lease-1"),
        )
        db.execute(
            "UPDATE lease_heads SET state='RELEASED',last_event_hash=? WHERE lease_id=?",
            (digest, "lease-1"),
        )

    assert journal.verify_chain("lease-1") is False
    with pytest.raises(JournalError, match="lease_event_chain_invalid"):
        journal.recover_after_restart("boot-semantic-corruption")


def test_chain_rejects_noncanonical_or_invalid_event_payload_even_if_rehashed(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="request-invalid-json", nonce="nonce-invalid-json",
        operation="USE", binding_fingerprint=BINDING_FINGERPRINT,
        request_digest=REQUEST_DIGEST,
    )

    # Rehash an invalid JSON payload and align the materialized head. Hash validity
    # must not make malformed event data acceptable to recovery.
    with sqlite3.connect(journal.path) as db:
        row = db.execute(
            "SELECT lease_id,sequence,generation,event_type,state_before,state_after,previous_hash "
            "FROM lease_events WHERE lease_id=? AND sequence=2", ("lease-1",)
        ).fetchone()
        body = {
            "lease_id": row[0], "sequence": row[1], "generation": row[2],
            "event_type": row[3], "state_before": row[4], "state_after": row[5],
            "payload_json": "{not-json}", "previous_hash": row[6],
        }
        digest = journal._hash_event(body)
        db.execute(
            "UPDATE lease_events SET payload_json=?,event_hash=? "
            "WHERE lease_id=? AND sequence=2", ("{not-json}", digest, "lease-1")
        )
        db.execute(
            "UPDATE lease_heads SET last_event_hash=? WHERE lease_id=?", (digest, "lease-1")
        )

    assert journal.verify_chain("lease-1") is False
    with pytest.raises(JournalError, match="lease_event_chain_invalid"):
        journal.recover_after_restart("boot-invalid-payload")


def test_recovery_fails_closed_and_is_atomic_when_any_candidate_chain_is_corrupt(tmp_path):
    journal = make_journal(tmp_path)
    first = journal.create("lease-1", "grant-1", "exec-1", 4,
                           binding_fingerprint="sha256:binding-1")
    second = journal.create("lease-2", "grant-2", "exec-2", 4,
                            binding_fingerprint="sha256:binding-2")
    before = {first.lease_id: first, second.lease_id: second}

    with sqlite3.connect(journal.path) as db:
        db.execute(
            "UPDATE lease_events SET payload_json=? WHERE lease_id=? AND sequence=1",
            ('{"tampered":true}', "lease-2"),
        )

    with pytest.raises(JournalError, match="lease_event_chain_invalid"):
        journal.recover_after_restart("boot-corrupt")

    assert journal.get("lease-1") == before["lease-1"]
    assert journal.get("lease-2") == before["lease-2"]
    with sqlite3.connect(journal.path) as db:
        fence_count = db.execute(
            "SELECT COUNT(*) FROM lease_events WHERE event_type='RECOVERY_FENCE'"
        ).fetchone()[0]
    assert fence_count == 0
    assert journal.verify_chain("lease-1") is True
    assert journal.verify_chain("lease-2") is False


def test_verify_chain_rejects_head_sequence_mismatch(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    with sqlite3.connect(journal.path) as db:
        db.execute("UPDATE lease_heads SET sequence=2 WHERE lease_id='lease-1'")
    assert journal.verify_chain("lease-1") is False


@pytest.mark.parametrize(
    ("column", "tampered_value"),
    [
        ("state", "UNKNOWN"),
        ("generation", 9),
        ("grant_id", "grant-forged"),
        ("execution_id", "execution-forged"),
        ("policy_epoch", 99),
    ],
)
def test_materialized_head_tampering_is_detected_against_genesis_and_tail(
    tmp_path, column, tampered_value
):
    journal = make_journal(tmp_path)
    lease = journal.create("lease-1", "grant-1", "exec-1", 4,
                           binding_fingerprint=BINDING_FINGERPRINT)

    # Column comes from a fixed test allowlist; no caller input reaches SQL.
    with sqlite3.connect(journal.path) as db:
        db.execute(f"UPDATE lease_heads SET {column}=? WHERE lease_id=?",
                   (tampered_value, "lease-1"))

    assert journal.verify_chain("lease-1") is False
    with pytest.raises(JournalError, match="lease_event_chain_invalid"):
        journal.transition("lease-1", expected_sequence=lease.sequence,
                           event_type="USE_COMMITTED", next_state="ACTIVE")


def test_recovery_validates_already_unknown_heads_before_fencing_other_leases(tmp_path):
    journal = make_journal(tmp_path)
    active = journal.create("lease-active", "grant-1", "exec-1", 4,
                            binding_fingerprint="sha256:binding-1")
    fenced = journal.create("lease-unknown", "grant-2", "exec-2", 4,
                            binding_fingerprint="sha256:binding-2")

    # A corrupted head marked UNKNOWN must not be silently skipped by recovery.
    with sqlite3.connect(journal.path) as db:
        db.execute("UPDATE lease_heads SET state='UNKNOWN' WHERE lease_id=?",
                   ("lease-unknown",))

    with pytest.raises(JournalError, match="lease_event_chain_invalid"):
        journal.recover_after_restart("boot-corrupt-head")

    assert journal.get("lease-active") == active
    assert journal.get("lease-unknown").state == "UNKNOWN"
    with sqlite3.connect(journal.path) as db:
        assert db.execute(
            "SELECT COUNT(*) FROM lease_events WHERE event_type='RECOVERY_FENCE'"
        ).fetchone()[0] == 0
    assert journal.verify_chain("lease-active") is True
    assert journal.verify_chain("lease-unknown") is False


def test_transition_fails_closed_without_extending_corrupt_chain(tmp_path):
    journal = make_journal(tmp_path)
    lease = journal.create("lease-1", "grant-1", "exec-1", 4,
                           binding_fingerprint=BINDING_FINGERPRINT)
    with sqlite3.connect(journal.path) as db:
        db.execute(
            "UPDATE lease_events SET payload_json=? WHERE lease_id=? AND sequence=1",
            ('{"tampered":true}', "lease-1"),
        )

    with pytest.raises(JournalError, match="lease_event_chain_invalid"):
        journal.transition("lease-1", expected_sequence=lease.sequence,
                           event_type="USE_COMMITTED", next_state="ACTIVE")

    after = journal.get("lease-1")
    assert after == lease
    with sqlite3.connect(journal.path) as db:
        count = db.execute("SELECT COUNT(*) FROM lease_events WHERE lease_id='lease-1'").fetchone()[0]
    assert count == 1
    assert journal.verify_chain("lease-1") is False


def test_missing_lease_is_not_reconstructed_from_event_guess(tmp_path):
    journal = make_journal(tmp_path)
    with pytest.raises(JournalError, match="lease_not_found"):
        journal.get("missing")


def test_database_connection_is_closed_when_read_raises(tmp_path, monkeypatch):
    journal = make_journal(tmp_path)
    real_connection = journal._connect()

    class TrackedConnection:
        closed = False

        def __getattr__(self, name):
            return getattr(real_connection, name)

        def close(self):
            self.closed = True
            real_connection.close()

    tracked = TrackedConnection()
    monkeypatch.setattr(journal, "_connect", lambda: tracked)

    with pytest.raises(JournalError, match="lease_not_found"):
        journal.get("missing")

    assert tracked.closed is True


def test_dispatch_intent_commits_atomically_with_use_receipt_and_is_not_execution_proof(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)

    result = journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="dispatch-request", nonce="dispatch-nonce",
        operation="USE", binding_fingerprint=BINDING_FINGERPRINT,
        request_digest=REQUEST_DIGEST, dispatch_id="dispatch-1",
    )

    assert (result.state, result.sequence, result.generation) == ("ACTIVE", 2, 1)
    assert journal.verify_chain("lease-1")
    receipts = journal.get_request_receipts("lease-1", generation=1)
    assert len(receipts) == 1
    assert receipts[0]["request_id"] == "dispatch-request"
    intent = journal.get_dispatch_intent("lease-1", "dispatch-1")
    assert intent is not None
    assert intent["state"] == "INTENT"
    assert intent["event_hash"] == receipts[0]["event_hash"]
    assert intent["recovery_disposition"] == "INTENT_ONLY_NOT_EXECUTION_PROOF"
    with sqlite3.connect(journal.path) as db:
        assert db.execute(
            "SELECT COUNT(*) FROM dispatch_outbox WHERE lease_id='lease-1'"
        ).fetchone()[0] == 1


def test_dispatch_intent_is_restricted_to_use_and_rejects_bad_id_before_write(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    before = journal.get("lease-1")

    with pytest.raises(JournalError, match="dispatch_intent_requires_use_operation"):
        journal.commit_request(
            "lease-1", expected_sequence=1, generation=1,
            request_id="finalize-request", nonce="finalize-nonce",
            operation="FINALIZE_BEGIN", binding_fingerprint=BINDING_FINGERPRINT,
            request_digest=REQUEST_DIGEST, dispatch_id="dispatch-1",
        )
    with pytest.raises(ValueError, match="dispatch_id_invalid"):
        journal.commit_request(
            "lease-1", expected_sequence=1, generation=1,
            request_id="dispatch-request", nonce="dispatch-nonce",
            operation="USE", binding_fingerprint=BINDING_FINGERPRINT,
            request_digest=REQUEST_DIGEST, dispatch_id="bad\\x00id",
        )
    assert journal.get("lease-1") == before
    assert journal.verify_chain("lease-1")


def test_only_one_dispatch_intent_is_allowed_per_lease_generation(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="dispatch-request-1", nonce="dispatch-nonce-1",
        operation="USE", binding_fingerprint=BINDING_FINGERPRINT,
        request_digest=REQUEST_DIGEST, dispatch_id="dispatch-1",
    )
    before = journal.get("lease-1")

    with pytest.raises(JournalError, match="request_receipt_replay_conflict"):
        journal.commit_request(
            "lease-1", expected_sequence=2, generation=1,
            request_id="dispatch-request-2", nonce="dispatch-nonce-2",
            operation="USE", binding_fingerprint=BINDING_FINGERPRINT,
            request_digest=REQUEST_DIGEST, dispatch_id="dispatch-2",
        )
    assert journal.get("lease-1") == before
    assert journal.verify_chain("lease-1")
    assert journal.get_dispatch_intent("lease-1", "dispatch-1")["state"] == "INTENT"
    assert journal.get_dispatch_intent("lease-1", "dispatch-2") is None


def test_dispatch_outbox_tampering_invalidates_verified_chain(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="dispatch-request", nonce="dispatch-nonce",
        operation="USE", binding_fingerprint=BINDING_FINGERPRINT,
        request_digest=REQUEST_DIGEST, dispatch_id="dispatch-1",
    )
    with sqlite3.connect(journal.path) as db:
        db.execute(
            "UPDATE dispatch_outbox SET dispatch_id='forged-dispatch' "
            "WHERE lease_id='lease-1' AND generation=1"
        )

    assert journal.verify_chain("lease-1") is False
    with pytest.raises(JournalError, match="lease_event_chain_invalid"):
        journal.get_dispatch_intent("lease-1", "dispatch-1")


def test_restart_fences_dispatch_intent_as_unknown_and_never_authorizes_redispatch(tmp_path):
    path = tmp_path / "leases.sqlite3"
    journal = SQLiteLeaseJournal(path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint=BINDING_FINGERPRINT)
    journal.commit_request(
        "lease-1", expected_sequence=1, generation=1,
        request_id="dispatch-request", nonce="dispatch-nonce",
        operation="USE", binding_fingerprint=BINDING_FINGERPRINT,
        request_digest=REQUEST_DIGEST, dispatch_id="dispatch-1",
    )

    restarted = SQLiteLeaseJournal(path)
    recovered = restarted.recover_after_restart("broker-restart-2")
    assert recovered[0].state == "UNKNOWN"
    intent = restarted.get_dispatch_intent("lease-1", "dispatch-1")
    assert intent is not None
    assert intent["state"] == "INTENT"
    assert intent["recovery_disposition"] == "UNKNOWN_NO_REDISPATCH"
    assert restarted.verify_chain("lease-1")
