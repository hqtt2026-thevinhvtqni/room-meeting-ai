"""Contract tests for durable Work 28 publication ordering; not yet executed."""
import hashlib
import os
import unittest

from sandbox_upload_durable_publish_v1 import (
    DurablePublishError,
    publish_durable,
    inspect_recovery_destination,
)


class FakeBackend:
    def __init__(self, data=b"payload", destination_exists=False):
        self.data = data
        self.digest = hashlib.sha256(data).hexdigest()
        self.size = len(data)
        self.destination_exists = destination_exists
        self.events = []

    def open_regular(self, parent_fd, leaf, flags=os.O_RDONLY, *, expected_identity=None):
        self.events.append(("open", leaf, expected_identity))
        return os.open(os.devnull, os.O_RDONLY), expected_identity or (5, 10)

    def digest_fd(self, file_fd, *, max_bytes, chunk_size=1024 * 1024):
        self.events.append(("digest", max_bytes))
        return self.digest, self.size

    def flush_file(self, file_fd):
        self.events.append(("flush_file",))

    def promote_no_replace(self, source_parent_fd, source_leaf, source_identity,
                           destination_parent_fd, destination_leaf):
        self.events.append(("promote",))
        if self.destination_exists:
            raise FileExistsError(destination_leaf)
        return source_identity

    def flush_directory(self, directory_fd):
        self.events.append(("flush_dir", directory_fd))

    def unlink_regular(self, parent_fd, leaf, expected_identity):
        self.events.append(("unlink", leaf, expected_identity))


class DurablePublishTests(unittest.TestCase):
    def test_completed_is_last_after_durable_publish_readback_and_cleanup(self):
        backend = FakeBackend()
        events = []
        result = publish_durable(
            backend=backend, staging_parent_fd=11, staging_leaf="u.part",
            staging_identity=(5, 10), destination_parent_fd=12,
            destination_leaf="artifact.bin", expected_sha256=backend.digest,
            expected_bytes=backend.size,
            persist_finalizing=lambda: events.append("FINALIZING"),
            persist_published_identity=lambda identity, digest, size: events.append("IDENTITY_RECORDED"),
            persist_completed=lambda identity, digest, size: events.append("COMPLETED"),
        )
        self.assertTrue(result.readback_verified)
        self.assertEqual(events, ["FINALIZING", "IDENTITY_RECORDED", "COMPLETED"])
        names = [e[0] for e in backend.events]
        self.assertLess(events.index("IDENTITY_RECORDED"), events.index("COMPLETED"))
        self.assertLess(names.index("promote"), names.index("unlink"))
        self.assertLess(names.index("unlink"), names.index("flush_dir", names.index("unlink")))
        self.assertEqual(result.final_identity, (5, 10))

    def test_existing_destination_fails_closed_without_completed(self):
        backend = FakeBackend(destination_exists=True)
        completed = []
        with self.assertRaises(DurablePublishError):
            publish_durable(
                backend=backend, staging_parent_fd=11, staging_leaf="u.part",
                staging_identity=(5, 10), destination_parent_fd=12,
                destination_leaf="artifact.bin", expected_sha256=backend.digest,
                expected_bytes=backend.size,
                persist_finalizing=lambda: None,
                persist_published_identity=lambda *args: None,
                persist_completed=lambda *args: completed.append(args),
            )
        self.assertEqual(completed, [])
        self.assertNotIn(("unlink", "u.part", (5, 10)), backend.events)

    def test_recovery_accepts_only_exact_destination_digest_and_size(self):
        backend = FakeBackend()
        result = inspect_recovery_destination(
            backend=backend, destination_parent_fd=12,
            destination_leaf="artifact.bin", expected_sha256=backend.digest,
            expected_bytes=backend.size, known_final_identity=(5, 10),
        )
        self.assertTrue(result.readback_verified)
        backend.size += 1
        with self.assertRaises(DurablePublishError):
            inspect_recovery_destination(
                backend=backend, destination_parent_fd=12,
                destination_leaf="artifact.bin", expected_sha256=backend.digest,
                expected_bytes=backend.size - 1, known_final_identity=(5, 10),
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
