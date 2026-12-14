"""Unit tests for the isolated POSIX handle backend prototype."""
import os
import tempfile
import unittest
from pathlib import Path

from sandbox_upload_fs_backend_posix_v1 import FilesystemObjectRejected, PosixHandleBackend


@unittest.skipUnless(os.name == "posix", "POSIX backend only")
class PosixHandleBackendTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "sandbox"
        self.root.mkdir()
        self.backend = PosixHandleBackend(str(self.root))

    def tearDown(self):
        self.backend.close()
        self.tmp.cleanup()

    def test_work_and_nested_dirs_are_handle_relative(self):
        with self.backend.work_dir("119", create=True) as work_fd:
            images_fd = self.backend.ensure_child_dir(work_fd, "images")
            try:
                fd, identity = self.backend.create_exclusive(images_fd, "x.bin")
                try:
                    os.write(fd, b"binary")
                    os.fsync(fd)
                    self.backend.verify_identity(fd, identity)
                finally:
                    os.close(fd)
                check_fd, _ = self.backend.open_regular(images_fd, "x.bin")
                try:
                    self.assertEqual(os.read(check_fd, 6), b"binary")
                finally:
                    os.close(check_fd)
            finally:
                os.close(images_fd)

    def test_group_or_world_writable_work_directory_is_rejected(self):
        with self.backend.work_dir("119", create=True) as work_fd:
            os.close(work_fd)
        os.chmod(self.root / "119", 0o777)
        with self.assertRaises(FilesystemObjectRejected):
            with self.backend.work_dir("119"):
                pass

    def test_group_or_world_writable_sandbox_root_is_rejected(self):
        self.backend.close()
        os.chmod(self.root, 0o777)
        with self.assertRaises(FilesystemObjectRejected):
            PosixHandleBackend(str(self.root))

    def test_symlink_work_root_is_rejected(self):
        outside = Path(self.tmp.name) / "outside"
        outside.mkdir()
        (self.root / "bad").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(OSError):
            with self.backend.work_dir("bad"):
                pass

    def test_retained_handle_is_not_redirected_to_replacement_symlink(self):
        with self.backend.work_dir("119", create=True) as work_fd:
            moved = Path(self.tmp.name) / "moved-work"
            os.rename(self.root / "119", moved)
            outside_target = Path(self.tmp.name) / "outside-target"
            outside_target.mkdir()
            (self.root / "119").symlink_to(outside_target, target_is_directory=True)
            staging_fd = self.backend.ensure_child_dir(work_fd, ".upload-staging")
            try:
                self.assertTrue((moved / ".upload-staging").is_dir())
                self.assertFalse((outside_target / ".upload-staging").exists())
            finally:
                os.close(staging_fd)
        # Important limitation: a directory descriptor does not prevent an
        # actor with write permission on the parent from renaming the opened
        # Work directory outside the Sandbox root. Deployment ACL/ownership
        # must prevent untrusted rename/replacement; this prototype alone does
        # not prove that containment property.

    def test_destination_symlink_parent_is_rejected(self):
        outside = Path(self.tmp.name) / "outside"
        outside.mkdir()
        with self.backend.work_dir("119", create=True) as work_fd:
            (self.root / "119" / "escape").symlink_to(outside, target_is_directory=True)
            with self.assertRaises(OSError):
                with self.backend.parent_dir(work_fd, "escape"):
                    pass

    def test_exclusive_create_rejects_non_leaf_name(self):
        with self.backend.work_dir("119", create=True) as work_fd:
            with self.assertRaises(FilesystemObjectRejected) as caught:
                self.backend.create_exclusive(work_fd, "nested/file.bin")

    def test_exclusive_create_rejects_existing_leaf(self):
        with self.backend.work_dir("119", create=True) as work_fd:
            fd = self.backend.ensure_child_dir(work_fd, ".upload-staging")
            try:
                first, _ = self.backend.create_exclusive(fd, "a.part")
                os.close(first)
                with self.assertRaises(FileExistsError):
                    self.backend.create_exclusive(fd, "a.part")
            finally:
                os.close(fd)

    def test_link_is_no_replace(self):
        with self.backend.work_dir("119", create=True) as work_fd:
            staging_fd = self.backend.ensure_child_dir(work_fd, ".upload-staging")
            try:
                f, _ = self.backend.create_exclusive(staging_fd, "a.part")
                os.write(f, b"payload")
                os.close(f)
                dest = self.backend.ensure_child_dir(work_fd, "images")
                try:
                    self.backend.link_no_replace(staging_fd, "a.part", dest, "x.bin")
                    with self.assertRaises(FileExistsError):
                        self.backend.link_no_replace(staging_fd, "a.part", dest, "x.bin")
                finally:
                    os.close(dest)
            finally:
                os.close(staging_fd)


if __name__ == "__main__":
    unittest.main()



def test_new_directory_entry_is_fsynced_in_its_parent():
    source = Path(__file__).parents[1] / "04_CODE" / "sandbox_upload_fs_backend_posix_v1.py"
    text = source.read_text(encoding="utf-8")
    assert "created = True" in text
    assert "if created:" in text
    assert "os.fsync(parent_fd)" in text


def test_lock_file_creation_is_exclusive_and_directory_fsynced_before_flock():
    source = Path(__file__).parents[1] / "04_CODE" / "sandbox_upload_posix_adapter_v1.py"
    text = source.read_text(encoding="utf-8")
    lock_fn = text.split("def lock_upload(", 1)[1].split("def truncate_fd", 1)[0]
    assert "os.O_EXCL" in lock_fn
    assert "os.fsync(lock_directory_fd)" in lock_fn
    assert lock_fn.index("os.fsync(lock_directory_fd)") < lock_fn.index("fcntl.flock(fd, fcntl.LOCK_EX)")
    assert "follow_symlinks=False" in lock_fn
    assert "opened_identity" in lock_fn
