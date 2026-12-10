import sqlite3
import pytest

from execution_host.r04_durable_lease_journal import (
    JournalError, SQLiteLeaseJournal, StaleLeaseError,
)


def make_journal(tmp_path):
    return SQLiteLeaseJournal(tmp_path / "broker" / "leases.sqlite3")


def test_create_is_durable_and_event_chain_verifies(tmp_path):
    journal = make_journal(tmp_path)
    lease = journal.create("lease-1", "grant-1", "exec-1", 4,
                           binding_fingerprint="sha256:binding")
    assert (lease.state, lease.sequence, lease.generation) == ("ACTIVE", 1, 1)
    assert journal.verify_chain("lease-1")


def test_restart_fences_active_lease_to_unknown_and_never_releases(tmp_path):
    path = tmp_path / "leases.sqlite3"
    journal = SQLiteLeaseJournal(path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint="sha256:binding")
    journal.transition("lease-1", expected_sequence=1,
                       event_type="USE_COMMITTED", next_state="ACTIVE",
                       payload={"resource": "evidence-root"})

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
                   binding_fingerprint="sha256:binding")
    journal.transition("lease-1", expected_sequence=1,
                       event_type="FINALIZE_STARTED", next_state="FINALIZING")
    with pytest.raises(StaleLeaseError, match="lease_sequence_conflict"):
        journal.transition("lease-1", expected_sequence=1,
                           event_type="FINALIZE_STARTED", next_state="FINALIZING")


def test_illegal_state_transition_rolls_back_without_event(tmp_path):
    journal = make_journal(tmp_path)
    journal.create("lease-1", "grant-1", "exec-1", 4,
                   binding_fingerprint="sha256:binding")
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
                   binding_fingerprint="sha256:binding")
    with sqlite3.connect(journal.path) as db:
        db.execute("UPDATE lease_events SET payload_json='{}' WHERE lease_id='lease-1'")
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
