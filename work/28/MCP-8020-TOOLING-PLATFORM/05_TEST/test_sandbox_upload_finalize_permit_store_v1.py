from __future__ import annotations

import multiprocessing
import os
import sqlite3
import tempfile
import unittest

from sandbox_upload_finalize_permit_store_v1 import (
    FinalizePermitBinding,
    FinalizePermitConflict,
    FinalizePermitError,
    SQLiteFinalizePermitStoreV1,
)


def _consume_worker(database_path, binding, token, start, result_queue):
    store = SQLiteFinalizePermitStoreV1(database_path)
    start.wait(10)
    try:
        store.consume(permit_id="permit-1", binding=binding, token=token, now=100)
        result_queue.put("CONSUMED")
    except FinalizePermitError:
        result_queue.put("REJECTED")


class FinalizePermitStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = os.path.join(self.temp.name, "permits.sqlite")
        self.store = SQLiteFinalizePermitStoreV1(self.database)
        self.store.initialize_schema()
        self.binding = FinalizePermitBinding(
            grant_id="grant-1", principal_id="agent-1",
            canonical_work_id="work-28", upload_id="upload-1",
            destination="reports/final.bin", mapping_id="map-1",
            mapping_version="v3", policy_version="p7",
            revocation_epoch=4, byte_count=9,
            sha256="a" * 64,
        )
        self.token = "t" * 48
        self.store.issue(
            permit_id="permit-1", binding=self.binding, token=self.token,
            expires_at=200, now=100,
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_token_is_hashed_and_not_returned_or_audited(self):
        conn = self.store._connect()
        try:
            row = conn.execute("SELECT token_sha256 FROM finalize_permits").fetchone()
            self.assertNotEqual(row["token_sha256"], self.token)
            self.assertEqual(len(row["token_sha256"]), 64)
        finally:
            conn.close()
        self.assertNotIn(self.token, repr(self.store.audit_events("permit-1")))

    def test_exact_binding_consumes_once(self):
        result = self.store.consume(
            permit_id="permit-1", binding=self.binding, token=self.token, now=101
        )
        self.assertEqual(result["state"], "CONSUMED")
        self.assertEqual(self.store.read_state("permit-1"), "CONSUMED")
        self.assertEqual(
            [x["event"] for x in self.store.audit_events("permit-1")],
            ["ISSUED", "CONSUMED"],
        )

    def test_replay_is_rejected(self):
        self.store.consume(
            permit_id="permit-1", binding=self.binding, token=self.token, now=101
        )
        with self.assertRaises(FinalizePermitConflict):
            self.store.consume(
                permit_id="permit-1", binding=self.binding, token=self.token, now=102
            )

    def test_wrong_binding_or_token_does_not_consume(self):
        wrong = FinalizePermitBinding(
            **{**self.binding.__dict__, "destination": "other.bin"}
        )
        with self.assertRaises(FinalizePermitError):
            self.store.consume(
                permit_id="permit-1", binding=wrong, token=self.token, now=101
            )
        with self.assertRaises(FinalizePermitError):
            self.store.consume(
                permit_id="permit-1", binding=self.binding, token="x" * 48, now=101
            )
        self.assertEqual(self.store.read_state("permit-1"), "ISSUED")

    def test_expired_permit_is_not_consumed(self):
        with self.assertRaises(FinalizePermitError):
            self.store.consume(
                permit_id="permit-1", binding=self.binding, token=self.token, now=200
            )
        self.assertEqual(self.store.read_state("permit-1"), "ISSUED")

    def test_issue_rejects_duplicate_grant_upload_binding(self):
        with self.assertRaises(FinalizePermitConflict):
            self.store.issue(
                permit_id="permit-2", binding=self.binding, token="z" * 48,
                expires_at=250, now=100,
            )

    def test_two_processes_cannot_consume_the_same_permit(self):
        ctx = multiprocessing.get_context("spawn")
        start = ctx.Event()
        results = ctx.Queue()
        workers = [
            ctx.Process(
                target=_consume_worker,
                args=(self.database, self.binding, self.token, start, results),
            )
            for _ in range(2)
        ]
        for worker in workers:
            worker.start()
        start.set()
        outcomes = [results.get(timeout=15) for _ in workers]
        for worker in workers:
            worker.join(15)
            self.assertEqual(worker.exitcode, 0)
        self.assertEqual(sorted(outcomes), ["CONSUMED", "REJECTED"])
        self.assertEqual(self.store.read_state("permit-1"), "CONSUMED")
        self.assertEqual(
            [x["event"] for x in self.store.audit_events("permit-1")],
            ["ISSUED", "CONSUMED"],
        )

    def test_issue_and_consume_reject_invalid_clock_values(self):
        with self.assertRaisesRegex(FinalizePermitError, "invalid current time"):
            self.store.issue(
                permit_id="permit-invalid-clock", binding=self.binding,
                token="z" * 48, expires_at=250, now=True,
            )
        with self.assertRaisesRegex(FinalizePermitError, "invalid current time"):
            self.store.consume(
                permit_id="permit-1", binding=self.binding, token=self.token, now=101.5
            )
        self.assertEqual(self.store.read_state("permit-1"), "ISSUED")

    def test_schema_refuses_incomplete_v1_tables_on_reopen(self):
        bad_path = os.path.join(self.temp.name, "incomplete.sqlite")
        conn = sqlite3.connect(bad_path)
        try:
            conn.execute("CREATE TABLE finalize_permits (permit_id TEXT PRIMARY KEY)")
            conn.execute("CREATE TABLE finalize_permit_audit (sequence INTEGER PRIMARY KEY)")
            conn.execute("PRAGMA user_version=1")
        finally:
            conn.close()
        bad_store = SQLiteFinalizePermitStoreV1(bad_path)
        with self.assertRaisesRegex(FinalizePermitConflict, "incompatible permit table schema"):
            bad_store.initialize_schema()

    def test_schema_refuses_missing_grant_upload_unique_constraint(self):
        conn = self.store._connect()
        try:
            conn.executescript("""
                ALTER TABLE finalize_permits RENAME TO old_finalize_permits;
                CREATE TABLE finalize_permits (
                    permit_id TEXT PRIMARY KEY,
                    grant_id TEXT NOT NULL, principal_id TEXT NOT NULL,
                    canonical_work_id TEXT NOT NULL, upload_id TEXT NOT NULL,
                    destination TEXT NOT NULL, mapping_id TEXT NOT NULL,
                    mapping_version TEXT NOT NULL, policy_version TEXT NOT NULL,
                    revocation_epoch INTEGER NOT NULL, byte_count INTEGER NOT NULL,
                    sha256 TEXT NOT NULL, token_sha256 TEXT NOT NULL,
                    expires_at INTEGER NOT NULL, state TEXT NOT NULL,
                    issued_at INTEGER NOT NULL, consumed_at INTEGER
                );
                DROP TABLE old_finalize_permits;
            """)
        finally:
            conn.close()
        with self.assertRaisesRegex(FinalizePermitConflict, "uniqueness constraint is missing"):
            self.store.initialize_schema()

    def test_schema_refuses_same_name_but_non_immutable_audit_trigger(self):
        conn = self.store._connect()
        try:
            conn.executescript("""
                DROP TRIGGER finalize_permit_audit_no_update;
                CREATE TRIGGER finalize_permit_audit_no_update
                BEFORE UPDATE ON finalize_permit_audit
                BEGIN SELECT 1; END;
            """)
        finally:
            conn.close()
        with self.assertRaisesRegex(FinalizePermitConflict, "trigger is invalid"):
            self.store.initialize_schema()

    def test_schema_refuses_missing_audit_immutability_triggers(self):
        conn = self.store._connect()
        try:
            conn.execute("DROP TRIGGER finalize_permit_audit_no_update")
        finally:
            conn.close()
        with self.assertRaisesRegex(FinalizePermitConflict, "immutability triggers are missing"):
            self.store.initialize_schema()

    def test_schema_refuses_unknown_version(self):
        conn = self.store._connect()
        try:
            conn.execute("PRAGMA user_version=99")
        finally:
            conn.close()
        with self.assertRaises(FinalizePermitConflict):
            self.store.initialize_schema()


if __name__ == "__main__":
    unittest.main()
