"""Behavioral POSIX + SQLite tests for PREPARED BEGIN recovery v4.

Uses a temporary owner-controlled sandbox and a separately provisioned lock root.
These tests do not prove deployed root/ACL trust, power-loss behavior, or MCP/Core
service wiring.
"""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from sandbox_upload_handle_begin_v3_recovery_safe_candidate import (
    begin_handle_upload_intent_first_v3,
)
from sandbox_upload_handle_begin_intent_recovery_v4_candidate import (
    PreparedBeginIoBlocked,
    PreparedBeginQuarantineRequired,
    PreparedBeginRecoveryError,
    recover_prepared_begin_intent_v4,
)
from sandbox_upload_ledger_v2_store_candidate import SQLiteUploadLedgerV2
from sandbox_upload_posix_adapter_v1 import PosixUploadFilesystemAdapter


class PosixPreparedBeginRecoveryV4Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "sandbox"
        self.root.mkdir(mode=0o700)
        self.adapter = PosixUploadFilesystemAdapter(str(self.root))
        self.lock_root = Path(self.tmp.name) / "upload-locks"
        self.lock_root.mkdir(mode=0o700)
        self.lock_fd = os.open(self.lock_root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.db = os.path.join(self.tmp.name, "ledger.sqlite3")
        self.ledger = SQLiteUploadLedgerV2(self.db, busy_timeout_ms=10000)
        self.ledger.initialize_schema()
        self.payload = b"prepared-begin-v4-recovery"
        self.intent_id = "INT-BEGIN-V4"
        self.upload_id = "UP-BEGIN-V4"
        self.intent = {
            "intent_id": self.intent_id,
            "upload_id": self.upload_id,
            "staging_parent": ".upload-staging",
            "staging_leaf": self.upload_id + ".part",
            "grant_id": "GRANT-BEGIN-V4",
            "principal_id": "PRINCIPAL-BEGIN-V4",
            "session_id": "SESSION-BEGIN-V4",
            "canonical_work_id": "WORK-BEGIN-V4",
            "sandbox_work_id": "SW-BEGIN-V4",
            "mapping_id": "MAP-BEGIN-V4",
            "mapping_version": "1",
            "destination": "reports/begin-v4.bin",
            "expires_at": 1900000000,
            "policy_version": "POLICY-BEGIN-V4",
            "revocation_epoch": 0,
            "expected_bytes": len(self.payload),
            "expected_sha256": hashlib.sha256(self.payload).hexdigest(),
            "chunk_size": 8,
            "chunk_count": (len(self.payload) + 7) // 8,
            "idempotency_key": "idem-begin-v4-0001",
        }
        self.authority = {key: self.intent[key] for key in (
            "grant_id", "session_id", "principal_id", "canonical_work_id",
            "mapping_id", "mapping_version", "policy_version",
            "revocation_epoch", "expires_at",
        )}
        self.authority["authority_expires_at"] = 1900000300
        self.ledger.reserve_begin_intent(
            self.intent, 1024 * 1024, 8, authority_context=self.authority
        )
        with self.adapter.work("SW-BEGIN-V4", create=True):
            pass

    def tearDown(self):
        os.close(self.lock_fd)
        self.adapter.close()
        self.tmp.cleanup()

    def _create_staging(self, record_identity=True):
        with self.adapter.work("SW-BEGIN-V4", create=False) as work:
            with work.parent(".upload-staging", create=True) as parent_fd:
                fd, identity = work.create_exclusive(parent_fd, self.upload_id + ".part", 0o600)
                try:
                    work.write_at(fd, 0, self.payload, max_bytes=len(self.payload))
                    work.flush_file(fd)
                finally:
                    os.close(fd)
                work.flush_directory(parent_fd)
        if record_identity:
            self.ledger.record_begin_staging_identity(
                self.intent_id, {"device": identity[0], "inode": identity[1]},
                authority_context=self.authority,
            )
        return identity

    def _authorize(self, row, operation):
        return self.authority if operation == "recover_begin" else None

    def _recover(self, adapter=None, authorize=None):
        return recover_prepared_begin_intent_v4(
            adapter=self.adapter if adapter is None else adapter,
            lock_directory_fd=self.lock_fd,
            intent_id=self.intent_id,
            ledger=self.ledger,
            authorize_recovery=self._authorize if authorize is None else authorize,
        )

    def test_missing_exact_leaf_is_flushed_and_prepared_quota_is_released(self):
        result = self._recover()
        self.assertEqual(result["state"], "ABORTED")
        self.assertTrue((self.root / "SW-BEGIN-V4" / ".upload-staging").is_dir())
        self.assertEqual(self.ledger.get_intent(self.intent_id)["state"], "ABORTED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_matching_recorded_staging_inode_is_removed_before_intent_abort(self):
        self._create_staging(record_identity=True)
        leaf = self.root / "SW-BEGIN-V4" / ".upload-staging" / (self.upload_id + ".part")
        self.assertTrue(leaf.exists())
        result = self._recover()
        self.assertEqual(result["state"], "ABORTED")
        self.assertFalse(leaf.exists())
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_unbound_staging_object_is_quarantined_and_quota_remains_reserved(self):
        self._create_staging(record_identity=False)
        leaf = self.root / "SW-BEGIN-V4" / ".upload-staging" / (self.upload_id + ".part")
        with self.assertRaises(PreparedBeginQuarantineRequired):
            self._recover()
        self.assertTrue(leaf.exists())
        self.assertEqual(self.ledger.get_intent(self.intent_id)["state"], "PREPARED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_authorization_precedes_any_work_filesystem_open(self):
        class ExplodingAdapter:
            def work(self, *args, **kwargs):
                raise AssertionError("filesystem opened before Core authorization")

        with self.assertRaisesRegex(PreparedBeginRecoveryError, "authority context rejected"):
            self._recover(
                adapter=ExplodingAdapter(),
                authorize=lambda row, operation: False,
            )
        self.assertEqual(self.ledger.get_intent(self.intent_id)["state"], "PREPARED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_begin_recovery_reflushes_parent_after_prior_unlink_fsync_failure(self):
        identity = self._create_staging(record_identity=True)
        parent_path = self.root / "SW-BEGIN-V4" / ".upload-staging"
        parent_info = os.stat(parent_path)
        parent_identity = (parent_info.st_dev, parent_info.st_ino)
        real_fsync = os.fsync
        failed = {"value": False}

        def fail_first_staging_fsync(fd):
            info = os.fstat(fd)
            if (info.st_dev, info.st_ino) == parent_identity and not failed["value"]:
                failed["value"] = True
                raise OSError("injected BEGIN staging parent fsync failure")
            return real_fsync(fd)

        with patch("sandbox_upload_posix_adapter_v1.os.fsync", side_effect=fail_first_staging_fsync):
            with self.assertRaises(PreparedBeginIoBlocked):
                self._recover()

        leaf = parent_path / (self.upload_id + ".part")
        self.assertFalse(leaf.exists())
        self.assertEqual(self.ledger.get_intent(self.intent_id)["state"], "PREPARED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

        fsynced_directories = []

        def record_fsync(fd):
            info = os.fstat(fd)
            fsynced_directories.append((info.st_dev, info.st_ino))
            return real_fsync(fd)

        with patch("sandbox_upload_posix_adapter_v1.os.fsync", side_effect=record_fsync):
            result = self._recover()
        self.assertIn(parent_identity, fsynced_directories)
        self.assertEqual(result["state"], "ABORTED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")



    def _begin_request(self):
        fields = (
            "principal_id", "canonical_work_id", "sandbox_work_id",
            "idempotency_key", "destination", "expected_bytes",
            "expected_sha256", "chunk_size", "chunk_count", "grant_id",
            "session_id", "mapping_id", "mapping_version", "expires_at",
            "policy_version", "revocation_epoch",
        )
        request = {field: self.intent[field] for field in fields}
        # Use a fresh key: setUp intentionally retains a separate PREPARED
        # intent used by the recovery-v4 cases above.
        request["idempotency_key"] = "idem-begin-v4-live-0002"
        return request

    def _begin(self, request, ledger=None):
        return begin_handle_upload_intent_first_v3(
            adapter=self.adapter,
            lock_directory_fd=self.lock_fd,
            request=request,
            authorize_begin=lambda value: {
                "grant_row": dict(value),
                "authority_context": {key: value[key] for key in (
                    "grant_id", "session_id", "principal_id", "canonical_work_id",
                    "mapping_id", "mapping_version", "policy_version",
                    "revocation_epoch", "expires_at",
                )} | {"authority_expires_at": 1900000300},
            },
            ledger=self.ledger if ledger is None else ledger,
            max_reserved_bytes=1024 * 1024,
            max_active_uploads=8,
        )

    def test_intent_first_begin_creates_and_commits_one_upload_session(self):
        request = self._begin_request()
        result = self._begin(request)
        self.assertEqual(result["state"], "UPLOADING")
        session = self.ledger.by_key(
            request["principal_id"], request["canonical_work_id"], request["idempotency_key"]
        )
        self.assertIsNotNone(session)
        self.assertEqual(session["upload_id"], result["upload_id"])
        self.assertEqual(session["state"], "UPLOADING")
        leaf = self.root / request["sandbox_work_id"] / ".upload-staging" / (result["upload_id"] + ".part")
        self.assertTrue(leaf.is_file())
        # BEGIN creates an empty staging placeholder; CHUNK owns byte writes.
        self.assertEqual(leaf.stat().st_size, 0)
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_intent_first_begin_retry_returns_same_session_without_duplicate_staging(self):
        request = self._begin_request()
        first = self._begin(request)
        second = self._begin(request)
        self.assertEqual(second["upload_id"], first["upload_id"])
        self.assertEqual(second["state"], "UPLOADING")
        staging = list((self.root / request["sandbox_work_id"] / ".upload-staging").glob("*.part"))
        self.assertEqual([p.name for p in staging], [first["upload_id"] + ".part"])
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_begin_failure_after_staging_create_preserves_unbound_prepared_object_for_quarantine(self):
        request = self._begin_request()
        original = self.ledger.record_begin_staging_identity

        def fail_identity_record(intent_id, identity, *, authority_context):
            raise RuntimeError("injected identity-record failure")

        self.ledger.record_begin_staging_identity = fail_identity_record
        try:
            with self.assertRaisesRegex(RuntimeError, "injected identity-record failure"):
                self._begin(request)
        finally:
            self.ledger.record_begin_staging_identity = original

        intent = self.ledger.get_intent_by_key(
            request["principal_id"], request["canonical_work_id"], request["idempotency_key"]
        )
        self.assertIsNotNone(intent)
        self.assertEqual(intent["state"], "PREPARED")
        leaf = self.root / request["sandbox_work_id"] / ".upload-staging" / (intent["upload_id"] + ".part")
        self.assertTrue(leaf.is_file())
        with self.assertRaises(PreparedBeginQuarantineRequired):
            recover_prepared_begin_intent_v4(
                adapter=self.adapter,
                lock_directory_fd=self.lock_fd,
                intent_id=intent["intent_id"],
                ledger=self.ledger,
                authorize_recovery=self._authorize,
            )
        self.assertTrue(leaf.is_file())
        self.assertEqual(self.ledger.get_intent(intent["intent_id"])["state"], "PREPARED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

if __name__ == "__main__":
    unittest.main(verbosity=2)
