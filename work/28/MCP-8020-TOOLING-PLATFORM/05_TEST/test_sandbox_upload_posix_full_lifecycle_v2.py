"""Full candidate-handler composition tests: BEGIN -> CHUNK -> FINALIZE / ABORT.

Uses temporary POSIX filesystem + SQLite. Callback authorization is a test
double, not deployed Core authorization; this is not MCP 8030 service E2E.
"""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest

from sandbox_upload_handle_begin_v3_recovery_safe_candidate import begin_handle_upload_intent_first_v3
from sandbox_upload_handle_chunk_lifecycle_v2_store_candidate import write_chunk_locked_v2
from sandbox_upload_handle_abort_recovery_v3_store_candidate import abort_handle_upload_v2
from sandbox_upload_durable_publish_adapter_v1 import PublishPlan, publish_in_work
from sandbox_upload_ledger_v2_store_candidate import SQLiteUploadLedgerV2
from sandbox_upload_posix_adapter_v1 import PosixUploadFilesystemAdapter


class PosixFullUploadLifecycleV2Tests(unittest.TestCase):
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
        self.payload = b"full-lifecycle-v2-payload"
        self.request = {
            "principal_id": "PRINCIPAL-FULL-V2",
            "canonical_work_id": "WORK-FULL-V2",
            "sandbox_work_id": "SW-FULL-V2",
            "idempotency_key": "idem-full-v2-live-0001",
            "destination": "reports/full-v2.bin",
            "expected_bytes": len(self.payload),
            "expected_sha256": hashlib.sha256(self.payload).hexdigest(),
            "chunk_size": 8,
            "chunk_count": (len(self.payload) + 7) // 8,
            "grant_id": "GRANT-FULL-V2",
            "session_id": "SESSION-FULL-V2",
            "mapping_id": "MAP-FULL-V2",
            "mapping_version": "1",
            "expires_at": 1900000000,
            "policy_version": "POLICY-FULL-V2",
            "revocation_epoch": 0,
        }
        with self.adapter.work(self.request["sandbox_work_id"], create=True) as work:
            with work.parent("reports", create=True):
                pass

    def tearDown(self):
        os.close(self.lock_fd)
        self.adapter.close()
        self.tmp.cleanup()

    def _core_context(self, row):
        keys = ("grant_id", "session_id", "principal_id", "canonical_work_id",
                "mapping_id", "mapping_version", "policy_version",
                "revocation_epoch", "expires_at")
        return {**{key: row[key] for key in keys}, "authority_expires_at": 1900000300}

    def _begin(self, request=None):
        request = self.request if request is None else request
        result = begin_handle_upload_intent_first_v3(
            adapter=self.adapter,
            lock_directory_fd=self.lock_fd,
            request=request,
            authorize_begin=lambda req: {
                "grant_row": dict(req),
                "authority_context": self._core_context(req),
            },
            ledger=self.ledger,
            max_reserved_bytes=1024 * 1024,
            max_active_uploads=8,
        )
        return result["upload_id"]

    def _row(self, upload_id):
        return self.ledger.get(upload_id)

    def _chunk(self, upload_id, index, payload):
        return write_chunk_locked_v2(
            adapter=self.adapter,
            upload_id=upload_id,
            chunk_index=index,
            payload=payload,
            lock_directory_fd=self.lock_fd,
            load_and_authorize=lambda: {
                "row": self._row(upload_id),
                "authority_context": self._core_context(self._row(upload_id)),
            },
            ledger=self.ledger,
            max_chunk_bytes=8,
        )

    def _publish(self, upload_id):
        def resolve_and_authorize():
            row = self._row(upload_id)
            if not row or row["state"] != "UPLOADING":
                raise AssertionError("fresh authorized UPLOADING row required")
            # Test-side composition guard: all chunk ledger rows must exactly
            # cover the declared byte geometry before publication is attempted.
            chunks = self.ledger.chunks(upload_id)
            if len(chunks) != row["chunk_count"]:
                raise AssertionError("chunk ledger is incomplete")
            for index, chunk in enumerate(chunks):
                offset = index * row["chunk_size"]
                length = min(row["chunk_size"], row["expected_bytes"] - offset)
                if (chunk["chunk_index"], chunk["byte_offset"], chunk["byte_length"]) != (index, offset, length):
                    raise AssertionError("chunk ledger geometry is incomplete or inconsistent")
            identity = (row["staging_device"], row["staging_inode"])
            return PublishPlan(
                work_id=row["sandbox_work_id"],
                staging_relative=f'{row["staging_parent"]}/{row["staging_leaf"]}',
                destination_relative=f'{row["destination_parent"]}/{row["destination_leaf"]}',
                staging_identity=identity,
                expected_sha256=row["expected_sha256"],
                expected_bytes=row["expected_bytes"],
                persist_finalizing=lambda: self.ledger.transition_nonterminal(
                    upload_id, "UPLOADING", "FINALIZING", "UPLOAD_FINALIZING", row["expected_sha256"],
                    authority_context=self._core_context(self._row(upload_id)),
                ),
                persist_published_identity=lambda final_identity, digest, size: self.ledger.record_published_identity(
                    upload_id, {"device": final_identity[0], "inode": final_identity[1]}, digest, size,
                    authority_context=self._core_context(self._row(upload_id)),
                ),
                persist_completed=lambda final_identity, digest, size: self.ledger.complete_upload(
                    upload_id, {"device": final_identity[0], "inode": final_identity[1]}, digest, size,
                    authority_context=self._core_context(self._row(upload_id)),
                ),
            )

        return publish_in_work(
            adapter=self.adapter,
            lock_directory_fd=self.lock_fd,
            upload_id=upload_id,
            resolve_and_authorize=resolve_and_authorize,
        )

    def test_begin_chunk_finalize_composes_and_publishes_exact_bytes(self):
        upload_id = self._begin()
        for index, offset in enumerate(range(0, len(self.payload), 8)):
            self.assertEqual(self._chunk(upload_id, index, self.payload[offset:offset + 8]), "ACCEPTED")
        result = self._publish(upload_id)
        row = self._row(upload_id)
        destination = self.root / row["sandbox_work_id"] / row["destination_parent"] / row["destination_leaf"]
        staging = self.root / row["sandbox_work_id"] / row["staging_parent"] / row["staging_leaf"]
        self.assertTrue(result.readback_verified)
        self.assertEqual(result.byte_count, len(self.payload))
        self.assertEqual(result.sha256, hashlib.sha256(self.payload).hexdigest())
        self.assertEqual(destination.read_bytes(), self.payload)
        self.assertFalse(staging.exists())
        self.assertEqual(row["state"], "COMPLETED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_begin_partial_chunk_abort_cleans_exact_staging_and_releases_quota(self):
        upload_id = self._begin()
        self.assertEqual(self._chunk(upload_id, 0, self.payload[:8]), "ACCEPTED")
        row = self._row(upload_id)
        staging = self.root / row["sandbox_work_id"] / row["staging_parent"] / row["staging_leaf"]
        self.assertTrue(staging.exists())
        result = abort_handle_upload_v2(
            adapter=self.adapter,
            lock_directory_fd=self.lock_fd,
            upload_id=upload_id,
            ledger=self.ledger,
            authorize_abort=lambda fresh_row, operation: self._core_context(fresh_row),
        )
        self.assertEqual(result["state"], "ABORTED")
        self.assertTrue(result["cleanup_verified"])
        self.assertFalse(staging.exists())
        self.assertEqual(self._row(upload_id)["state"], "ABORTED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_finalize_refuses_incomplete_chunk_ledger_before_publication(self):
        upload_id = self._begin()
        self._chunk(upload_id, 0, self.payload[:8])
        with self.assertRaisesRegex(AssertionError, "chunk ledger is incomplete"):
            self._publish(upload_id)
        row = self._row(upload_id)
        self.assertEqual(row["state"], "UPLOADING")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")
        destination = self.root / row["sandbox_work_id"] / row["destination_parent"] / row["destination_leaf"]
        self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
