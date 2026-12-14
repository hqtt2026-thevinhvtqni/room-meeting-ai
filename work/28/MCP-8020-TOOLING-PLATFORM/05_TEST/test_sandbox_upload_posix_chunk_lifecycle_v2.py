"""Behavioral POSIX + SQLite tests for the V2 chunk handler candidate.

These tests exercise a temporary owner-controlled root and SQLite ledger only.
They do not prove deployed Core authorization, service composition, native
Windows filesystem behavior, or MCP 8030 registration/runtime.
"""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest

from sandbox_upload_handle_begin_v3_recovery_safe_candidate import begin_handle_upload_intent_first_v3
from sandbox_upload_handle_chunk_lifecycle_v2_store_candidate import (
    HandleChunkV2Error,
    write_chunk_locked_v2,
)
from sandbox_upload_ledger_v2_store_candidate import SQLiteUploadLedgerV2
from sandbox_upload_posix_adapter_v1 import PosixUploadFilesystemAdapter


class PosixChunkLifecycleV2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "sandbox"
        self.root.mkdir(mode=0o700)
        self.adapter = PosixUploadFilesystemAdapter(str(self.root))
        self.lock_root = Path(self.tmp.name) / "upload-locks"
        self.lock_root.mkdir(mode=0o700)
        self.lock_fd = os.open(self.lock_root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.ledger = SQLiteUploadLedgerV2(os.path.join(self.tmp.name, "ledger.sqlite3"))
        self.ledger.initialize_schema()
        self.payload = b"01234567ABCDEFGHxyz"
        self.request = {
            "principal_id": "PRINCIPAL-CHUNK-V2",
            "canonical_work_id": "WORK-CHUNK-V2",
            "sandbox_work_id": "SW-CHUNK-V2",
            "idempotency_key": "idem-chunk-v2-live-0001",
            "destination": "reports/chunk-v2.bin",
            "expected_bytes": len(self.payload),
            "expected_sha256": hashlib.sha256(self.payload).hexdigest(),
            "chunk_size": 8,
            "chunk_count": 3,
            "grant_id": "GRANT-CHUNK-V2",
            "session_id": "SESSION-CHUNK-V2",
            "mapping_id": "MAP-CHUNK-V2",
            "mapping_version": "1",
            "expires_at": 1900000000,
            "policy_version": "POLICY-CHUNK-V2",
            "revocation_epoch": 0,
        }
        with self.adapter.work(self.request["sandbox_work_id"], create=True):
            pass
        result = begin_handle_upload_intent_first_v3(
            adapter=self.adapter,
            lock_directory_fd=self.lock_fd,
            request=self.request,
            authorize_begin=lambda req: dict(req),
            ledger=self.ledger,
            max_reserved_bytes=1024 * 1024,
            max_active_uploads=8,
        )
        self.upload_id = result["upload_id"]

    def tearDown(self):
        os.close(self.lock_fd)
        self.adapter.close()
        self.tmp.cleanup()

    def _row(self):
        return self.ledger.get(self.upload_id)

    def _write(self, index, payload, *, adapter=None, authorize=None, ledger=None, max_chunk_bytes=8):
        return write_chunk_locked_v2(
            adapter=self.adapter if adapter is None else adapter,
            upload_id=self.upload_id,
            chunk_index=index,
            payload=payload,
            lock_directory_fd=self.lock_fd,
            load_and_authorize=(lambda: self._row()) if authorize is None else authorize,
            ledger=self.ledger if ledger is None else ledger,
            max_chunk_bytes=max_chunk_bytes,
        )

    def _staging_path(self):
        row = self._row()
        return self.root / row["sandbox_work_id"] / row["staging_parent"] / row["staging_leaf"]

    def test_contiguous_chunks_final_short_chunk_and_identical_replay(self):
        self.assertEqual(self._write(0, self.payload[:8]), "ACCEPTED")
        self.assertEqual(self._write(0, self.payload[:8]), "REPLAY_IDENTICAL")
        self.assertEqual(self._write(1, self.payload[8:16]), "ACCEPTED")
        self.assertEqual(self._write(2, self.payload[16:]), "ACCEPTED")
        row = self._row()
        self.assertEqual((row["next_index"], row["received_bytes"]), (3, len(self.payload)))
        self.assertEqual(self._staging_path().read_bytes(), self.payload)
        chunks = self.ledger.chunks(self.upload_id)
        self.assertEqual([c["byte_offset"] for c in chunks], [0, 8, 16])
        self.assertEqual([c["byte_length"] for c in chunks], [8, 8, 3])
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_out_of_order_wrong_length_and_oversize_are_rejected_without_mutation(self):
        with self.assertRaises(HandleChunkV2Error):
            self._write(1, self.payload[8:16])
        with self.assertRaises(HandleChunkV2Error):
            self._write(0, self.payload[:7])
        with self.assertRaises(HandleChunkV2Error):
            self._write(0, self.payload[:8], max_chunk_bytes=7)
        self.assertEqual(self._row()["next_index"], 0)
        self.assertEqual(self._row()["received_bytes"], 0)
        self.assertEqual(self._staging_path().stat().st_size, 0)
        self.assertEqual(self.ledger.chunks(self.upload_id), [])

    def test_replay_with_different_payload_or_corrupt_durable_bytes_is_rejected(self):
        first = self.payload[:8]
        self.assertEqual(self._write(0, first), "ACCEPTED")
        with self.assertRaises(HandleChunkV2Error):
            self._write(0, b"XXXXXXXX")
        path = self._staging_path()
        with path.open("r+b") as stream:
            stream.seek(0)
            stream.write(b"CORRUPT!")
            stream.flush()
            os.fsync(stream.fileno())
        with self.assertRaises(HandleChunkV2Error):
            self._write(0, first)
        self.assertEqual(self._row()["next_index"], 1)
        self.assertEqual(self._row()["received_bytes"], 8)

    def test_database_commit_failure_leaves_tail_uncommitted_and_retry_repairs_it(self):
        original = self.ledger.accept_chunk

        def fail_commit(*args, **kwargs):
            raise RuntimeError("injected ledger commit failure")

        self.ledger.accept_chunk = fail_commit
        try:
            with self.assertRaisesRegex(RuntimeError, "injected ledger commit failure"):
                self._write(0, self.payload[:8])
        finally:
            self.ledger.accept_chunk = original
        self.assertEqual(self._row()["next_index"], 0)
        self.assertEqual(self._staging_path().stat().st_size, 8)
        self.assertEqual(self._write(0, self.payload[:8]), "ACCEPTED")
        self.assertEqual(self._staging_path().read_bytes(), self.payload[:8])
        self.assertEqual(self._row()["received_bytes"], 8)

    def test_fresh_authorization_denial_prevents_filesystem_open(self):
        class ExplodingAdapter:
            def work(self, *args, **kwargs):
                raise AssertionError("filesystem opened after denied authorization")

        def deny():
            raise HandleChunkV2Error("fresh Core authorization denied")

        with self.assertRaisesRegex(HandleChunkV2Error, "authorization denied"):
            self._write(0, self.payload[:8], adapter=ExplodingAdapter(), authorize=deny)
        self.assertEqual(self._row()["next_index"], 0)
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")


if __name__ == "__main__":
    unittest.main(verbosity=2)
