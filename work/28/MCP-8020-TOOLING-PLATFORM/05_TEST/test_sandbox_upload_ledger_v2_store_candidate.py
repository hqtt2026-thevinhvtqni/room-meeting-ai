"""Contract tests for isolated Work28 SQLite V2 ledger candidate.

Authored but not executed in the current MCP Sandbox environment.
"""
import hashlib
import os
import tempfile
import unittest

from sandbox_upload_ledger_v2_store_candidate import (
    LedgerV2Conflict,
    LedgerV2Error,
    SQLiteUploadLedgerV2,
)


class LedgerV2StoreContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "ledger.sqlite3")
        self.ledger = SQLiteUploadLedgerV2(self.db_path)
        self.ledger.initialize_schema()
        self.digest = hashlib.sha256(b"payload").hexdigest()
        self.intent = {
            "intent_id": "INT-1", "upload_id": "UP-1",
            "staging_parent": ".upload-staging", "staging_leaf": "UP-1.part",
            "grant_id": "G-1", "principal_id": "P-1",
            "session_id": "S-1", "canonical_work_id": "CW-1",
            "sandbox_work_id": "SW-1", "mapping_id": "M-1",
            "mapping_version": "1", "destination": "reports/a.bin",
            "expires_at": 1900000000, "policy_version": "PV1",
            "revocation_epoch": 0, "expected_bytes": 7,
            "expected_sha256": self.digest, "chunk_size": 4,
            "chunk_count": 2, "idempotency_key": "idempotency-key-0001",
        }

    def tearDown(self):
        self.tmp.cleanup()

    def _session(self):
        return {
            **self.intent, "upload_id": "UP-1",
            "staging_parent": ".upload-staging", "staging_leaf": "UP-1.part",
            "destination_parent": "reports", "destination_leaf": "a.bin",
            "filesystem_backend_id": "posix-dirfd-v1",
            "location_schema_version": 2, "location_migration_state": "VERIFIED_V2",
            "staging_device": 1, "staging_inode": 2,
        }

    def test_begin_intent_reserves_quota_before_session_exists(self):
        result = self.ledger.reserve_begin_intent(self.intent, 100, 3)
        self.assertEqual(result["state"], "PREPARED")
        self.assertIsNone(self.ledger.by_key("P-1", "CW-1", self.intent["idempotency_key"]))
        self.assertEqual(self.ledger.intents("PREPARED")[0]["intent_id"], "INT-1")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_begin_commit_requires_durable_staging_identity(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3)
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.commit_begin_intent("INT-1", self._session())
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2})
        self.ledger.commit_begin_intent("INT-1", self._session())
        intent = self.ledger.get_intent_by_key("P-1", "CW-1", self.intent["idempotency_key"])
        self.assertEqual((intent["upload_id"], intent["staging_parent"], intent["staging_leaf"]),
                         ("UP-1", ".upload-staging", "UP-1.part"))
        self.assertEqual((intent["staging_device"], intent["staging_inode"]), (1, 2))

    def test_begin_commit_rejects_destination_locator_mismatch(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3)
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2})
        session = self._session()
        session["destination_leaf"] = "other.bin"
        with self.assertRaisesRegex(LedgerV2Conflict, "differs from authorized destination"):
            self.ledger.commit_begin_intent("INT-1", session)
        self.assertIsNone(self.ledger.get("UP-1"))
        self.assertEqual(self.ledger.get_intent("INT-1")["state"], "PREPARED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_begin_commit_rejects_traversal_in_destination_parent(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3)
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2})
        session = self._session()
        session["destination_parent"] = "../reports"
        with self.assertRaisesRegex(LedgerV2Conflict, "invalid destination"):
            self.ledger.commit_begin_intent("INT-1", session)
        self.assertIsNone(self.ledger.get("UP-1"))
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_begin_commit_transfers_intent_to_session_without_double_reserve(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3)
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2})
        self.ledger.commit_begin_intent("INT-1", self._session())
        self.assertEqual(self.ledger.get("UP-1")["state"], "UPLOADING")
        self.assertEqual(self.ledger.intents("PREPARED"), [])
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_duplicate_begin_does_not_reserve_twice(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3)
        self.ledger.reserve_begin_intent(self.intent, 100, 3)
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_begin_idempotency_binding_conflict_fails_closed(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3)
        changed = dict(self.intent, destination="reports/other.bin")
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.reserve_begin_intent(changed, 100, 3)

    def test_intent_abort_releases_exact_reservation(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3)
        self.ledger.abort_begin_intent("INT-1", "RECOVERY_CLEANED")
        self.assertEqual(self.ledger.intents("ABORTED")[0]["intent_id"], "INT-1")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_chunk_geometry_and_terminal_quota_release(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3)
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2})
        self.ledger.commit_begin_intent("INT-1", self._session())
        self.ledger.accept_chunk("UP-1", 0, 0, 4, hashlib.sha256(b"abcd").hexdigest())
        self.ledger.accept_chunk("UP-1", 1, 4, 3, hashlib.sha256(b"efg").hexdigest())
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.accept_chunk("UP-1", 2, 7, 1, self.digest)
        # A zero-byte extra CHUNK previously advanced next_index past
        # chunk_count and permanently made the completed upload unfinalizable.
        with self.assertRaises(LedgerV2Error):
            self.ledger.accept_chunk("UP-1", 2, 7, 0, self.digest)
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.accept_chunk("UP-1", 2, 7, 1, self.digest)
        self.ledger.transition_nonterminal("UP-1", "UPLOADING", "FINALIZING", "FINALIZE")
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.complete_upload("UP-1", {"device": 1, "inode": 2}, self.digest, 7)
        self.ledger.record_published_identity("UP-1", {"device": 1, "inode": 2}, self.digest, 7)
        self.ledger.complete_upload("UP-1", {"device": 1, "inode": 2}, self.digest, 7)
        self.assertEqual(self.ledger.get("UP-1")["state"], "COMPLETED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_terminal_transition_replay_cannot_release_quota_twice(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3)
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2})
        self.ledger.commit_begin_intent("INT-1", self._session())
        self.ledger.transition_nonterminal("UP-1", "UPLOADING", "ABORTING", "ABORT")
        self.ledger.abort_upload("UP-1")
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.abort_upload("UP-1")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_reconcile_detects_missing_quota_row(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3)
        with self.ledger._transaction() as conn:
            conn.execute("DELETE FROM quota WHERE canonical_work_id='CW-1'")
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.reconcile_quota()

    def test_published_identity_is_durable_before_terminal_completion(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3)
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2})
        self.ledger.commit_begin_intent("INT-1", self._session())
        self.ledger.accept_chunk("UP-1", 0, 0, 4, hashlib.sha256(b"abcd").hexdigest())
        self.ledger.accept_chunk("UP-1", 1, 4, 3, hashlib.sha256(b"efg").hexdigest())
        self.ledger.transition_nonterminal("UP-1", "UPLOADING", "FINALIZING", "FINALIZE")
        identity = {"device": 1, "inode": 2}
        self.ledger.record_published_identity("UP-1", identity, self.digest, 7)
        self.assertEqual((self.ledger.get("UP-1")["final_device"],
                          self.ledger.get("UP-1")["final_inode"]), (1, 2))
        self.ledger.record_published_identity("UP-1", identity, self.digest, 7)
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.record_published_identity("UP-1", {"device": 1, "inode": 10}, self.digest, 7)
        self.ledger.complete_upload("UP-1", identity, self.digest, 7)
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_schema_v3_persists_prepared_begin_locator_and_identity(self):
        self.assertEqual(SQLiteUploadLedgerV2.SCHEMA_VERSION, 3)
        self.ledger.reserve_begin_intent(self.intent, 100, 3)
        intent = self.ledger.get_intent_by_key("P-1", "CW-1", self.intent["idempotency_key"])
        self.assertEqual(intent["upload_id"], "UP-1")
        self.assertEqual(intent["staging_leaf"], "UP-1.part")
        self.assertIsNone(intent["staging_inode"])
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2})
        intent = self.ledger.get_intent_by_key("P-1", "CW-1", self.intent["idempotency_key"])
        self.assertEqual((intent["staging_device"], intent["staging_inode"]), (1, 2))


if __name__ == "__main__":
    unittest.main()
