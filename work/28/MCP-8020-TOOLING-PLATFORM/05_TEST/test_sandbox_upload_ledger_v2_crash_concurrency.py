"""Behavioral SQLite durability/concurrency tests for Work28 Ledger V2 candidate.

These exercise process exit/reopen and independent-process idempotent BEGIN.
They do not simulate power-loss, filesystem durability, or full upload runtime.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CODE = Path(__file__).parents[1] / "04_CODE"
sys.path.insert(0, str(CODE))
from sandbox_upload_ledger_v2_store_candidate import SQLiteUploadLedgerV2


class LedgerV2CrashConcurrencyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "ledger.sqlite3")
        self.ledger = SQLiteUploadLedgerV2(self.db, busy_timeout_ms=10000)
        self.ledger.initialize_schema()
        payload = b"crash-safe-ledger"
        self.intent = {
            "intent_id": "INT-CRASH-1",
            "upload_id": "UP-CRASH-1",
            "staging_parent": ".upload-staging",
            "staging_leaf": "UP-CRASH-1.part",
            "grant_id": "GRANT-1",
            "principal_id": "PRINCIPAL-1",
            "session_id": "SESSION-1",
            "canonical_work_id": "CANONICAL-1",
            "sandbox_work_id": "SANDBOX-1",
            "mapping_id": "MAP-1",
            "mapping_version": "1",
            "destination": "reports/crash.bin",
            "expires_at": 1900000000,
            "policy_version": "POLICY-1",
            "revocation_epoch": 0,
            "expected_bytes": len(payload),
            "expected_sha256": hashlib.sha256(payload).hexdigest(),
            "chunk_size": 8,
            "chunk_count": (len(payload) + 7) // 8,
            "idempotency_key": "idem-crash-1",
        }

    def tearDown(self):
        self.tmp.cleanup()

    def _child(self, code):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(CODE) + os.pathsep + env.get("PYTHONPATH", "")
        return subprocess.Popen(
            [sys.executable, "-c", code],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def test_committed_begin_intent_survives_immediate_process_exit_and_reopen(self):
        payload = json.dumps(self.intent, separators=(",", ":"))
        code = (
            "import json, os, sys; "
            "from sandbox_upload_ledger_v2_store_candidate import SQLiteUploadLedgerV2; "
            f"ledger=SQLiteUploadLedgerV2({self.db!r}, busy_timeout_ms=10000); "
            f"ledger.reserve_begin_intent(json.loads({payload!r}), 1024, 4); "
            "os._exit(0)"
        )
        proc = self._child(code)
        stdout, stderr = proc.communicate(timeout=20)
        self.assertEqual(proc.returncode, 0, msg=f"child stdout={stdout} stderr={stderr}")

        reopened = SQLiteUploadLedgerV2(self.db, busy_timeout_ms=10000)
        intent = reopened.get_intent_by_key(
            self.intent["principal_id"],
            self.intent["canonical_work_id"],
            self.intent["idempotency_key"],
        )
        self.assertIsNotNone(intent)
        self.assertEqual(intent["state"], "PREPARED")
        self.assertEqual(intent["upload_id"], self.intent["upload_id"])
        self.assertEqual(reopened.reconcile_quota()["status"], "CONSISTENT")

    def test_two_processes_replaying_same_begin_reserve_quota_once(self):
        payload = json.dumps(self.intent, separators=(",", ":"))
        code = (
            "import json, sys; "
            "from sandbox_upload_ledger_v2_store_candidate import SQLiteUploadLedgerV2; "
            f"ledger=SQLiteUploadLedgerV2({self.db!r}, busy_timeout_ms=10000); "
            f"result=ledger.reserve_begin_intent(json.loads({payload!r}), 1024, 4); "
            "print(result.get('state', 'IDEMPOTENT'))"
        )
        procs = [self._child(code), self._child(code)]
        results = []
        for proc in procs:
            stdout, stderr = proc.communicate(timeout=30)
            self.assertEqual(proc.returncode, 0, msg=f"stdout={stdout} stderr={stderr}")
            results.append(stdout.strip())

        self.assertEqual(len(results), 2)
        stored = self.ledger.get_intent_by_key(
            self.intent["principal_id"],
            self.intent["canonical_work_id"],
            self.intent["idempotency_key"],
        )
        self.assertIsNotNone(stored)
        self.assertEqual(stored["state"], "PREPARED")
        self.assertEqual(len(self.ledger.intents("PREPARED")), 1)
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")
        with self.ledger._connect() as conn:
            quota = conn.execute(
                "SELECT reserved_bytes, active_uploads FROM quota WHERE canonical_work_id=?",
                (self.intent["canonical_work_id"],),
            ).fetchone()
        self.assertEqual(tuple(quota), (self.intent["expected_bytes"], 1))


if __name__ == "__main__":
    unittest.main()
