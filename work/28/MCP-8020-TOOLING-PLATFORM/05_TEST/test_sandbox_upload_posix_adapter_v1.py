"""Tests for the isolated handle-oriented POSIX upload adapter."""
import hashlib
import os
import tempfile
import unittest
from pathlib import Path

from sandbox_upload_posix_adapter_v1 import (
    PosixUploadFilesystemAdapter,
    FilesystemObjectRejected,
)


@unittest.skipUnless(os.name == "posix", "POSIX adapter only")
class PosixUploadAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "sandbox"
        self.root.mkdir()
        self.adapter = PosixUploadFilesystemAdapter(str(self.root))

    def tearDown(self):
        self.adapter.close()
        self.tmp.cleanup()

    def test_create_promote_readback_and_identity_checked_cleanup(self):
        with self.adapter.work("119", create=True) as work:
            with work.parent(".upload-staging", create=True) as staging_fd:
                fd, identity = work.create_exclusive(staging_fd, "UP-1.part")
                try:
                    self.assertEqual(work.write_at(fd, 0, b"payload", max_bytes=7), 7)
                    work.flush_file(fd)
                finally:
                    os.close(fd)
                with work.parent("images", create=True) as final_fd:
                    published = work.promote_no_replace(
                        staging_fd, "UP-1.part", identity, final_fd, "photo.bin"
                    )
                    self.assertEqual(published, identity)
                    read_fd, read_identity = work.open_regular(
                        final_fd, "photo.bin", expected_identity=identity
                    )
                    try:
                        self.assertEqual(read_identity, identity)
                        self.assertEqual(work.read_at(read_fd, 0, 7, max_bytes=7), b"payload")
                        digest, size = work.digest_fd(read_fd, max_bytes=7, chunk_size=3)
                        self.assertEqual(digest, hashlib.sha256(b"payload").hexdigest())
                        self.assertEqual(size, 7)
                    finally:
                        os.close(read_fd)
                    with self.assertRaises(FileExistsError):
                        work.promote_no_replace(
                            staging_fd, "UP-1.part", identity, final_fd, "photo.bin"
                        )
                work.unlink_regular(staging_fd, "UP-1.part", identity)

    def test_read_write_and_digest_enforce_bounds(self):
        with self.adapter.work("119", create=True) as work:
            with work.parent(".upload-staging", create=True) as parent_fd:
                fd, _ = work.create_exclusive(parent_fd, "bounds.part")
                try:
                    with self.assertRaises(ValueError):
                        work.write_at(fd, 0, b"1234", max_bytes=3)
                    work.write_at(fd, 0, b"123", max_bytes=3)
                    with self.assertRaises(ValueError):
                        work.read_at(fd, 0, 4, max_bytes=3)
                    with self.assertRaises(FilesystemObjectRejected):
                        work.digest_fd(fd, max_bytes=2)
                finally:
                    os.close(fd)

    def test_enumeration_returns_identity_and_rejects_symlink(self):
        with self.adapter.work("119", create=True) as work:
            with work.parent(".upload-staging", create=True) as parent_fd:
                fd, identity = work.create_exclusive(parent_fd, "one.part")
                os.write(fd, b"x")
                os.close(fd)
                entries = work.enumerate_regular(parent_fd)
                self.assertEqual(entries, [("one.part", identity, 1)])
                (self.root / "119" / ".upload-staging" / "bad").symlink_to(
                    self.root / "119" / ".upload-staging" / "one.part"
                )
                with self.assertRaises(FilesystemObjectRejected):
                    work.enumerate_regular(parent_fd)

    def test_upload_lock_uses_stable_persistent_lock_file(self):
        with self.adapter.work("119", create=True) as work:
            with work.parent(".locks", create=True) as lock_fd:
                with work.lock_upload(lock_fd, "upload-123"):
                    names = os.listdir(lock_fd)
                    self.assertEqual(len(names), 1)
                    self.assertTrue(names[0].endswith(".lock"))
                self.assertEqual(os.listdir(lock_fd), names)

    def test_open_regular_rejects_identity_mismatch(self):
        with self.adapter.work("119", create=True) as work:
            with work.parent(".upload-staging", create=True) as parent_fd:
                fd, _ = work.create_exclusive(parent_fd, "identity.part")
                os.close(fd)
                with self.assertRaises(FilesystemObjectRejected):
                    work.open_regular(parent_fd, "identity.part", expected_identity=(1, 1))

    def test_unlink_refuses_replaced_entry(self):
        with self.adapter.work("119", create=True) as work:
            with work.parent(".upload-staging", create=True) as parent_fd:
                fd, identity = work.create_exclusive(parent_fd, "UP-2.part")
                try:
                    os.unlink(self.root / "119" / ".upload-staging" / "UP-2.part")
                    replacement = os.open(
                        "UP-2.part", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600,
                        dir_fd=parent_fd,
                    )
                    os.close(replacement)
                    with self.assertRaises(FilesystemObjectRejected):
                        work.unlink_regular(parent_fd, "UP-2.part", identity)
                finally:
                    # Keep the original inode open so the filesystem cannot
                    # immediately recycle its inode number for the replacement.
                    os.close(fd)

    def test_configured_root_replacement_fails_closed(self):
        moved = self.root.with_name("sandbox-original")
        self.root.rename(moved)
        self.root.mkdir()
        with self.assertRaises(FilesystemObjectRejected):
            with self.adapter.work("119", create=True):
                pass

    def test_destination_parent_symlink_is_rejected(self):
        outside = Path(self.tmp.name) / "outside"
        outside.mkdir()
        with self.adapter.work("119", create=True) as work:
            (self.root / "119" / "escape").symlink_to(outside, target_is_directory=True)
            with self.assertRaises(OSError):
                with work.parent("escape"):
                    pass


if __name__ == "__main__":
    unittest.main(verbosity=2)
