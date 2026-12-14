"""Unit tests for the explicit fail-closed Work28 upload ledger migration."""
import sqlite3
import unittest

from sandbox_upload_ledger_v2_migration import (
    LedgerMigrationError,
    migrate_upload_location_ledger,
    validate_v2_location,
)


class UploadLedgerV2MigrationTests(unittest.TestCase):
    def make_connection(self):
        db = sqlite3.connect(":memory:")
        db.execute(
            "CREATE TABLE sessions (upload_id TEXT PRIMARY KEY, "
            "staging_path TEXT NOT NULL, final_path TEXT NOT NULL)"
        )
        db.execute(
            "INSERT INTO sessions(upload_id,staging_path,final_path) VALUES(?,?,?)",
            ("UP-legacy", "/old/staging.part", "/old/final.bin"),
        )
        db.commit()
        return db

    def test_migration_preserves_and_blocks_legacy_paths(self):
        db = self.make_connection()
        result = migrate_upload_location_ledger(db)
        row = dict(zip(
            [c[0] for c in db.execute("SELECT * FROM sessions").description],
            db.execute("SELECT * FROM sessions").fetchone(),
        ))
        self.assertEqual(result["schema_version"], 2)
        self.assertEqual(result["legacy_sessions_blocked"], 1)
        self.assertTrue(result["legacy_paths_preserved_not_followed"])
        self.assertEqual(row["staging_path"], "/old/staging.part")
        self.assertEqual(row["final_path"], "/old/final.bin")
        self.assertEqual(row["location_migration_state"], "LEGACY_PATHS_BLOCKED")
        with self.assertRaises(LedgerMigrationError):
            validate_v2_location(row)
        db.close()

    def test_migration_is_idempotent(self):
        db = self.make_connection()
        first = migrate_upload_location_ledger(db)
        second = migrate_upload_location_ledger(db)
        self.assertTrue(first["columns_added"])
        self.assertEqual(second["columns_added"], [])
        self.assertEqual(second["legacy_sessions_blocked"], 1)
        db.close()

    def test_verified_v2_location_accepts_root_parent(self):
        row = {
            "location_schema_version": 2,
            "location_migration_state": "VERIFIED_V2",
            "filesystem_backend_id": "posix-dirfd-v1",
            "staging_parent": ".upload-staging",
            "staging_leaf": "UP-123.part",
            "destination_parent": ".",
            "destination_leaf": "artifact.bin",
            "staging_device": 1,
            "staging_inode": 22,
        }
        result = validate_v2_location(row)
        self.assertEqual(result, (".upload-staging", "UP-123.part", ".", "artifact.bin", (1, 22)))

    def test_verified_v2_location_rejects_traversal(self):
        row = {
            "location_schema_version": 2,
            "location_migration_state": "VERIFIED_V2",
            "filesystem_backend_id": "posix-dirfd-v1",
            "staging_parent": ".upload-staging",
            "staging_leaf": "UP-123.part",
            "destination_parent": "../outside",
            "destination_leaf": "artifact.bin",
            "staging_device": 1,
            "staging_inode": 22,
        }
        with self.assertRaises(LedgerMigrationError):
            validate_v2_location(row)

    def test_unknown_backend_fails_closed(self):
        row = {
            "location_schema_version": 2,
            "location_migration_state": "VERIFIED_V2",
            "filesystem_backend_id": "pathlib-fallback",
            "staging_parent": ".upload-staging",
            "staging_leaf": "UP-123.part",
            "destination_parent": ".",
            "destination_leaf": "artifact.bin",
            "staging_device": 1,
            "staging_inode": 22,
        }
        with self.assertRaises(LedgerMigrationError):
            validate_v2_location(row)


    def valid_v2_row(self):
        return {
            "location_schema_version": 2,
            "location_migration_state": "VERIFIED_V2",
            "filesystem_backend_id": "posix-dirfd-v1",
            "staging_parent": ".upload-staging",
            "staging_leaf": "UP-123.part",
            "destination_parent": ".",
            "destination_leaf": "artifact.bin",
            "staging_device": 1,
            "staging_inode": 22,
        }

    def test_reserved_windows_backend_fails_closed(self):
        row = self.valid_v2_row()
        row["filesystem_backend_id"] = "windows-handle-v1"
        with self.assertRaisesRegex(LedgerMigrationError, "reserved but not implemented"):
            validate_v2_location(row)

    def test_incomplete_final_identity_pair_fails_closed(self):
        row = self.valid_v2_row()
        row["final_device"] = 1
        with self.assertRaisesRegex(LedgerMigrationError, "incomplete final object identity"):
            validate_v2_location(row)

    def test_complete_final_identity_pair_is_accepted(self):
        row = self.valid_v2_row()
        row["final_device"] = 1
        row["final_inode"] = 33
        result = validate_v2_location(row)
        self.assertEqual(result[-1], (1, 22))


    def test_migration_refuses_connection_with_caller_transaction(self):
        db = self.make_connection()
        db.execute("UPDATE sessions SET upload_id=upload_id")
        self.assertTrue(db.in_transaction)
        with self.assertRaisesRegex(LedgerMigrationError, "active transaction"):
            migrate_upload_location_ledger(db)
        db.rollback()
        db.close()

    def test_migration_refuses_missing_sessions_table(self):
        db = sqlite3.connect(":memory:")
        with self.assertRaisesRegex(LedgerMigrationError, "sessions table is missing"):
            migrate_upload_location_ledger(db)
        db.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
