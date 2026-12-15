"""Isolated transactional single-use FINALIZE permit store for Work 28.

This is a persistence primitive only. It does not authenticate principals, issue
Core grants, authorize upload operations, access files, or register MCP tools.
The caller must obtain binding data from a trusted Core-side authorization path.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator


class FinalizePermitError(RuntimeError):
    pass


class FinalizePermitConflict(FinalizePermitError):
    pass


@dataclass(frozen=True)
class FinalizePermitBinding:
    grant_id: str
    principal_id: str
    canonical_work_id: str
    upload_id: str
    destination: str
    mapping_id: str
    mapping_version: str
    policy_version: str
    revocation_epoch: int
    byte_count: int
    sha256: str


class SQLiteFinalizePermitStoreV1:
    """SQLite-backed atomic ISSUED -> CONSUMED permit state machine."""

    SCHEMA_VERSION = 1

    def __init__(self, database_path: str, *, busy_timeout_ms: int = 5000):
        if not isinstance(database_path, str) or not database_path:
            raise FinalizePermitError("database path required")
        if isinstance(busy_timeout_ms, bool) or not isinstance(busy_timeout_ms, int) or busy_timeout_ms < 1:
            raise FinalizePermitError("invalid busy timeout")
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
    def _validate_binding(binding: FinalizePermitBinding) -> None:
        if not isinstance(binding, FinalizePermitBinding):
            raise FinalizePermitError("trusted finalize binding required")
        string_fields = (
            binding.grant_id, binding.principal_id, binding.canonical_work_id,
            binding.upload_id, binding.destination, binding.mapping_id,
            binding.mapping_version, binding.policy_version,
        )
        if any(not isinstance(value, str) or not value or len(value) > 2048 for value in string_fields):
            raise FinalizePermitError("invalid finalize binding")
        if isinstance(binding.revocation_epoch, bool) or not isinstance(binding.revocation_epoch, int) or binding.revocation_epoch < 0:
            raise FinalizePermitError("invalid revocation epoch")
        if isinstance(binding.byte_count, bool) or not isinstance(binding.byte_count, int) or binding.byte_count < 0:
            raise FinalizePermitError("invalid byte count")
        if not isinstance(binding.sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", binding.sha256):
            raise FinalizePermitError("invalid SHA-256")

    @staticmethod
    def _current_time(now: int | None) -> int:
        current = int(time.time()) if now is None else now
        if isinstance(current, bool) or not isinstance(current, int) or current < 0:
            raise FinalizePermitError("invalid current time")
        return current

    @staticmethod
    def _token_hash(token: str) -> str:
        if not isinstance(token, str) or len(token) < 32 or len(token) > 512:
            raise FinalizePermitError("invalid permit token")
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def initialize_schema(self) -> None:
        conn = self._connect()
        try:
            conn.execute("PRAGMA journal_mode=WAL")
            version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            tables = {
                str(row[0]) for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                )
            }
            expected = {"finalize_permits", "finalize_permit_audit"}
            if version not in (0, self.SCHEMA_VERSION):
                raise FinalizePermitConflict("unsupported permit schema version")
            if tables and (not expected.issubset(tables) or version != self.SCHEMA_VERSION):
                raise FinalizePermitConflict("incompatible non-empty permit database")
            if tables:
                required_columns = {
                    "finalize_permits": {
                        "permit_id", "grant_id", "principal_id", "canonical_work_id",
                        "upload_id", "destination", "mapping_id", "mapping_version",
                        "policy_version", "revocation_epoch", "byte_count", "sha256",
                        "token_sha256", "expires_at", "state", "issued_at", "consumed_at",
                    },
                    "finalize_permit_audit": {
                        "sequence", "permit_id", "event", "outcome", "occurred_at",
                    },
                }
                for table, required in required_columns.items():
                    actual = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
                    if not required.issubset(actual):
                        raise FinalizePermitConflict("incompatible permit table schema: " + table)
                unique_bindings = set()
                for index in conn.execute("PRAGMA index_list(finalize_permits)"):
                    if int(index["unique"]) != 1:
                        continue
                    columns = tuple(
                        row["name"] for row in conn.execute(
                            "PRAGMA index_info(" + repr(index["name"]) + ")"
                        )
                    )
                    unique_bindings.add(columns)
                if ("grant_id", "upload_id") not in unique_bindings:
                    raise FinalizePermitConflict("permit grant/upload uniqueness constraint is missing")
                trigger_sql = {
                    row["name"]: " ".join((row["sql"] or "").upper().split())
                    for row in conn.execute(
                        "SELECT name,sql FROM sqlite_master WHERE type='trigger'"
                    )
                }
                required_triggers = {
                    "finalize_permit_audit_no_update": (
                        "BEFORE UPDATE ON FINALIZE_PERMIT_AUDIT",
                        "RAISE(ABORT",
                    ),
                    "finalize_permit_audit_no_delete": (
                        "BEFORE DELETE ON FINALIZE_PERMIT_AUDIT",
                        "RAISE(ABORT",
                    ),
                }
                for name, fragments in required_triggers.items():
                    sql = trigger_sql.get(name, "")
                    if not sql or any(fragment not in sql for fragment in fragments):
                        raise FinalizePermitConflict("permit audit immutability trigger is invalid: " + name)
            if not tables:
                conn.executescript("""
                    BEGIN IMMEDIATE;
                    CREATE TABLE finalize_permits (
                        permit_id TEXT PRIMARY KEY,
                        grant_id TEXT NOT NULL,
                        principal_id TEXT NOT NULL,
                        canonical_work_id TEXT NOT NULL,
                        upload_id TEXT NOT NULL,
                        destination TEXT NOT NULL,
                        mapping_id TEXT NOT NULL,
                        mapping_version TEXT NOT NULL,
                        policy_version TEXT NOT NULL,
                        revocation_epoch INTEGER NOT NULL CHECK(revocation_epoch >= 0),
                        byte_count INTEGER NOT NULL CHECK(byte_count >= 0),
                        sha256 TEXT NOT NULL CHECK(length(sha256)=64),
                        token_sha256 TEXT NOT NULL CHECK(length(token_sha256)=64),
                        expires_at INTEGER NOT NULL,
                        state TEXT NOT NULL CHECK(state IN ('ISSUED','CONSUMED')),
                        issued_at INTEGER NOT NULL,
                        consumed_at INTEGER,
                        UNIQUE(grant_id, upload_id)
                    );
                    CREATE TABLE finalize_permit_audit (
                        sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                        permit_id TEXT NOT NULL,
                        event TEXT NOT NULL CHECK(event IN ('ISSUED','CONSUMED')),
                        outcome TEXT NOT NULL CHECK(outcome='SUCCESS'),
                        occurred_at INTEGER NOT NULL
                    );
                    CREATE TRIGGER finalize_permit_audit_no_update
                    BEFORE UPDATE ON finalize_permit_audit
                    BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
                    CREATE TRIGGER finalize_permit_audit_no_delete
                    BEFORE DELETE ON finalize_permit_audit
                    BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
                    PRAGMA user_version=1;
                    COMMIT;
                """)
        finally:
            conn.close()

    def issue(
        self, *, permit_id: str, binding: FinalizePermitBinding,
        token: str, expires_at: int, now: int | None = None,
    ) -> dict:
        self._validate_binding(binding)
        token_digest = self._token_hash(token)
        if not isinstance(permit_id, str) or not permit_id or len(permit_id) > 256:
            raise FinalizePermitError("invalid permit id")
        current = self._current_time(now)
        if isinstance(expires_at, bool) or not isinstance(expires_at, int) or expires_at <= current:
            raise FinalizePermitError("permit expiry must be in the future")
        with self._transaction() as conn:
            try:
                conn.execute(
                    """INSERT INTO finalize_permits(
                        permit_id,grant_id,principal_id,canonical_work_id,upload_id,
                        destination,mapping_id,mapping_version,policy_version,
                        revocation_epoch,byte_count,sha256,token_sha256,expires_at,
                        state,issued_at,consumed_at
                    ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,'ISSUED',?,NULL)""",
                    (
                        permit_id, binding.grant_id, binding.principal_id,
                        binding.canonical_work_id, binding.upload_id, binding.destination,
                        binding.mapping_id, binding.mapping_version, binding.policy_version,
                        binding.revocation_epoch, binding.byte_count, binding.sha256,
                        token_digest, expires_at, current,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise FinalizePermitConflict("permit or grant/upload binding already exists") from exc
            conn.execute(
                "INSERT INTO finalize_permit_audit(permit_id,event,outcome,occurred_at) VALUES(?,?,?,?)",
                (permit_id, "ISSUED", "SUCCESS", current),
            )
        return {"permit_id": permit_id, "state": "ISSUED", "expires_at": expires_at}

    def consume(
        self, *, permit_id: str, binding: FinalizePermitBinding,
        token: str, now: int | None = None,
    ) -> dict:
        self._validate_binding(binding)
        supplied_digest = self._token_hash(token)
        current = self._current_time(now)
        with self._transaction() as conn:
            row = conn.execute(
                "SELECT * FROM finalize_permits WHERE permit_id=?", (permit_id,)
            ).fetchone()
            if row is None:
                raise FinalizePermitError("finalize permit unavailable")
            expected = (
                row["grant_id"], row["principal_id"], row["canonical_work_id"],
                row["upload_id"], row["destination"], row["mapping_id"],
                row["mapping_version"], row["policy_version"], row["revocation_epoch"],
                row["byte_count"], row["sha256"],
            )
            actual = (
                binding.grant_id, binding.principal_id, binding.canonical_work_id,
                binding.upload_id, binding.destination, binding.mapping_id,
                binding.mapping_version, binding.policy_version, binding.revocation_epoch,
                binding.byte_count, binding.sha256,
            )
            if actual != expected or not hmac.compare_digest(row["token_sha256"], supplied_digest):
                raise FinalizePermitError("finalize permit binding mismatch")
            if row["state"] != "ISSUED":
                raise FinalizePermitConflict("finalize permit already consumed")
            if current >= row["expires_at"]:
                raise FinalizePermitError("finalize permit expired")
            changed = conn.execute(
                """UPDATE finalize_permits SET state='CONSUMED',consumed_at=?
                   WHERE permit_id=? AND state='ISSUED' AND expires_at>?""",
                (current, permit_id, current),
            ).rowcount
            if changed != 1:
                raise FinalizePermitConflict("finalize permit was concurrently consumed or expired")
            conn.execute(
                "INSERT INTO finalize_permit_audit(permit_id,event,outcome,occurred_at) VALUES(?,?,?,?)",
                (permit_id, "CONSUMED", "SUCCESS", current),
            )
        return {"permit_id": permit_id, "state": "CONSUMED", "consumed_at": current}

    def read_state(self, permit_id: str) -> str | None:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT state FROM finalize_permits WHERE permit_id=?", (permit_id,)
            ).fetchone()
            return None if row is None else str(row["state"])
        finally:
            conn.close()

    def audit_events(self, permit_id: str) -> list[dict]:
        conn = self._connect()
        try:
            rows = conn.execute(
                """SELECT event,outcome,occurred_at FROM finalize_permit_audit
                   WHERE permit_id=? ORDER BY sequence""",
                (permit_id,),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()
