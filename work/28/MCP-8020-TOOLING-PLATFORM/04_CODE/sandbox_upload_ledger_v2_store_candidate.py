"""Isolated SQLite V2 upload ledger store candidate for Work28.

No filesystem operations, Core calls, MCP registration, or runtime wiring.
All mutating operations are transactional and fail closed on row-count mismatch.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import time
from contextlib import contextmanager

from sandbox_upload_verified_authority_v1 import VerifiedUploadAuthorityContext, VerifiedUploadAuthorityError
from typing import Any, Iterator


class LedgerV2Error(RuntimeError):
    pass


class LedgerV2Conflict(LedgerV2Error):
    pass


class SQLiteUploadLedgerV2:
    SCHEMA_VERSION = 4
    ACTIVE_SESSION_STATES = ("UPLOADING", "FINALIZING", "ABORTING")
    INTENT_PREPARED = "PREPARED"

    def __init__(self, database_path: str, *, busy_timeout_ms: int = 5000):
        if not isinstance(database_path, str) or not database_path:
            raise LedgerV2Error("database path required")
        if isinstance(busy_timeout_ms, bool) or not isinstance(busy_timeout_ms, int) or busy_timeout_ms < 1:
            raise LedgerV2Error("invalid busy timeout")
        self.database_path = database_path
        self.busy_timeout_ms = busy_timeout_ms

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            self.database_path,
            timeout=self.busy_timeout_ms / 1000,
            isolation_level=None,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute(f"PRAGMA busy_timeout={self.busy_timeout_ms}")
        conn.execute("PRAGMA synchronous=FULL")
        return conn

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def _now() -> int:
        return int(time.time())

    @staticmethod
    def _json(value: Any) -> str:
        try:
            return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        except (TypeError, ValueError) as exc:
            raise LedgerV2Error("non-serializable ledger value") from exc

    @staticmethod
    def _positive_int(value: Any, field: str, *, allow_zero: bool = False) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise LedgerV2Error(f"invalid {field}")
        if value < (0 if allow_zero else 1):
            raise LedgerV2Error(f"invalid {field}")
        return value

    @staticmethod
    def _sha(value: Any, field: str = "digest") -> str:
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise LedgerV2Error(f"invalid {field}")
        return value

    def initialize_schema(self) -> None:
        """Create an empty V2 schema; refuse unknown or incompatible databases."""
        conn = self._connect()
        try:
            conn.execute("PRAGMA journal_mode=WAL")
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            tables = {
                row[0] for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                )
            }
            expected = {"sessions", "upload_begin_intents", "chunks", "quota", "audit"}
            if version not in (0, 3, self.SCHEMA_VERSION):
                raise LedgerV2Conflict("unsupported database schema version")
            if tables and not expected.issubset(tables):
                raise LedgerV2Conflict("non-empty database is not a compatible V2 ledger")
            if tables and version == 0:
                raise LedgerV2Conflict("existing tables without V2 version marker")
            if tables:
                required_columns = {
                    "sessions": {"upload_id", "grant_id", "principal_id", "canonical_work_id",
                                 "expected_bytes", "expected_sha256", "state", "staging_device",
                                 "staging_inode", "final_device", "final_inode"},
                    "upload_begin_intents": {"intent_id", "upload_id", "staging_parent", "staging_leaf",
                                             "staging_device", "staging_inode", "principal_id",
                                             "canonical_work_id", "expected_bytes", "expected_sha256", "state"},
                    "chunks": {"upload_id", "chunk_index", "byte_offset", "byte_length", "sha256"},
                    "quota": {"canonical_work_id", "reserved_bytes", "active_uploads"},
                    "audit": {"sequence", "event", "object_id", "outcome"},
                }
                for table, required_cols in required_columns.items():
                    actual_cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
                    if not required_cols.issubset(actual_cols):
                        raise LedgerV2Conflict(f"incompatible V2 table: {table}")
                if version == self.SCHEMA_VERSION:
                    audit_authority_columns = {
                        "grant_id", "session_id", "mapping_id", "mapping_version",
                        "policy_version", "revocation_epoch", "expires_at",
                    }
                    actual_audit_columns = {
                        r[1] for r in conn.execute("PRAGMA table_info(audit)")
                    }
                    if not audit_authority_columns.issubset(actual_audit_columns):
                        raise LedgerV2Conflict("incompatible V4 audit provenance schema")
            conn.executescript("""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS sessions (
                    upload_id TEXT PRIMARY KEY,
                    grant_id TEXT NOT NULL, principal_id TEXT NOT NULL,
                    session_id TEXT NOT NULL, canonical_work_id TEXT NOT NULL,
                    sandbox_work_id TEXT NOT NULL, mapping_id TEXT NOT NULL,
                    mapping_version TEXT NOT NULL, destination TEXT NOT NULL,
                    expires_at INTEGER NOT NULL, policy_version TEXT NOT NULL,
                    revocation_epoch INTEGER NOT NULL,
                    expected_bytes INTEGER NOT NULL CHECK(expected_bytes >= 0),
                    expected_sha256 TEXT NOT NULL CHECK(length(expected_sha256)=64),
                    chunk_size INTEGER NOT NULL CHECK(chunk_size > 0),
                    chunk_count INTEGER NOT NULL CHECK(chunk_count >= 0),
                    received_bytes INTEGER NOT NULL DEFAULT 0 CHECK(received_bytes >= 0),
                    next_index INTEGER NOT NULL DEFAULT 0 CHECK(next_index >= 0),
                    state TEXT NOT NULL CHECK(state IN ('UPLOADING','FINALIZING','ABORTING','COMPLETED','ABORTED')),
                    staging_parent TEXT NOT NULL, staging_leaf TEXT NOT NULL,
                    destination_parent TEXT NOT NULL, destination_leaf TEXT NOT NULL,
                    filesystem_backend_id TEXT NOT NULL,
                    location_schema_version INTEGER NOT NULL,
                    location_migration_state TEXT NOT NULL,
                    staging_device INTEGER NOT NULL, staging_inode INTEGER NOT NULL,
                    final_device INTEGER, final_inode INTEGER,
                    completed_sha256 TEXT,
                    idempotency_key TEXT NOT NULL,
                    created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
                    UNIQUE(principal_id, canonical_work_id, idempotency_key)
                );
                CREATE TABLE IF NOT EXISTS upload_begin_intents (
                    intent_id TEXT PRIMARY KEY,
                    upload_id TEXT NOT NULL UNIQUE,
                    staging_parent TEXT NOT NULL, staging_leaf TEXT NOT NULL,
                    staging_device INTEGER, staging_inode INTEGER,
                    grant_id TEXT NOT NULL, principal_id TEXT NOT NULL,
                    session_id TEXT NOT NULL, canonical_work_id TEXT NOT NULL,
                    sandbox_work_id TEXT NOT NULL, mapping_id TEXT NOT NULL,
                    mapping_version TEXT NOT NULL, destination TEXT NOT NULL,
                    expires_at INTEGER NOT NULL, policy_version TEXT NOT NULL,
                    revocation_epoch INTEGER NOT NULL,
                    expected_bytes INTEGER NOT NULL CHECK(expected_bytes >= 0),
                    expected_sha256 TEXT NOT NULL CHECK(length(expected_sha256)=64),
                    chunk_size INTEGER NOT NULL CHECK(chunk_size > 0),
                    chunk_count INTEGER NOT NULL CHECK(chunk_count >= 0),
                    idempotency_key TEXT NOT NULL,
                    state TEXT NOT NULL CHECK(state IN ('PREPARED','SESSION_COMMITTED','ABORTED')),
                    created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
                    UNIQUE(principal_id, canonical_work_id, idempotency_key)
                );
                CREATE TABLE IF NOT EXISTS chunks (
                    upload_id TEXT NOT NULL REFERENCES sessions(upload_id),
                    chunk_index INTEGER NOT NULL CHECK(chunk_index >= 0),
                    byte_offset INTEGER NOT NULL CHECK(byte_offset >= 0),
                    byte_length INTEGER NOT NULL CHECK(byte_length >= 0),
                    sha256 TEXT NOT NULL CHECK(length(sha256)=64),
                    created_at INTEGER NOT NULL,
                    PRIMARY KEY(upload_id, chunk_index)
                );
                CREATE TABLE IF NOT EXISTS quota (
                    canonical_work_id TEXT PRIMARY KEY,
                    reserved_bytes INTEGER NOT NULL CHECK(reserved_bytes >= 0),
                    active_uploads INTEGER NOT NULL CHECK(active_uploads >= 0),
                    updated_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS audit (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event TEXT NOT NULL, object_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL, canonical_work_id TEXT NOT NULL,
                    destination TEXT, byte_count INTEGER,
                    digest TEXT, outcome TEXT NOT NULL, created_at INTEGER NOT NULL,
                    grant_id TEXT, session_id TEXT, mapping_id TEXT,
                    mapping_version TEXT, policy_version TEXT,
                    revocation_epoch INTEGER, expires_at INTEGER
                );
                CREATE INDEX IF NOT EXISTS ix_sessions_state ON sessions(state);
                CREATE INDEX IF NOT EXISTS ix_intents_state ON upload_begin_intents(state);
                CREATE INDEX IF NOT EXISTS ix_chunks_upload ON chunks(upload_id, chunk_index);
                CREATE TRIGGER IF NOT EXISTS audit_no_update
                BEFORE UPDATE ON audit BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS audit_no_delete
                BEFORE DELETE ON audit BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS audit_require_authority_v4
                BEFORE INSERT ON audit
                WHEN NEW.grant_id IS NULL OR NEW.grant_id='' OR
                     NEW.session_id IS NULL OR NEW.session_id='' OR
                     NEW.mapping_id IS NULL OR NEW.mapping_id='' OR
                     NEW.mapping_version IS NULL OR NEW.mapping_version='' OR
                     NEW.policy_version IS NULL OR NEW.policy_version='' OR
                     NEW.revocation_epoch IS NULL OR NEW.revocation_epoch < 0 OR
                     NEW.expires_at IS NULL OR NEW.expires_at < 0
                BEGIN SELECT RAISE(ABORT, 'audit authority tuple required'); END;
                COMMIT;
            """)
            if version == 3:
                conn.execute("BEGIN IMMEDIATE")
                audit_cols = {r[1] for r in conn.execute("PRAGMA table_info(audit)")}
                for name, sql_type in (
                    ("grant_id", "TEXT"), ("session_id", "TEXT"),
                    ("mapping_id", "TEXT"), ("mapping_version", "TEXT"),
                    ("policy_version", "TEXT"), ("revocation_epoch", "INTEGER"),
                    ("expires_at", "INTEGER"),
                ):
                    if name not in audit_cols:
                        conn.execute("ALTER TABLE audit ADD COLUMN " + name + " " + sql_type)
                conn.execute("""
                    CREATE TRIGGER IF NOT EXISTS audit_require_authority_v4
                    BEFORE INSERT ON audit
                    WHEN NEW.grant_id IS NULL OR NEW.grant_id='' OR
                         NEW.session_id IS NULL OR NEW.session_id='' OR
                         NEW.mapping_id IS NULL OR NEW.mapping_id='' OR
                         NEW.mapping_version IS NULL OR NEW.mapping_version='' OR
                         NEW.policy_version IS NULL OR NEW.policy_version='' OR
                         NEW.revocation_epoch IS NULL OR NEW.revocation_epoch < 0 OR
                         NEW.expires_at IS NULL OR NEW.expires_at < 0
                    BEGIN SELECT RAISE(ABORT, 'audit authority tuple required'); END
                """)
                conn.execute("PRAGMA user_version=4")
                conn.commit()
            elif version == 0:
                conn.execute("PRAGMA user_version=4")
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def _require_verified_authority(row, authority_context):
        try:
            # Re-validate even an already-constructed frozen object at the
            # mutation boundary so a short-lived Core response cannot expire
            # while waiting for the upload/SQLite lock.
            authority = VerifiedUploadAuthorityContext.from_core_result(
                authority_context
            ).as_dict()
        except VerifiedUploadAuthorityError as exc:
            raise LedgerV2Conflict("fresh verified Core authority context is invalid or expired") from exc
        expected = SQLiteUploadLedgerV2._authority_context(row)
        if authority != expected:
            raise LedgerV2Conflict("fresh Core authority context differs from locked ledger row")
        return authority

    @staticmethod
    def _authority_context(row):
        keys = ("grant_id", "session_id", "principal_id", "canonical_work_id",
                "mapping_id", "mapping_version", "policy_version",
                "revocation_epoch", "expires_at")
        context = {key: row[key] for key in keys}
        for key in ("grant_id", "session_id", "principal_id", "canonical_work_id",
                    "mapping_id", "mapping_version", "policy_version"):
            if not isinstance(context[key], str) or not context[key]:
                raise LedgerV2Conflict("incomplete audit authority context")
        for key in ("revocation_epoch", "expires_at"):
            value = context[key]
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise LedgerV2Conflict("invalid audit authority context")
        return context

    def _audit(self, conn, event, object_id, principal_id, work_id,
               destination=None, byte_count=None, digest=None, outcome="OK",
               *, authority_context):
        authority = dict(authority_context)
        required = ("grant_id", "session_id", "principal_id", "canonical_work_id",
                    "mapping_id", "mapping_version", "policy_version",
                    "revocation_epoch", "expires_at")
        if set(authority) != set(required):
            raise LedgerV2Error("invalid audit authority context shape")
        if authority["principal_id"] != principal_id or authority["canonical_work_id"] != work_id:
            raise LedgerV2Conflict("audit authority identity mismatch")
        for key in ("grant_id", "session_id", "principal_id", "canonical_work_id",
                    "mapping_id", "mapping_version", "policy_version"):
            if not isinstance(authority[key], str) or not authority[key]:
                raise LedgerV2Error("invalid audit authority context")
        for key in ("revocation_epoch", "expires_at"):
            value = authority[key]
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise LedgerV2Error("invalid audit authority context")
        conn.execute(
            """INSERT INTO audit(event,object_id,principal_id,canonical_work_id,
               destination,byte_count,digest,outcome,created_at,grant_id,session_id,
               mapping_id,mapping_version,policy_version,revocation_epoch,expires_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (event, object_id, principal_id, work_id, destination,
             byte_count, digest, outcome, self._now(), authority["grant_id"],
             authority["session_id"], authority["mapping_id"],
             authority["mapping_version"], authority["policy_version"],
             authority["revocation_epoch"], authority["expires_at"]),
        )

    def _quota_row(self, conn, work_id):
        row = conn.execute("SELECT * FROM quota WHERE canonical_work_id=?", (work_id,)).fetchone()
        if row is None:
            raise LedgerV2Conflict("quota reservation row missing")
        return row

    def _reserve_quota(self, conn, work_id, byte_count, max_bytes, max_active):
        max_bytes = self._positive_int(max_bytes, "max_reserved_bytes", allow_zero=True)
        max_active = self._positive_int(max_active, "max_active_uploads", allow_zero=True)
        if byte_count > max_bytes or max_active < 1:
            raise LedgerV2Conflict("quota limit exceeded")
        row = conn.execute("SELECT * FROM quota WHERE canonical_work_id=?", (work_id,)).fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO quota(canonical_work_id,reserved_bytes,active_uploads,updated_at) VALUES(?,?,?,?)",
                (work_id, byte_count, 1, self._now()),
            )
            return
        if row["reserved_bytes"] + byte_count > max_bytes or row["active_uploads"] + 1 > max_active:
            raise LedgerV2Conflict("quota limit exceeded")
        cur = conn.execute(
            """UPDATE quota SET reserved_bytes=reserved_bytes+?,
               active_uploads=active_uploads+1,updated_at=?
               WHERE canonical_work_id=? AND reserved_bytes=? AND active_uploads=?""",
            (byte_count, self._now(), work_id, row["reserved_bytes"], row["active_uploads"]),
        )
        if cur.rowcount != 1:
            raise LedgerV2Conflict("quota reservation row mismatch")

    def reserve_begin_intent(self, intent: dict, max_reserved_bytes: int, max_active_uploads: int, *, authority_context):
        if not isinstance(intent, dict):
            raise LedgerV2Error("intent must be an object")
        required = ("intent_id", "upload_id", "staging_parent", "staging_leaf",
                    "grant_id", "principal_id", "session_id",
                    "canonical_work_id", "sandbox_work_id", "mapping_id",
                    "mapping_version", "destination", "expires_at", "policy_version",
                    "revocation_epoch", "expected_bytes", "expected_sha256",
                    "chunk_size", "chunk_count", "idempotency_key")
        if any(k not in intent for k in required):
            raise LedgerV2Error("incomplete begin intent")
        for key in ("intent_id", "upload_id", "staging_parent", "staging_leaf"):
            if not isinstance(intent[key], str) or not intent[key]:
                raise LedgerV2Error("invalid durable BEGIN locator")
        if (len(intent["upload_id"]) > 128 or intent["staging_parent"] != ".upload-staging"
                or intent["staging_leaf"] != intent["upload_id"] + ".part"
                or "/" in intent["staging_leaf"] or "\\" in intent["staging_leaf"]):
            raise LedgerV2Error("invalid durable BEGIN locator")
        size = self._positive_int(intent["expected_bytes"], "expected_bytes", allow_zero=True)
        chunk_size = self._positive_int(intent["chunk_size"], "chunk_size")
        chunk_count = self._positive_int(intent["chunk_count"], "chunk_count", allow_zero=True)
        expected_count = 0 if size == 0 else (size + chunk_size - 1) // chunk_size
        if chunk_count != expected_count:
            raise LedgerV2Error("chunk geometry mismatch")
        self._sha(intent["expected_sha256"], "expected_sha256")
        authority = self._require_verified_authority(intent, authority_context)
        with self._transaction() as conn:
            existing = conn.execute(
                """SELECT * FROM upload_begin_intents WHERE principal_id=?
                   AND canonical_work_id=? AND idempotency_key=?""",
                (intent["principal_id"], intent["canonical_work_id"], intent["idempotency_key"]),
            ).fetchone()
            if existing:
                self._require_verified_authority(existing, authority_context)
                for key in required:
                    if existing[key] != intent[key]:
                        raise LedgerV2Conflict("begin idempotency binding changed")
                return dict(existing)
            self._reserve_quota(conn, intent["canonical_work_id"], size,
                                max_reserved_bytes, max_active_uploads)
            now = self._now()
            fields = required + ("state", "created_at", "updated_at")
            values = [intent[k] for k in required] + ["PREPARED", now, now]
            conn.execute(
                f"INSERT INTO upload_begin_intents({','.join(fields)}) VALUES({','.join('?' for _ in fields)})",
                values,
            )
            self._audit(conn, "BEGIN_INTENT_RESERVED", intent["intent_id"],
                        intent["principal_id"], intent["canonical_work_id"],
                        intent["destination"], size, intent["expected_sha256"],
                        authority_context=authority)
            return {"intent_id": intent["intent_id"], "state": "PREPARED"}

    def record_begin_staging_identity(self, intent_id: str, staging_identity: dict, *, authority_context):
        """Bind the created staging inode to its PREPARED intent before session commit."""
        if not isinstance(staging_identity, dict) or set(staging_identity) != {"device", "inode"}:
            raise LedgerV2Error("staging identity must contain device and inode")
        for key in ("device", "inode"):
            self._positive_int(staging_identity[key], key, allow_zero=True)
        wanted = (staging_identity["device"], staging_identity["inode"])
        with self._transaction() as conn:
            row = conn.execute("SELECT * FROM upload_begin_intents WHERE intent_id=?", (intent_id,)).fetchone()
            if row is None or row["state"] != "PREPARED":
                raise LedgerV2Conflict("begin intent is not PREPARED")
            authority = self._require_verified_authority(row, authority_context)
            existing = (row["staging_device"], row["staging_inode"])
            if existing == wanted:
                return {"intent_id": intent_id, "identity_recorded": True, "idempotent": True}
            if existing != (None, None):
                raise LedgerV2Conflict("begin staging identity already bound differently")
            cur = conn.execute(
                """UPDATE upload_begin_intents SET staging_device=?,staging_inode=?,updated_at=?
                   WHERE intent_id=? AND state='PREPARED'
                   AND staging_device IS NULL AND staging_inode IS NULL""",
                (wanted[0], wanted[1], self._now(), intent_id),
            )
            if cur.rowcount != 1:
                raise LedgerV2Conflict("begin staging identity row mismatch")
            self._audit(conn, "BEGIN_STAGING_IDENTITY_RECORDED", intent_id,
                        row["principal_id"], row["canonical_work_id"],
                        row["destination"], row["expected_bytes"], row["expected_sha256"],
                        authority_context=authority)
            return {"intent_id": intent_id, "identity_recorded": True, "idempotent": False}

    def commit_begin_intent(self, intent_id: str, session_row: dict, *, authority_context):
        if not isinstance(session_row, dict):
            raise LedgerV2Error("session row required")
        with self._transaction() as conn:
            intent = conn.execute("SELECT * FROM upload_begin_intents WHERE intent_id=?", (intent_id,)).fetchone()
            if intent is None or intent["state"] != "PREPARED":
                raise LedgerV2Conflict("begin intent is not PREPARED")
            authority = self._require_verified_authority(intent, authority_context)
            binding = ("grant_id","principal_id","session_id","canonical_work_id","sandbox_work_id",
                       "mapping_id","mapping_version","destination","expires_at","policy_version",
                       "revocation_epoch","expected_bytes","expected_sha256","chunk_size","chunk_count",
                       "idempotency_key")
            locator = ("upload_id", "staging_parent", "staging_leaf")
            if any(session_row.get(k) != intent[k] for k in binding + locator):
                raise LedgerV2Conflict("session does not match begin intent")
            if (intent["staging_device"] is None or intent["staging_inode"] is None
                    or session_row.get("staging_device") != intent["staging_device"]
                    or session_row.get("staging_inode") != intent["staging_inode"]):
                raise LedgerV2Conflict("staging identity was not durably recorded in begin intent")
            required_session = ("destination_parent", "destination_leaf",
                                "filesystem_backend_id","location_schema_version",
                                "location_migration_state","staging_device","staging_inode")
            if any(k not in session_row for k in required_session):
                raise LedgerV2Error("incomplete V2 session location")
            # The separately persisted parent/leaf pair is the path the
            # filesystem adapter will publish. Bind it to the exact
            # Core-authorized destination string; reject traversal and
            # alternate separators before the session becomes visible.
            parent = session_row["destination_parent"]
            leaf = session_row["destination_leaf"]
            if (not isinstance(parent, str) or not isinstance(leaf, str)
                    or not leaf or leaf in (".", "..") or "/" in leaf or "\\" in leaf
                    or "\\" in parent or parent.startswith("/")
                    or any(part in ("", ".", "..") for part in parent.split("/") if parent not in ("", "."))):
                raise LedgerV2Conflict("invalid destination parent/leaf locator")
            resolved_destination = leaf if parent in ("", ".") else f"{parent}/{leaf}"
            if resolved_destination != intent["destination"]:
                raise LedgerV2Conflict("session destination locator differs from authorized destination")
            now = self._now()
            fields = binding + locator + required_session + ("received_bytes","next_index","state","final_device",
                                                   "final_inode","completed_sha256","created_at","updated_at")
            vals = [session_row[k] for k in binding + locator] + [session_row[k] for k in required_session]
            vals += [0, 0, "UPLOADING", None, None, None, now, now]
            conn.execute(
                f"INSERT INTO sessions({','.join(fields)}) VALUES({','.join('?' for _ in fields)})",
                vals,
            )
            cur = conn.execute(
                """UPDATE upload_begin_intents SET state='SESSION_COMMITTED',updated_at=?
                   WHERE intent_id=? AND state='PREPARED'""", (now, intent_id)
            )
            if cur.rowcount != 1:
                raise LedgerV2Conflict("begin intent transition row mismatch")
            self._audit(conn, "BEGIN_SESSION_COMMITTED", session_row["upload_id"],
                        intent["principal_id"], intent["canonical_work_id"],
                        intent["destination"], intent["expected_bytes"], intent["expected_sha256"],
                        authority_context=authority)
            return {"upload_id": session_row["upload_id"], "state": "UPLOADING"}

    def abort_begin_intent(self, intent_id: str, outcome: str, *, authority_context):
        with self._transaction() as conn:
            row = conn.execute("SELECT * FROM upload_begin_intents WHERE intent_id=?", (intent_id,)).fetchone()
            if row is None or row["state"] != "PREPARED":
                raise LedgerV2Conflict("begin intent is not PREPARED")
            authority = self._require_verified_authority(row, authority_context)
            q = self._quota_row(conn, row["canonical_work_id"])
            cur = conn.execute(
                """UPDATE upload_begin_intents SET state='ABORTED',updated_at=?
                   WHERE intent_id=? AND state='PREPARED'""", (self._now(), intent_id)
            )
            if cur.rowcount != 1:
                raise LedgerV2Conflict("intent abort row mismatch")
            cur = conn.execute(
                """UPDATE quota SET reserved_bytes=reserved_bytes-?,active_uploads=active_uploads-?,updated_at=?
                   WHERE canonical_work_id=? AND reserved_bytes>=? AND active_uploads>=?""",
                (row["expected_bytes"], 1, self._now(), row["canonical_work_id"],
                 row["expected_bytes"], 1),
            )
            if cur.rowcount != 1:
                raise LedgerV2Conflict("intent quota release mismatch")
            self._audit(conn, "BEGIN_INTENT_ABORTED", intent_id, row["principal_id"],
                        row["canonical_work_id"], row["destination"], row["expected_bytes"],
                        row["expected_sha256"], outcome,
                        authority_context=authority)
            return {"intent_id": intent_id, "state": "ABORTED"}

    def accept_chunk(self, upload_id: str, index: int, offset: int, length: int, digest: str, *, authority_context):
        index = self._positive_int(index, "chunk index", allow_zero=True)
        offset = self._positive_int(offset, "chunk offset", allow_zero=True)
        # Every accepted chunk must make positive forward progress. Empty
        # uploads have chunk_count=0 and are finalized without CHUNK calls.
        length = self._positive_int(length, "chunk length")
        self._sha(digest)
        with self._transaction() as conn:
            row = conn.execute("SELECT * FROM sessions WHERE upload_id=?", (upload_id,)).fetchone()
            if row is None or row["state"] != "UPLOADING":
                raise LedgerV2Conflict("upload is not accepting chunks")
            authority = self._require_verified_authority(row, authority_context)
            if row["next_index"] >= row["chunk_count"]:
                raise LedgerV2Conflict("all declared chunks have already been accepted")
            expected_offset = row["next_index"] * row["chunk_size"]
            expected_length = min(row["chunk_size"], row["expected_bytes"] - expected_offset)
            if index != row["next_index"] or offset != expected_offset or length != expected_length:
                raise LedgerV2Conflict("chunk geometry or cursor mismatch")
            if row["received_bytes"] != expected_offset:
                raise LedgerV2Conflict("ledger byte cursor mismatch")
            conn.execute(
                """INSERT INTO chunks(upload_id,chunk_index,byte_offset,byte_length,sha256,created_at)
                   VALUES(?,?,?,?,?,?)""",
                (upload_id, index, offset, length, digest, self._now()),
            )
            cur = conn.execute(
                """UPDATE sessions SET received_bytes=received_bytes+?,next_index=next_index+1,updated_at=?
                   WHERE upload_id=? AND state='UPLOADING' AND next_index=? AND received_bytes=?""",
                (length, self._now(), upload_id, index, offset),
            )
            if cur.rowcount != 1:
                raise LedgerV2Conflict("chunk cursor update mismatch")
            self._audit(conn, "CHUNK_ACCEPTED", upload_id, row["principal_id"],
                        row["canonical_work_id"], row["destination"], length, digest,
                        authority_context=authority)
            return {"next_index": index + 1, "received_bytes": offset + length}

    def transition_nonterminal(self, upload_id: str, expected_state: str, new_state: str,
                               event: str, digest: str | None = None, *, authority_context):
        allowed = {("UPLOADING", "FINALIZING"), ("UPLOADING", "ABORTING")}
        if (expected_state, new_state) not in allowed:
            raise LedgerV2Error("unsupported nonterminal transition")
        if digest is not None:
            self._sha(digest)
        with self._transaction() as conn:
            row = conn.execute("SELECT * FROM sessions WHERE upload_id=?", (upload_id,)).fetchone()
            if row is None:
                raise LedgerV2Conflict("upload not found")
            authority = self._require_verified_authority(row, authority_context)
            cur = conn.execute(
                """UPDATE sessions SET state=?,updated_at=? WHERE upload_id=? AND state=?""",
                (new_state, self._now(), upload_id, expected_state),
            )
            if cur.rowcount != 1:
                raise LedgerV2Conflict("session transition row mismatch")
            self._audit(conn, event, upload_id, row["principal_id"], row["canonical_work_id"],
                        row["destination"], row["expected_bytes"], digest,
                        authority_context=authority)
            return {"upload_id": upload_id, "state": new_state}

    def _release_session_quota(self, conn, row):
        cur = conn.execute(
            """UPDATE quota SET reserved_bytes=reserved_bytes-?,active_uploads=active_uploads-?,updated_at=?
               WHERE canonical_work_id=? AND reserved_bytes>=? AND active_uploads>=?""",
            (row["expected_bytes"], 1, self._now(), row["canonical_work_id"],
             row["expected_bytes"], 1),
        )
        if cur.rowcount != 1:
            raise LedgerV2Conflict("session quota release mismatch")

    def record_published_identity(self, upload_id: str, final_identity: dict, digest: str, size: int, *, authority_context):
        """Durably bind the published filesystem identity while still FINALIZING."""
        self._sha(digest)
        size = self._positive_int(size, "published size", allow_zero=True)
        if not isinstance(final_identity, dict) or set(final_identity) != {"device", "inode"}:
            raise LedgerV2Error("published identity must contain device and inode")
        for key in ("device", "inode"):
            self._positive_int(final_identity[key], key, allow_zero=True)
        with self._transaction() as conn:
            row = conn.execute("SELECT * FROM sessions WHERE upload_id=?", (upload_id,)).fetchone()
            if row is None or row["state"] != "FINALIZING":
                raise LedgerV2Conflict("upload is not FINALIZING")
            authority = self._require_verified_authority(row, authority_context)
            if size != row["expected_bytes"] or digest != row["expected_sha256"]:
                raise LedgerV2Conflict("published receipt does not match declaration")
            existing = (row["final_device"], row["final_inode"])
            wanted = (final_identity["device"], final_identity["inode"])
            staging = (row["staging_device"], row["staging_inode"])
            if wanted != staging:
                raise LedgerV2Conflict("published identity differs from authorized staging inode")
            if existing == wanted:
                return {"upload_id": upload_id, "identity_recorded": True, "idempotent": True}
            if existing != (None, None):
                raise LedgerV2Conflict("published identity already bound differently")
            cur = conn.execute(
                """UPDATE sessions SET final_device=?,final_inode=?,updated_at=?
                   WHERE upload_id=? AND state='FINALIZING'
                   AND final_device IS NULL AND final_inode IS NULL""",
                (wanted[0], wanted[1], self._now(), upload_id),
            )
            if cur.rowcount != 1:
                raise LedgerV2Conflict("published identity row mismatch")
            self._audit(conn, "UPLOAD_PUBLISHED_IDENTITY_RECORDED", upload_id,
                        row["principal_id"], row["canonical_work_id"],
                        row["destination"], size, digest,
                        authority_context=authority)
            return {"upload_id": upload_id, "identity_recorded": True, "idempotent": False}

    def complete_upload(self, upload_id: str, final_identity: dict, digest: str, size: int, outcome: str = "OK", *, authority_context):
        self._sha(digest)
        size = self._positive_int(size, "completed size", allow_zero=True)
        if not isinstance(final_identity, dict) or set(final_identity) != {"device", "inode"}:
            raise LedgerV2Error("final identity must contain device and inode")
        for k in ("device", "inode"):
            self._positive_int(final_identity[k], k, allow_zero=True)
        with self._transaction() as conn:
            row = conn.execute("SELECT * FROM sessions WHERE upload_id=?", (upload_id,)).fetchone()
            if row is None or row["state"] != "FINALIZING":
                raise LedgerV2Conflict("upload is not FINALIZING")
            authority = self._require_verified_authority(row, authority_context)
            if size != row["expected_bytes"] or digest != row["expected_sha256"]:
                raise LedgerV2Conflict("completed receipt does not match declaration")
            if (row["final_device"], row["final_inode"]) != (final_identity["device"], final_identity["inode"]):
                raise LedgerV2Conflict("completed identity was not durably recorded before cleanup")
            if (row["final_device"], row["final_inode"]) != (row["staging_device"], row["staging_inode"]):
                raise LedgerV2Conflict("completed identity differs from authorized staging inode")
            cur = conn.execute(
                """UPDATE sessions SET state='COMPLETED',final_device=?,final_inode=?,
                   completed_sha256=?,updated_at=? WHERE upload_id=? AND state='FINALIZING'""",
                (final_identity["device"], final_identity["inode"], digest, self._now(), upload_id),
            )
            if cur.rowcount != 1:
                raise LedgerV2Conflict("complete session row mismatch")
            self._release_session_quota(conn, row)
            self._audit(conn, "UPLOAD_COMPLETED", upload_id, row["principal_id"],
                        row["canonical_work_id"], row["destination"], size, digest, outcome,
                        authority_context=authority)
            return {"upload_id": upload_id, "state": "COMPLETED"}

    def abort_upload(self, upload_id: str, outcome: str = "OK", *, authority_context):
        with self._transaction() as conn:
            row = conn.execute("SELECT * FROM sessions WHERE upload_id=?", (upload_id,)).fetchone()
            if row is None or row["state"] != "ABORTING":
                raise LedgerV2Conflict("upload is not ABORTING")
            authority = self._require_verified_authority(row, authority_context)
            cur = conn.execute(
                "UPDATE sessions SET state='ABORTED',updated_at=? WHERE upload_id=? AND state='ABORTING'",
                (self._now(), upload_id),
            )
            if cur.rowcount != 1:
                raise LedgerV2Conflict("abort session row mismatch")
            self._release_session_quota(conn, row)
            self._audit(conn, "UPLOAD_ABORTED", upload_id, row["principal_id"],
                        row["canonical_work_id"], row["destination"], row["expected_bytes"],
                        row["expected_sha256"], outcome,
                        authority_context=authority)
            return {"upload_id": upload_id, "state": "ABORTED"}

    def reconcile_quota(self):
        """Compare aggregate expected quota; never silently rebuild or repair."""
        with self._transaction() as conn:
            expected = {}
            for row in conn.execute(
                "SELECT canonical_work_id,expected_bytes FROM sessions WHERE state IN ('UPLOADING','FINALIZING','ABORTING')"
            ):
                b = expected.setdefault(row["canonical_work_id"], [0, 0])
                b[0] += row["expected_bytes"]
                b[1] += 1
            for row in conn.execute(
                "SELECT canonical_work_id,expected_bytes FROM upload_begin_intents WHERE state='PREPARED'"
            ):
                b = expected.setdefault(row["canonical_work_id"], [0, 0])
                b[0] += row["expected_bytes"]
                b[1] += 1
            actual = {
                row["canonical_work_id"]: [row["reserved_bytes"], row["active_uploads"]]
                for row in conn.execute("SELECT * FROM quota")
            }
            for work_id in actual:
                expected.setdefault(work_id, [0, 0])
            if expected != actual:
                raise LedgerV2Conflict("quota reconciliation mismatch")
            return {"status": "CONSISTENT", "work_count": len(expected)}

    def get_intent(self, intent_id: str):
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM upload_begin_intents WHERE intent_id=?", (intent_id,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get(self, upload_id: str):
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM sessions WHERE upload_id=?", (upload_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def by_key(self, principal_id: str, canonical_work_id: str, idempotency_key: str):
        conn = self._connect()
        try:
            row = conn.execute(
                """SELECT * FROM sessions WHERE principal_id=? AND canonical_work_id=? AND idempotency_key=?""",
                (principal_id, canonical_work_id, idempotency_key),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_intent_by_key(self, principal_id: str, canonical_work_id: str, idempotency_key: str):
        conn = self._connect()
        try:
            row = conn.execute(
                """SELECT * FROM upload_begin_intents WHERE principal_id=? AND canonical_work_id=? AND idempotency_key=?""",
                (principal_id, canonical_work_id, idempotency_key),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def intents(self, state: str | None = None):
        conn = self._connect()
        try:
            if state is None:
                rows = conn.execute("SELECT * FROM upload_begin_intents ORDER BY created_at,intent_id")
            else:
                if state not in ("PREPARED", "SESSION_COMMITTED", "ABORTED"):
                    raise LedgerV2Error("invalid intent state")
                rows = conn.execute(
                    "SELECT * FROM upload_begin_intents WHERE state=? ORDER BY created_at,intent_id",
                    (state,),
                )
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def sessions(self):
        conn = self._connect()
        try:
            return [dict(r) for r in conn.execute("SELECT * FROM sessions ORDER BY created_at,upload_id")]
        finally:
            conn.close()

    def chunks(self, upload_id: str):
        conn = self._connect()
        try:
            return [dict(r) for r in conn.execute(
                "SELECT * FROM chunks WHERE upload_id=? ORDER BY chunk_index", (upload_id,)
            )]
        finally:
            conn.close()

    def get_chunk(self, upload_id: str, index: int):
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM chunks WHERE upload_id=? AND chunk_index=?", (upload_id, index)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def audit_rows(self, object_id: str | None = None):
        conn = self._connect()
        try:
            if object_id is None:
                rows = conn.execute("SELECT * FROM audit ORDER BY sequence")
            else:
                rows = conn.execute("SELECT * FROM audit WHERE object_id=? ORDER BY sequence", (object_id,))
            return [dict(r) for r in rows]
        finally:
            conn.close()
