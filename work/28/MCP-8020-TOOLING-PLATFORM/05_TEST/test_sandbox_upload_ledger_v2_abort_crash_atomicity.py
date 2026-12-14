"""Behavioral crash-boundary and rollback tests for Work28 Ledger V2 ABORT.

These tests exercise SQLite transaction/process-reopen semantics only. They do
not simulate filesystem unlink durability or power-loss on the storage device.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CODE = Path(__file__).parents[1] / "04_CODE"
sys.path.insert(0, str(CODE))
from sandbox_upload_ledger_v2_store_candidate import LedgerV2Conflict, SQLiteUploadLedgerV2


class LedgerV2AbortCrashAtomicityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "ledger.sqlite3")
        self.ledger = SQLiteUploadLedgerV2(self.db, busy_timeout_ms=10000)
        self.ledger.initialize_schema()
        self.payload = b"abort-crash"
        self.intent = {
            "intent_id": "INT-ABORT-CRASH",
            "upload_id": "UP-ABORT-CRASH",
            "staging_parent": ".upload-staging",
            "staging_leaf": "UP-ABORT-CRASH.part",
            "grant_id": "GRANT-ABORT",
            "principal_id": "PRINCIPAL-ABORT",
            "session_id": "SESSION-ABORT",
            "canonical_work_id": "WORK-ABORT",
            "sandbox_work_id": "SANDBOX-ABORT",
            "mapping_id": "MAP-ABORT",
            "mapping_version": "1",
            "destination": "reports/abort.bin",
            "expires_at": 1900000000,
            "policy_version": "POLICY-ABORT",
            "revocation_epoch": 0,
            "expected_bytes": len(self.payload),
            "expected_sha256": hashlib.sha256(self.payload).hexdigest(),
            "chunk_size": 8,
            "chunk_count": (len(self.payload) + 7) // 8,
            "idempotency_key": "idem-abort-crash",
        }
        self._prepare_upload()

    def tearDown(self):
        self.tmp.cleanup()

    def _prepare_upload(self):
        self.ledger.reserve_begin_intent(self.intent, 1024, 4)
        self.ledger.record_begin_staging_identity(
            self.intent["intent_id"], {"device": 1, "inode": 202}
        )
        session = {
            **self.intent,
            "destination_parent": "reports",
            "destination_leaf": "abort.bin",
            "filesystem_backend_id": "posix-dirfd-v1",
            "location_schema_version": 2,
            "location_migration_state": "VERIFIED_V2",
            "staging_device": 1,
            "staging_inode": 202,
        }
        self.ledger.commit_begin_intent(self.intent["intent_id"], session)

    def _child(self, source):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(CODE) + os.pathsep + env.get("PYTHONPATH", "")
        return subprocess.Popen(
            [sys.executable, "-c", source],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def test_aborting_intent_survives_process_exit_and_terminal_recovery_releases_quota_once(self):
        source = (
            "import os, sys; "
            "from sandbox_upload_ledger_v2_store_candidate import SQLiteUploadLedgerV2; "
            f"ledger=SQLiteUploadLedgerV2({self.db!r}, busy_timeout_ms=10000); "
            "ledger.transition_nonterminal('UP-ABORT-CRASH','UPLOADING','ABORTING','ABORT'); "
            "os._exit(0)"
        )
        proc = self._child(source)
        stdout, stderr = proc.communicate(timeout=20)
        self.assertEqual(proc.returncode, 0, msg=f"stdout={stdout} stderr={stderr}")

        reopened = SQLiteUploadLedgerV2(self.db, busy_timeout_ms=10000)
        self.assertEqual(reopened.get("UP-ABORT-CRASH")["state"], "ABORTING")
        self.assertEqual(reopened.reconcile_quota()["status"], "CONSISTENT")
        reopened.abort_upload("UP-ABORT-CRASH", "RECOVERED_AFTER_PROCESS_EXIT")
        self.assertEqual(reopened.get("UP-ABORT-CRASH")["state"], "ABORTED")
        self.assertEqual(reopened.reconcile_quota()["status"], "CONSISTENT")
        with self.assertRaises(LedgerV2Conflict):
            reopened.abort_upload("UP-ABORT-CRASH", "REPLAY")
        self.assertEqual(reopened.reconcile_quota()["status"], "CONSISTENT")

    def test_process_exit_after_terminal_commit_keeps_aborted_state_and_released_quota(self):
        self.ledger.transition_nonterminal(
            "UP-ABORT-CRASH", "UPLOADING", "ABORTING", "ABORT"
        )
        source = (
            "import os, sys; "
            "from sandbox_upload_ledger_v2_store_candidate import SQLiteUploadLedgerV2; "
            f"ledger=SQLiteUploadLedgerV2({self.db!r}, busy_timeout_ms=10000); "
            "ledger.abort_upload('UP-ABORT-CRASH','COMMITTED_BEFORE_EXIT'); "
            "os._exit(0)"
        )
        proc = self._child(source)
        stdout, stderr = proc.communicate(timeout=20)
        self.assertEqual(proc.returncode, 0, msg=f"stdout={stdout} stderr={stderr}")

        reopened = SQLiteUploadLedgerV2(self.db, busy_timeout_ms=10000)
        self.assertEqual(reopened.get("UP-ABORT-CRASH")["state"], "ABORTED")
        self.assertEqual(reopened.reconcile_quota()["status"], "CONSISTENT")

    def test_quota_release_failure_rolls_back_terminal_state_and_audit_together(self):
        self.ledger.transition_nonterminal(
            "UP-ABORT-CRASH", "UPLOADING", "ABORTING", "ABORT"
        )
        original = self.ledger._release_session_quota

        def fail_release(conn, row):
            raise RuntimeError("injected quota release failure")

        self.ledger._release_session_quota = fail_release
        with self.assertRaisesRegex(RuntimeError, "injected quota release failure"):
            self.ledger.abort_upload("UP-ABORT-CRASH", "INJECTED_FAILURE")
        self.ledger._release_session_quota = original

        self.assertEqual(self.ledger.get("UP-ABORT-CRASH")["state"], "ABORTING")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")
        self.assertFalse(any(
            row["event"] == "UPLOAD_ABORTED"
            for row in self.ledger.audit_rows("UP-ABORT-CRASH")
        ))

        self.ledger.abort_upload("UP-ABORT-CRASH", "RETRIED")
        self.assertEqual(self.ledger.get("UP-ABORT-CRASH")["state"], "ABORTED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")


if __name__ == "__main__":
    unittest.main(verbosity=2)
