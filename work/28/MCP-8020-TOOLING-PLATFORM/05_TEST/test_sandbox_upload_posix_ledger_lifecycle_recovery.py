"""POSIX filesystem + SQLite Ledger V2 lifecycle recovery integration tests.

Uses temporary, owner-controlled directories. These tests exercise real local
POSIX file descriptors, hard-link publication, directory fsync, SQLite state,
and recovery callsites. They do not prove deployed root ancestry/ACL trust,
power-loss behavior, native Windows semantics, or MCP/Core runtime wiring.
"""
import hashlib
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from sandbox_upload_handle_abort_recovery_v3_store_candidate import (
    V2HandleRecoveryError,
    abort_handle_upload_v2,
    recover_aborting_handle_upload_v2,
    recover_finalizing_handle_upload_v2,
)
from sandbox_upload_ledger_v2_store_candidate import SQLiteUploadLedgerV2
from sandbox_upload_posix_adapter_v1 import PosixUploadFilesystemAdapter


@unittest.skipUnless(os.name == "posix", "POSIX handle adapter integration only")
class PosixLedgerLifecycleRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "sandbox"
        self.root.mkdir(mode=0o700)
        self.adapter = PosixUploadFilesystemAdapter(str(self.root))
        # The lock root is provisioned separately from the Work content root.
        self.lock_root = Path(self.tmp.name) / "upload-locks"
        self.lock_root.mkdir(mode=0o700)
        self.lock_fd = os.open(self.lock_root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.db = os.path.join(self.tmp.name, "ledger.sqlite3")
        self.ledger = SQLiteUploadLedgerV2(self.db, busy_timeout_ms=10000)
        self.ledger.initialize_schema()
        self.payload = b"work28-finalize-abort-recovery"
        self.digest = hashlib.sha256(self.payload).hexdigest()
        self.upload_id = "UP-INTEGRATION-1"
        self.intent_id = "INT-INTEGRATION-1"

        with self.adapter.work("SW-INTEGRATION", create=True) as work:
            with work.parent(".upload-staging", create=True) as staging_fd:
                fd, self.identity = work.create_exclusive(staging_fd, self.upload_id + ".part")
                try:
                    work.write_at(fd, 0, self.payload, max_bytes=len(self.payload))
                    work.flush_file(fd)
                finally:
                    os.close(fd)
            with work.parent("reports", create=True):
                pass
        intent = {
            "intent_id": self.intent_id,
            "upload_id": self.upload_id,
            "staging_parent": ".upload-staging",
            "staging_leaf": self.upload_id + ".part",
            "grant_id": "GRANT-INTEGRATION",
            "principal_id": "PRINCIPAL-INTEGRATION",
            "session_id": "SESSION-INTEGRATION",
            "canonical_work_id": "WORK-INTEGRATION",
            "sandbox_work_id": "SW-INTEGRATION",
            "mapping_id": "MAP-INTEGRATION",
            "mapping_version": "1",
            "destination": "reports/" + self.upload_id + ".bin",
            "expires_at": 1900000000,
            "policy_version": "POLICY-INTEGRATION",
            "revocation_epoch": 0,
            "expected_bytes": len(self.payload),
            "expected_sha256": self.digest,
            "chunk_size": 16,
            "chunk_count": (len(self.payload) + 15) // 16,
            "idempotency_key": "idem-" + self.upload_id,
        }
        self.ledger.reserve_begin_intent(intent, 1024 * 1024, 8)
        self.ledger.record_begin_staging_identity(
            self.intent_id, {"device": self.identity[0], "inode": self.identity[1]}
        )
        session = {
            **intent,
            "destination_parent": "reports",
            "destination_leaf": self.upload_id + ".bin",
            "filesystem_backend_id": "posix-dirfd-v1",
            "location_schema_version": 2,
            "location_migration_state": "VERIFIED_V2",
            "staging_device": self.identity[0],
            "staging_inode": self.identity[1],
        }
        self.ledger.commit_begin_intent(self.intent_id, session)

    def tearDown(self):
        os.close(self.lock_fd)
        self.adapter.close()
        self.tmp.cleanup()

    def _lock_fd_call(self, callback):
        return callback(self.lock_fd)

    def _publish_hardlink(self):
        with self.adapter.work("SW-INTEGRATION", create=False) as work:
            with work.parent(".upload-staging", create=False) as src:
                with work.parent("reports", create=False) as dst:
                    final_identity = work.promote_no_replace(
                        src, self.upload_id + ".part", self.identity,
                        dst, self.upload_id + ".bin",
                    )
                    work.flush_directory(dst)
                    return final_identity


    def _run_crash_child(self, source):
        env = dict(os.environ)
        code_dir = str(Path(__file__).parents[1] / "04_CODE")
        env["PYTHONPATH"] = code_dir + os.pathsep + env.get("PYTHONPATH", "")
        proc = subprocess.run(
            [sys.executable, "-c", source],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stdout={proc.stdout} stderr={proc.stderr}")

    def _authorize(self, row, operation):
        return True

    def test_finalize_recovery_adopts_unrecorded_destination_only_with_same_inode_staging_anchor(self):
        self.ledger.transition_nonterminal(
            self.upload_id, "UPLOADING", "FINALIZING", "UPLOAD_FINALIZE_INTENT"
        )
        self.assertEqual(self._publish_hardlink(), self.identity)

        result = self._lock_fd_call(lambda lock_fd: recover_finalizing_handle_upload_v2(
            adapter=self.adapter, lock_directory_fd=lock_fd,
            upload_id=self.upload_id, ledger=self.ledger,
            authorize_recovery=self._authorize,
        ))
        self.assertEqual(result["state"], "COMPLETED")
        self.assertTrue(result["readback_verified"])
        self.assertEqual(result["bytes"], len(self.payload))
        self.assertEqual(result["sha256"], self.digest)
        self.assertEqual(self.ledger.get(self.upload_id)["state"], "COMPLETED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_finalize_recovery_completes_after_identity_record_and_staging_cleanup(self):
        self.ledger.transition_nonterminal(
            self.upload_id, "UPLOADING", "FINALIZING", "UPLOAD_FINALIZE_INTENT"
        )
        final_identity = self._publish_hardlink()
        self.ledger.record_published_identity(
            self.upload_id,
            {"device": final_identity[0], "inode": final_identity[1]},
            self.digest,
            len(self.payload),
        )
        with self.adapter.work("SW-INTEGRATION", create=False) as work:
            with work.parent(".upload-staging", create=False) as src:
                work.unlink_regular(src, self.upload_id + ".part", self.identity)
                work.flush_directory(src)

        result = self._lock_fd_call(lambda lock_fd: recover_finalizing_handle_upload_v2(
            adapter=self.adapter, lock_directory_fd=lock_fd,
            upload_id=self.upload_id, ledger=self.ledger,
            authorize_recovery=self._authorize,
        ))
        self.assertEqual(result["state"], "COMPLETED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_finalize_recovery_refuses_republish_when_bound_destination_is_missing(self):
        self.ledger.transition_nonterminal(
            self.upload_id, "UPLOADING", "FINALIZING", "UPLOAD_FINALIZE_INTENT"
        )
        self.ledger.record_published_identity(
            self.upload_id,
            {"device": self.identity[0], "inode": self.identity[1]},
            self.digest,
            len(self.payload),
        )
        with self.assertRaisesRegex(V2HandleRecoveryError, "ledger-bound destination is missing"):
            self._lock_fd_call(lambda lock_fd: recover_finalizing_handle_upload_v2(
                adapter=self.adapter, lock_directory_fd=lock_fd,
                upload_id=self.upload_id, ledger=self.ledger,
                authorize_recovery=self._authorize,
            ))
        self.assertEqual(self.ledger.get(self.upload_id)["state"], "FINALIZING")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_finalize_parent_unavailable_does_not_mark_completed_or_release_quota(self):
        self.ledger.transition_nonterminal(
            self.upload_id, "UPLOADING", "FINALIZING", "UPLOAD_FINALIZE_INTENT"
        )
        self._publish_hardlink()
        staging = self.root / "SW-INTEGRATION" / ".upload-staging"
        os.rename(staging, self.root / "SW-INTEGRATION" / ".upload-staging.moved")

        with self.assertRaises(FileNotFoundError):
            self._lock_fd_call(lambda lock_fd: recover_finalizing_handle_upload_v2(
                adapter=self.adapter, lock_directory_fd=lock_fd,
                upload_id=self.upload_id, ledger=self.ledger,
                authorize_recovery=self._authorize,
            ))
        self.assertEqual(self.ledger.get(self.upload_id)["state"], "FINALIZING")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_abort_recovery_unlinks_exact_staging_inode_and_releases_quota(self):
        self.ledger.transition_nonterminal(
            self.upload_id, "UPLOADING", "ABORTING", "UPLOAD_ABORT_INTENT"
        )
        result = self._lock_fd_call(lambda lock_fd: recover_aborting_handle_upload_v2(
            adapter=self.adapter, lock_directory_fd=lock_fd,
            upload_id=self.upload_id, ledger=self.ledger,
            authorize_recovery=self._authorize,
        ))
        self.assertEqual(result["state"], "ABORTED")
        self.assertEqual(self.ledger.get(self.upload_id)["state"], "ABORTED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_abort_recovery_accepts_exact_leaf_enoent_after_cleanup_but_not_missing_parent(self):
        self.ledger.transition_nonterminal(
            self.upload_id, "UPLOADING", "ABORTING", "UPLOAD_ABORT_INTENT"
        )
        with self.adapter.work("SW-INTEGRATION", create=False) as work:
            with work.parent(".upload-staging", create=False) as src:
                work.unlink_regular(src, self.upload_id + ".part", self.identity)
                work.flush_directory(src)

        result = self._lock_fd_call(lambda lock_fd: recover_aborting_handle_upload_v2(
            adapter=self.adapter, lock_directory_fd=lock_fd,
            upload_id=self.upload_id, ledger=self.ledger,
            authorize_recovery=self._authorize,
        ))
        self.assertEqual(result["state"], "ABORTED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_abort_recovery_parent_unavailable_keeps_aborting_and_quota_reserved(self):
        self.ledger.transition_nonterminal(
            self.upload_id, "UPLOADING", "ABORTING", "UPLOAD_ABORT_INTENT"
        )
        staging = self.root / "SW-INTEGRATION" / ".upload-staging"
        os.rename(staging, self.root / "SW-INTEGRATION" / ".upload-staging.moved")

        with self.assertRaises(FileNotFoundError):
            self._lock_fd_call(lambda lock_fd: recover_aborting_handle_upload_v2(
                adapter=self.adapter, lock_directory_fd=lock_fd,
                upload_id=self.upload_id, ledger=self.ledger,
                authorize_recovery=self._authorize,
            ))
        self.assertEqual(self.ledger.get(self.upload_id)["state"], "ABORTING")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")



    def test_process_exit_after_publish_before_ledger_identity_recovers_same_inode_pair(self):
        self.ledger.transition_nonterminal(
            self.upload_id, "UPLOADING", "FINALIZING", "UPLOAD_FINALIZE_INTENT"
        )
        source = """
import os
from sandbox_upload_posix_adapter_v1 import PosixUploadFilesystemAdapter, PosixWorkHandle
adapter = PosixUploadFilesystemAdapter(__ROOT__)
lock_fd = os.open(__LOCKROOT__, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
with PosixWorkHandle.lock_upload(lock_fd, __UPLOAD__):
    with adapter.work("SW-INTEGRATION", create=False) as work:
        with work.parent(".upload-staging", create=False) as src:
            with work.parent("reports", create=False) as dst:
                work.promote_no_replace(src, __STAGING_LEAF__, __IDENTITY__, dst, __DEST_LEAF__)
                work.flush_directory(dst)
    os._exit(0)
"""
        source = (source.replace("__ROOT__", repr(str(self.root)))
                        .replace("__LOCKROOT__", repr(str(self.lock_root)))
                        .replace("__UPLOAD__", repr(self.upload_id))
                        .replace("__STAGING_LEAF__", repr(self.upload_id + ".part"))
                        .replace("__DEST_LEAF__", repr(self.upload_id + ".bin"))
                        .replace("__IDENTITY__", repr(self.identity)))
        self._run_crash_child(source)
        result = self._lock_fd_call(lambda lock_fd: recover_finalizing_handle_upload_v2(
            adapter=self.adapter, lock_directory_fd=lock_fd,
            upload_id=self.upload_id, ledger=self.ledger,
            authorize_recovery=self._authorize,
        ))
        self.assertEqual(result["state"], "COMPLETED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_process_exit_after_identity_binding_and_staging_unlink_recovers_completion(self):
        self.ledger.transition_nonterminal(
            self.upload_id, "UPLOADING", "FINALIZING", "UPLOAD_FINALIZE_INTENT"
        )
        final_identity = self._publish_hardlink()
        self.ledger.record_published_identity(
            self.upload_id,
            {"device": final_identity[0], "inode": final_identity[1]},
            self.digest,
            len(self.payload),
        )
        source = """
import os
from sandbox_upload_posix_adapter_v1 import PosixUploadFilesystemAdapter, PosixWorkHandle
adapter = PosixUploadFilesystemAdapter(__ROOT__)
lock_fd = os.open(__LOCKROOT__, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
with PosixWorkHandle.lock_upload(lock_fd, __UPLOAD__):
    with adapter.work("SW-INTEGRATION", create=False) as work:
        with work.parent(".upload-staging", create=False) as src:
            work.unlink_regular(src, __STAGING_LEAF__, __IDENTITY__)
            work.flush_directory(src)
    os._exit(0)
"""
        source = (source.replace("__ROOT__", repr(str(self.root)))
                        .replace("__LOCKROOT__", repr(str(self.lock_root)))
                        .replace("__UPLOAD__", repr(self.upload_id))
                        .replace("__STAGING_LEAF__", repr(self.upload_id + ".part"))
                        .replace("__IDENTITY__", repr(self.identity)))
        self._run_crash_child(source)
        result = self._lock_fd_call(lambda lock_fd: recover_finalizing_handle_upload_v2(
            adapter=self.adapter, lock_directory_fd=lock_fd,
            upload_id=self.upload_id, ledger=self.ledger,
            authorize_recovery=self._authorize,
        ))
        self.assertEqual(result["state"], "COMPLETED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_process_exit_after_abort_unlink_recovers_terminal_quota_release(self):
        self.ledger.transition_nonterminal(
            self.upload_id, "UPLOADING", "ABORTING", "UPLOAD_ABORT_INTENT"
        )
        source = """
import os
from sandbox_upload_posix_adapter_v1 import PosixUploadFilesystemAdapter, PosixWorkHandle
adapter = PosixUploadFilesystemAdapter(__ROOT__)
lock_fd = os.open(__LOCKROOT__, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
with PosixWorkHandle.lock_upload(lock_fd, __UPLOAD__):
    with adapter.work("SW-INTEGRATION", create=False) as work:
        with work.parent(".upload-staging", create=False) as src:
            work.unlink_regular(src, __STAGING_LEAF__, __IDENTITY__)
            work.flush_directory(src)
    os._exit(0)
"""
        source = (source.replace("__ROOT__", repr(str(self.root)))
                        .replace("__LOCKROOT__", repr(str(self.lock_root)))
                        .replace("__UPLOAD__", repr(self.upload_id))
                        .replace("__STAGING_LEAF__", repr(self.upload_id + ".part"))
                        .replace("__IDENTITY__", repr(self.identity)))
        self._run_crash_child(source)
        result = self._lock_fd_call(lambda lock_fd: recover_aborting_handle_upload_v2(
            adapter=self.adapter, lock_directory_fd=lock_fd,
            upload_id=self.upload_id, ledger=self.ledger,
            authorize_recovery=self._authorize,
        ))
        self.assertEqual(result["state"], "ABORTED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")


    def test_abort_recovery_fsyncs_parent_when_prior_unlink_removed_leaf_but_fsync_failed(self):
        self.ledger.transition_nonterminal(
            self.upload_id, "UPLOADING", "ABORTING", "UPLOAD_ABORT_INTENT"
        )
        parent_info = os.stat(self.root / "SW-INTEGRATION" / ".upload-staging")
        parent_identity = (parent_info.st_dev, parent_info.st_ino)
        real_fsync = os.fsync
        failed = {"value": False}

        def fail_first_staging_fsync(fd):
            info = os.fstat(fd)
            if (info.st_dev, info.st_ino) == parent_identity and not failed["value"]:
                failed["value"] = True
                raise OSError("injected staging directory fsync failure")
            return real_fsync(fd)

        with patch("sandbox_upload_posix_adapter_v1.os.fsync", side_effect=fail_first_staging_fsync):
            with self.assertRaisesRegex(OSError, "injected staging directory fsync failure"):
                self._lock_fd_call(lambda lock_fd: recover_aborting_handle_upload_v2(
                    adapter=self.adapter, lock_directory_fd=lock_fd,
                    upload_id=self.upload_id, ledger=self.ledger,
                    authorize_recovery=self._authorize,
                ))

        self.assertFalse((self.root / "SW-INTEGRATION" / ".upload-staging" / (self.upload_id + ".part")).exists())
        self.assertEqual(self.ledger.get(self.upload_id)["state"], "ABORTING")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

        fsynced_directories = []

        def record_fsync(fd):
            info = os.fstat(fd)
            fsynced_directories.append((info.st_dev, info.st_ino))
            return real_fsync(fd)

        with patch("sandbox_upload_posix_adapter_v1.os.fsync", side_effect=record_fsync):
            result = self._lock_fd_call(lambda lock_fd: recover_aborting_handle_upload_v2(
                adapter=self.adapter, lock_directory_fd=lock_fd,
                upload_id=self.upload_id, ledger=self.ledger,
                authorize_recovery=self._authorize,
            ))
        self.assertIn(parent_identity, fsynced_directories)
        self.assertEqual(result["state"], "ABORTED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

    def test_finalize_recovery_fsyncs_parent_when_prior_unlink_removed_leaf_but_fsync_failed(self):
        self.ledger.transition_nonterminal(
            self.upload_id, "UPLOADING", "FINALIZING", "UPLOAD_FINALIZE_INTENT"
        )
        final_identity = self._publish_hardlink()
        self.ledger.record_published_identity(
            self.upload_id,
            {"device": final_identity[0], "inode": final_identity[1]},
            self.digest,
            len(self.payload),
        )
        parent_info = os.stat(self.root / "SW-INTEGRATION" / ".upload-staging")
        parent_identity = (parent_info.st_dev, parent_info.st_ino)
        real_fsync = os.fsync
        failed = {"value": False}

        def fail_first_staging_fsync(fd):
            info = os.fstat(fd)
            if (info.st_dev, info.st_ino) == parent_identity and not failed["value"]:
                failed["value"] = True
                raise OSError("injected staging directory fsync failure")
            return real_fsync(fd)

        with patch("sandbox_upload_posix_adapter_v1.os.fsync", side_effect=fail_first_staging_fsync):
            with self.assertRaisesRegex(OSError, "injected staging directory fsync failure"):
                self._lock_fd_call(lambda lock_fd: recover_finalizing_handle_upload_v2(
                    adapter=self.adapter, lock_directory_fd=lock_fd,
                    upload_id=self.upload_id, ledger=self.ledger,
                    authorize_recovery=self._authorize,
                ))

        self.assertFalse((self.root / "SW-INTEGRATION" / ".upload-staging" / (self.upload_id + ".part")).exists())
        self.assertEqual(self.ledger.get(self.upload_id)["state"], "FINALIZING")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")

        fsynced_directories = []

        def record_fsync(fd):
            info = os.fstat(fd)
            fsynced_directories.append((info.st_dev, info.st_ino))
            return real_fsync(fd)

        with patch("sandbox_upload_posix_adapter_v1.os.fsync", side_effect=record_fsync):
            result = self._lock_fd_call(lambda lock_fd: recover_finalizing_handle_upload_v2(
                adapter=self.adapter, lock_directory_fd=lock_fd,
                upload_id=self.upload_id, ledger=self.ledger,
                authorize_recovery=self._authorize,
            ))
        self.assertIn(parent_identity, fsynced_directories)
        self.assertEqual(result["state"], "COMPLETED")
        self.assertEqual(self.ledger.reconcile_quota()["status"], "CONSISTENT")


    def test_same_upload_lock_serializes_two_independent_processes(self):
        env = dict(os.environ)
        code_dir = str(Path(__file__).parents[1] / "04_CODE")
        env["PYTHONPATH"] = code_dir + os.pathsep + env.get("PYTHONPATH", "")
        lock_root = repr(str(self.lock_root))
        source_a = f"""
import os, sys
from sandbox_upload_posix_adapter_v1 import PosixWorkHandle
lock_fd = os.open({lock_root}, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
with PosixWorkHandle.lock_upload(lock_fd, "same-upload"):
    print("A_LOCKED", flush=True)
    sys.stdin.readline()
"""
        source_b = f"""
import os
from sandbox_upload_posix_adapter_v1 import PosixWorkHandle
lock_fd = os.open({lock_root}, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
with PosixWorkHandle.lock_upload(lock_fd, "same-upload"):
    print("B_LOCKED", flush=True)
"""
        proc_a = subprocess.Popen(
            [sys.executable, "-c", source_a], env=env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, bufsize=1,
        )
        proc_b = None
        try:
            self.assertEqual(proc_a.stdout.readline().strip(), "A_LOCKED")
            proc_b = subprocess.Popen(
                [sys.executable, "-c", source_b], env=env,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, bufsize=1,
            )
            ready, _, _ = select.select([proc_b.stdout], [], [], 0.25)
            self.assertFalse(ready, "second process entered the same-upload critical section early")
            proc_a.stdin.write("release\n")
            proc_a.stdin.flush()
            self.assertEqual(proc_a.wait(timeout=10), 0)
            ready, _, _ = select.select([proc_b.stdout], [], [], 10)
            self.assertTrue(ready, "second process did not acquire the released upload lock")
            self.assertEqual(proc_b.stdout.readline().strip(), "B_LOCKED")
            self.assertEqual(proc_b.wait(timeout=10), 0)
        finally:
            if proc_a.poll() is None:
                proc_a.kill()
                proc_a.wait(timeout=5)
            if proc_b is not None and proc_b.poll() is None:
                proc_b.kill()
                proc_b.wait(timeout=5)
            for proc in (proc_a, proc_b):
                if proc is not None:
                    for stream in (proc.stdin, proc.stdout, proc.stderr):
                        if stream is not None:
                            stream.close()

if __name__ == "__main__":
    unittest.main(verbosity=2)
