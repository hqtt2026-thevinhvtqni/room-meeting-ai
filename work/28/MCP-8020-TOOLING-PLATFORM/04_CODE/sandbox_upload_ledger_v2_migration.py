"""Explicit, fail-closed SQLite ledger migration for Work28 upload locations.

This module does not activate uploads and does not rewrite legacy paths. It adds
logical-location columns while preserving original path values as forensic data.
The validator below checks ledger metadata only; it MUST NOT authorize filesystem
access. The active backend must independently verify opened handles and object
identity before every read, write, finalize, recovery, abort, or cleanup operation.
"""
from __future__ import annotations

import re
import sqlite3
from typing import Mapping

SCHEMA_VERSION = 2
KNOWN_BACKEND_IDS = frozenset({"posix-dirfd-v1", "windows-handle-v1"})
# Windows is reserved in the schema but unavailable until its native backend
# and reparse-point adversarial test suite are implemented and accepted.
AVAILABLE_BACKEND_IDS = frozenset({"posix-dirfd-v1"})
_LEAF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class LedgerMigrationError(RuntimeError):
    pass


def _columns(connection: sqlite3.Connection, table: str) -> set[str]:
    return {str(row[1]) for row in connection.execute(f"PRAGMA table_info({table})")}


def migrate_upload_location_ledger(connection: sqlite3.Connection) -> dict:
    """Add v2 logical-location columns; existing sessions remain blocked.

    The caller owns the connection. The migration uses BEGIN IMMEDIATE and is
    idempotent. It never resolves, opens, copies, or trusts legacy path values.
    """
    tables = {
        str(row[0])
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }
    if "sessions" not in tables:
        raise LedgerMigrationError("sessions table is missing; refusing implicit schema creation")
    if connection.in_transaction:
        raise LedgerMigrationError("connection already has an active transaction; refusing to commit caller work")

    additions = {
        "location_schema_version": "INTEGER NOT NULL DEFAULT 1",
        "filesystem_backend_id": "TEXT",
        "staging_parent": "TEXT",
        "staging_leaf": "TEXT",
        "destination_parent": "TEXT",
        "destination_leaf": "TEXT",
        "staging_device": "INTEGER",
        "staging_inode": "INTEGER",
        "final_device": "INTEGER",
        "final_inode": "INTEGER",
        "location_migration_state": "TEXT NOT NULL DEFAULT 'LEGACY_PATHS_BLOCKED'",
    }
    connection.execute("BEGIN IMMEDIATE")
    try:
        present = _columns(connection, "sessions")
        missing = [(name, ddl) for name, ddl in additions.items() if name not in present]
        for name, ddl in missing:
            connection.execute(f"ALTER TABLE sessions ADD COLUMN {name} {ddl}")

        connection.execute(
            "UPDATE sessions SET location_migration_state='LEGACY_PATHS_BLOCKED' "
            "WHERE location_schema_version < ? OR location_schema_version IS NULL",
            (SCHEMA_VERSION,),
        )
        connection.execute(
            "CREATE TABLE IF NOT EXISTS upload_location_schema "
            "(singleton INTEGER PRIMARY KEY CHECK(singleton=1), version INTEGER NOT NULL)"
        )
        connection.execute(
            "INSERT INTO upload_location_schema(singleton,version) VALUES(1,?) "
            "ON CONFLICT(singleton) DO UPDATE SET version=MAX(version,excluded.version)",
            (SCHEMA_VERSION,),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise

    blocked = connection.execute(
        "SELECT COUNT(*) FROM sessions WHERE location_schema_version<>? "
        "OR location_migration_state<>'VERIFIED_V2'",
        (SCHEMA_VERSION,),
    ).fetchone()[0]
    return {
        "schema_version": SCHEMA_VERSION,
        "columns_added": [name for name, _ in missing],
        "legacy_sessions_blocked": int(blocked),
        "legacy_paths_preserved_not_followed": True,
    }


def _row_value(row: Mapping, key: str):
    """Read mapping-like rows without requiring sqlite3.Row.get()."""
    try:
        return row[key]
    except (KeyError, IndexError, TypeError):
        return None


def validate_v2_location_metadata(
    row: Mapping,
) -> tuple[str, str, str, str, tuple[int, int]]:
    """Validate ledger metadata only; this function never grants file access.

    A caller MUST use a trusted retained directory handle through the selected
    filesystem backend and compare the actual opened object's identity against
    the ledger identity before performing any filesystem operation.
    """
    if _row_value(row, "location_schema_version") != SCHEMA_VERSION:
        raise LedgerMigrationError("legacy upload row is not eligible for filesystem access")
    if _row_value(row, "location_migration_state") != "VERIFIED_V2":
        raise LedgerMigrationError("upload location has not been verified from trusted handles")

    backend = _row_value(row, "filesystem_backend_id")
    if backend not in KNOWN_BACKEND_IDS:
        raise LedgerMigrationError("unknown filesystem backend")
    if backend not in AVAILABLE_BACKEND_IDS:
        raise LedgerMigrationError("filesystem backend is reserved but not implemented")

    parents = (
        _row_value(row, "staging_parent"),
        _row_value(row, "destination_parent"),
    )
    leaves = (
        _row_value(row, "staging_leaf"),
        _row_value(row, "destination_leaf"),
    )
    for parent in parents:
        if (
            not isinstance(parent, str)
            or parent == ""
            or parent.startswith("/")
            or "\\" in parent
        ):
            raise LedgerMigrationError("invalid logical parent path")
        parts = parent.split("/")
        if parent != "." and any(
            part in ("", ".", "..") or ":" in part for part in parts
        ):
            raise LedgerMigrationError("invalid logical parent component")
    for leaf in leaves:
        if not isinstance(leaf, str) or not _LEAF.fullmatch(leaf):
            raise LedgerMigrationError("invalid logical leaf name")

    dev = _row_value(row, "staging_device")
    ino = _row_value(row, "staging_inode")
    if isinstance(dev, bool) or not isinstance(dev, int) or dev < 0:
        raise LedgerMigrationError("missing verified staging device identity")
    if isinstance(ino, bool) or not isinstance(ino, int) or ino <= 0:
        raise LedgerMigrationError("missing verified staging inode identity")

    final_dev = _row_value(row, "final_device")
    final_ino = _row_value(row, "final_inode")
    if (final_dev is None) != (final_ino is None):
        raise LedgerMigrationError("incomplete final object identity")
    if final_dev is not None:
        if (
            isinstance(final_dev, bool)
            or not isinstance(final_dev, int)
            or final_dev < 0
            or isinstance(final_ino, bool)
            or not isinstance(final_ino, int)
            or final_ino <= 0
        ):
            raise LedgerMigrationError("invalid final object identity")

    return parents[0], leaves[0], parents[1], leaves[1], (dev, ino)


# Backward-compatible name: metadata validation only, never access authorization.
validate_v2_location = validate_v2_location_metadata
