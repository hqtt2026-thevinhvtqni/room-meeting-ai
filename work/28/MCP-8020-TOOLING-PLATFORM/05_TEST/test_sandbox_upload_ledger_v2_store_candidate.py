"""Contract tests for isolated Work28 SQLite V2 ledger candidate.

Authored but not executed in the current MCP Sandbox environment.
"""
import hashlib
import os
import tempfile
import unittest
import sqlite3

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

    def _authority(self, upload_id="UP-1", **changes):
        row = self.ledger.get(upload_id)
        if row is None:
            row = self.ledger.get_intent("INT-1") or self.intent
        keys = ("grant_id", "session_id", "principal_id", "canonical_work_id",
                "mapping_id", "mapping_version", "policy_version",
                "revocation_epoch", "expires_at")
        context = {key: row[key] for key in keys}
        context["authority_expires_at"] = 1900000300
        context.update(changes)
        return context

    def test_begin_intent_reserves_quota_before_session_exists(self):
        result = self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        self.assertEqual(result["state"], "PREPARED")
        self.assertIsNone(self.ledger.by_key("P-1", "CW-1", self.intent["idempotency_key"]))
        self.assertEqual(self.ledger.intents("PREPARED")[0]["intent_id"], "INT-1")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_begin_commit_requires_durable_staging_identity(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.commit_begin_intent("INT-1", self._session(), authority_context=self._authority())
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2}, authority_context=self._authority())
        self.ledger.commit_begin_intent("INT-1", self._session(), authority_context=self._authority())
        intent = self.ledger.get_intent_by_key("P-1", "CW-1", self.intent["idempotency_key"])
        self.assertEqual((intent["upload_id"], intent["staging_parent"], intent["staging_leaf"]),
                         ("UP-1", ".upload-staging", "UP-1.part"))
        self.assertEqual((intent["staging_device"], intent["staging_inode"]), (1, 2))

    def test_begin_commit_rejects_destination_locator_mismatch(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2}, authority_context=self._authority())
        session = self._session()
        session["destination_leaf"] = "other.bin"
        with self.assertRaisesRegex(LedgerV2Conflict, "differs from authorized destination"):
            self.ledger.commit_begin_intent("INT-1", session, authority_context=self._authority())
        self.assertIsNone(self.ledger.get("UP-1"))
        self.assertEqual(self.ledger.get_intent("INT-1")["state"], "PREPARED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_begin_commit_rejects_traversal_in_destination_parent(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2}, authority_context=self._authority())
        session = self._session()
        session["destination_parent"] = "../reports"
        with self.assertRaisesRegex(LedgerV2Conflict, "invalid destination"):
            self.ledger.commit_begin_intent("INT-1", session, authority_context=self._authority())
        self.assertIsNone(self.ledger.get("UP-1"))
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_begin_commit_transfers_intent_to_session_without_double_reserve(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2}, authority_context=self._authority())
        self.ledger.commit_begin_intent("INT-1", self._session(), authority_context=self._authority())
        self.assertEqual(self.ledger.get("UP-1")["state"], "UPLOADING")
        self.assertEqual(self.ledger.intents("PREPARED"), [])
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_duplicate_begin_does_not_reserve_twice(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_begin_idempotency_binding_conflict_fails_closed(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        changed = dict(self.intent, destination="reports/other.bin")
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.reserve_begin_intent(changed, 100, 3)

    def test_intent_abort_releases_exact_reservation(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        self.ledger.abort_begin_intent("INT-1", "RECOVERY_CLEANED", authority_context=self._authority())
        self.assertEqual(self.ledger.intents("ABORTED")[0]["intent_id"], "INT-1")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_chunk_geometry_and_terminal_quota_release(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2}, authority_context=self._authority())
        self.ledger.commit_begin_intent("INT-1", self._session(), authority_context=self._authority())
        self.ledger.accept_chunk("UP-1", 0, 0, 4, hashlib.sha256(b"abcd").hexdigest(), authority_context=self._authority())
        self.ledger.accept_chunk("UP-1", 1, 4, 3, hashlib.sha256(b"efg").hexdigest(), authority_context=self._authority())
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.accept_chunk("UP-1", 2, 7, 1, self.digest, authority_context=self._authority())
        # A zero-byte extra CHUNK previously advanced next_index past
        # chunk_count and permanently made the completed upload unfinalizable.
        with self.assertRaises(LedgerV2Error):
            self.ledger.accept_chunk("UP-1", 2, 7, 0, self.digest, authority_context=self._authority())
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.accept_chunk("UP-1", 2, 7, 1, self.digest, authority_context=self._authority())
        self.ledger.transition_nonterminal("UP-1", "UPLOADING", "FINALIZING", "FINALIZE", authority_context=self._authority())
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.complete_upload("UP-1", {"device": 1, "inode": 2}, self.digest, 7, authority_context=self._authority())
        self.ledger.record_published_identity("UP-1", {"device": 1, "inode": 2}, self.digest, 7, authority_context=self._authority())
        self.ledger.complete_upload("UP-1", {"device": 1, "inode": 2}, self.digest, 7, authority_context=self._authority())
        self.assertEqual(self.ledger.get("UP-1")["state"], "COMPLETED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_terminal_transition_replay_cannot_release_quota_twice(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2}, authority_context=self._authority())
        self.ledger.commit_begin_intent("INT-1", self._session(), authority_context=self._authority())
        self.ledger.transition_nonterminal("UP-1", "UPLOADING", "ABORTING", "ABORT", authority_context=self._authority())
        self.ledger.abort_upload("UP-1", authority_context=self._authority())
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.abort_upload("UP-1", authority_context=self._authority())
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_reconcile_detects_missing_quota_row(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        with self.ledger._transaction() as conn:
            conn.execute("DELETE FROM quota WHERE canonical_work_id='CW-1'")
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.reconcile_quota()

    def test_published_identity_is_durable_before_terminal_completion(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2}, authority_context=self._authority())
        self.ledger.commit_begin_intent("INT-1", self._session(), authority_context=self._authority())
        self.ledger.accept_chunk("UP-1", 0, 0, 4, hashlib.sha256(b"abcd").hexdigest(), authority_context=self._authority())
        self.ledger.accept_chunk("UP-1", 1, 4, 3, hashlib.sha256(b"efg").hexdigest(), authority_context=self._authority())
        self.ledger.transition_nonterminal("UP-1", "UPLOADING", "FINALIZING", "FINALIZE", authority_context=self._authority())
        identity = {"device": 1, "inode": 2}
        self.ledger.record_published_identity("UP-1", identity, self.digest, 7, authority_context=self._authority())
        self.assertEqual((self.ledger.get("UP-1")["final_device"],
                          self.ledger.get("UP-1")["final_inode"]), (1, 2))
        self.ledger.record_published_identity("UP-1", identity, self.digest, 7, authority_context=self._authority())
        with self.assertRaises(LedgerV2Conflict):
            self.ledger.record_published_identity("UP-1", {"device": 1, "inode": 10}, self.digest, 7, authority_context=self._authority())
        self.ledger.complete_upload("UP-1", identity, self.digest, 7, authority_context=self._authority())
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")


    def test_begin_reservation_rejects_substituted_authority_before_quota_mutation(self):
        forged = self._authority(revocation_epoch=99)
        with self.assertRaisesRegex(LedgerV2Conflict, "differs from locked ledger row"):
            self.ledger.reserve_begin_intent(
                self.intent, 100, 3, authority_context=forged
            )
        self.assertEqual(self.ledger.intents("PREPARED"), [])
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_begin_staging_identity_rejects_changed_authority_before_mutation(self):
        self.ledger.reserve_begin_intent(
            self.intent, 100, 3, authority_context=self._authority()
        )
        forged = self._authority(mapping_version="2")
        with self.assertRaisesRegex(LedgerV2Conflict, "differs from locked ledger row"):
            self.ledger.record_begin_staging_identity(
                "INT-1", {"device": 1, "inode": 2}, authority_context=forged
            )
        self.assertIsNone(self.ledger.get_intent("INT-1")["staging_device"])
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_changed_revocation_epoch_is_rejected_before_chunk_cursor_mutation(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2}, authority_context=self._authority())
        self.ledger.commit_begin_intent("INT-1", self._session(), authority_context=self._authority())
        stale = self._authority(revocation_epoch=1)
        with self.assertRaisesRegex(LedgerV2Conflict, "differs from locked ledger row"):
            self.ledger.accept_chunk(
                "UP-1", 0, 0, 4, hashlib.sha256(b"abcd").hexdigest(),
                authority_context=stale,
            )
        self.assertEqual(self.ledger.get("UP-1")["next_index"], 0)
        self.assertEqual(self.ledger.chunks("UP-1"), [])

    def test_grant_substitution_is_rejected_before_state_transition(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2}, authority_context=self._authority())
        self.ledger.commit_begin_intent("INT-1", self._session(), authority_context=self._authority())
        forged = self._authority(grant_id="OTHER-GRANT")
        with self.assertRaisesRegex(LedgerV2Conflict, "differs from locked ledger row"):
            self.ledger.transition_nonterminal(
                "UP-1", "UPLOADING", "ABORTING", "ABORT",
                authority_context=forged,
            )
        self.assertEqual(self.ledger.get("UP-1")["state"], "UPLOADING")

    def test_audit_captures_event_time_authority_tuple(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        row = self.ledger.audit_rows("INT-1")[0]
        self.assertEqual(
            (row["grant_id"], row["session_id"], row["principal_id"],
             row["canonical_work_id"], row["mapping_id"], row["mapping_version"],
             row["policy_version"], row["revocation_epoch"], row["expires_at"]),
            ("G-1", "S-1", "P-1", "CW-1", "M-1", "1", "PV1", 0, 1900000000),
        )

    def test_audit_rejects_authority_identity_substitution(self):
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        before = len(self.ledger.audit_rows())
        with self.assertRaisesRegex(LedgerV2Conflict, "authority identity mismatch"):
            with self.ledger._transaction() as conn:
                self.ledger._audit(
                    conn, "FORGED", "UP-1", "OTHER-PRINCIPAL", "CW-1",
                    authority_context=self.ledger._authority_context(self.intent),
                )
        self.assertEqual(len(self.ledger.audit_rows()), before)

    def test_audit_table_rejects_new_rows_without_authority_tuple(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "audit authority tuple required"):
            with self.ledger._transaction() as conn:
                conn.execute(
                    """INSERT INTO audit(event,object_id,principal_id,canonical_work_id,
                       outcome,created_at) VALUES('UNBOUND','X','P','CW','OK',1)"""
                )

    def test_schema_v3_migration_preserves_legacy_audit_and_adds_v4_columns(self):
        with self.ledger._transaction() as conn:
            conn.execute(
                """INSERT INTO audit(event,object_id,principal_id,canonical_work_id,
                   destination,byte_count,digest,outcome,created_at)
                   VALUES('LEGACY_EVENT','OLD-1','P-OLD','CW-OLD',NULL,NULL,NULL,'OK',1)"""
            )
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("DROP TRIGGER audit_no_update")
            conn.execute("DROP TRIGGER audit_no_delete")
            conn.execute("ALTER TABLE audit RENAME TO audit_v4_temp")
            conn.execute(
                """CREATE TABLE audit (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event TEXT NOT NULL, object_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL, canonical_work_id TEXT NOT NULL,
                    destination TEXT, byte_count INTEGER, digest TEXT,
                    outcome TEXT NOT NULL, created_at INTEGER NOT NULL
                )"""
            )
            conn.execute(
                """INSERT INTO audit(sequence,event,object_id,principal_id,canonical_work_id,
                   destination,byte_count,digest,outcome,created_at)
                   SELECT sequence,event,object_id,principal_id,canonical_work_id,
                   destination,byte_count,digest,outcome,created_at FROM audit_v4_temp"""
            )
            conn.execute("DROP TABLE audit_v4_temp")
            conn.execute("PRAGMA user_version=3")
            conn.commit()
        finally:
            conn.close()

        self.ledger.initialize_schema()
        conn = sqlite3.connect(self.db_path)
        try:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            columns = {row[1] for row in conn.execute("PRAGMA table_info(audit)")}
        finally:
            conn.close()
        self.assertEqual(version, 4)
        self.assertTrue({
            "grant_id", "session_id", "mapping_id", "mapping_version",
            "policy_version", "revocation_epoch", "expires_at",
        }.issubset(columns))
        legacy = self.ledger.audit_rows("OLD-1")[0]
        self.assertEqual(legacy["event"], "LEGACY_EVENT")
        self.assertIsNone(legacy["grant_id"])
        self.assertIsNone(legacy["revocation_epoch"])

    def test_schema_v3_persists_prepared_begin_locator_and_identity(self):
        self.assertEqual(SQLiteUploadLedgerV2.SCHEMA_VERSION, 4)
        self.ledger.reserve_begin_intent(self.intent, 100, 3, authority_context=self._authority())
        intent = self.ledger.get_intent_by_key("P-1", "CW-1", self.intent["idempotency_key"])
        self.assertEqual(intent["upload_id"], "UP-1")
        self.assertEqual(intent["staging_leaf"], "UP-1.part")
        self.assertIsNone(intent["staging_inode"])
        self.ledger.record_begin_staging_identity("INT-1", {"device": 1, "inode": 2}, authority_context=self._authority())
        intent = self.ledger.get_intent_by_key("P-1", "CW-1", self.intent["idempotency_key"])
        self.assertEqual((intent["staging_device"], intent["staging_inode"]), (1, 2))


if __name__ == "__main__":
    unittest.main()
