from __future__ import annotations

import hashlib
import hmac
import json
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class ExecutionAuthorityStoreError(RuntimeError):
    pass


class ExecutionClaimConflict(RuntimeError):
    pass


class ExecutionClaimReplay(RuntimeError):
    pass


def _canonical(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


class SQLiteExecutionAuthorityStore:
    """Single SQLite transaction domain for authority events and one-time claims.

    Grant revocation and execution claim both use BEGIN IMMEDIATE against the
    same database. The transaction commit is the claim/revoke linearization
    point. A crash after commit but before HTTP response is resolved by
    reading the existing claim; it MUST NOT trigger a second dispatch.
    """

    def __init__(self, path: str | Path, *, busy_timeout_ms: int = 5000) -> None:
        self.path = Path(path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.busy_timeout_ms = busy_timeout_ms
        with closing(self._connect()) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS authority_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    event_type TEXT NOT NULL,
                    event_json TEXT NOT NULL,
                    previous_sha256 TEXT NOT NULL,
                    record_sha256 TEXT NOT NULL UNIQUE
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS execution_claims (
                    grant_id TEXT NOT NULL,
                    execution_id TEXT NOT NULL,
                    nonce TEXT NOT NULL UNIQUE,
                    request_sha256 TEXT NOT NULL,
                    claim_ref TEXT NOT NULL UNIQUE,
                    state TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (grant_id, execution_id)
                )
            """)

    def _connect(self):
        db = sqlite3.connect(str(self.path), timeout=self.busy_timeout_ms / 1000, isolation_level=None)
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute(f"PRAGMA busy_timeout={int(self.busy_timeout_ms)}")
        return db

    def _read_events(self, db) -> list[dict[str, Any]]:
        rows = db.execute(
            "SELECT event_json, previous_sha256, record_sha256 FROM authority_events ORDER BY sequence"
        ).fetchall()
        events: list[dict[str, Any]] = []
        previous = "0" * 64
        for raw, stored_previous, stored_digest in rows:
            try:
                record = json.loads(raw)
            except (TypeError, json.JSONDecodeError) as exc:
                raise ExecutionAuthorityStoreError("execution_store_chain_invalid") from exc
            supplied = record.pop("record_sha256", None)
            calculated = hashlib.sha256(_canonical(record)).hexdigest()
            if (
                stored_previous != previous
                or record.get("previous_sha256") != previous
                or supplied != stored_digest
                or not isinstance(supplied, str)
                or not hmac.compare_digest(supplied, calculated)
            ):
                raise ExecutionAuthorityStoreError("execution_store_chain_invalid")
            record["record_sha256"] = supplied
            events.append(record)
            previous = supplied
        return events

    def read_events(self) -> list[dict[str, Any]]:
        with closing(self._connect()) as db:
            return self._read_events(db)

    def _append_tx(self, db, event_type: str, payload: dict[str, Any], events: list[dict[str, Any]]) -> dict[str, Any]:
        previous = events[-1]["record_sha256"] if events else "0" * 64
        event = {
            "event_id": str(uuid.uuid4()),
            "event_type": event_type,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "previous_sha256": previous,
            **payload,
        }
        digest = hashlib.sha256(_canonical(event)).hexdigest()
        record = {**event, "record_sha256": digest}
        db.execute(
            "INSERT INTO authority_events(event_id,event_type,event_json,previous_sha256,record_sha256) VALUES(?,?,?,?,?)",
            (record["event_id"], event_type, _canonical(record).decode("utf-8"), previous, digest),
        )
        events.append(record)
        return record

    def append(self, event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                events = self._read_events(db)
                record = self._append_tx(db, event_type, payload, events)
                db.execute("COMMIT")
                return record
            except Exception:
                db.execute("ROLLBACK")
                raise

    def append_guarded(self, event_type: str, payload: dict[str, Any], guard) -> dict[str, Any]:
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                events = self._read_events(db)
                guard(events, payload)
                record = self._append_tx(db, event_type, payload, events)
                db.execute("COMMIT")
                return record
            except Exception:
                db.execute("ROLLBACK")
                raise

    def claim_execution(
        self, *, grant_id: str, grant_token_sha256: str, work_id: str,
        purpose: str, operation: str, policy_revision: str, source_sha256: str,
        execution_id: str, nonce: str, request_sha256: str,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                events = self._read_events(db)
                matching = [e for e in events if e.get("grant_id") == grant_id]
                issued = next((e for e in matching if e.get("event_type") == "GRANT_ISSUED"), None)
                if issued is None:
                    raise KeyError("unknown_grant")
                if any(e.get("event_type") == "GRANT_REVOKED" for e in matching):
                    raise PermissionError("execution_grant_revoked")
                if now >= datetime.fromisoformat(issued["expires_at"]):
                    raise PermissionError("execution_grant_expired")
                if not hmac.compare_digest(grant_token_sha256, issued.get("token_sha256", "")):
                    raise PermissionError("execution_grant_invalid")
                expected = {
                    "work_id": work_id,
                    "purpose": purpose,
                    "operation": operation,
                    "policy_revision": policy_revision,
                    "source_sha256": source_sha256,
                }
                for key, value in expected.items():
                    if not isinstance(value, str) or not hmac.compare_digest(str(issued.get(key, "")), value):
                        raise PermissionError("execution_claim_binding_mismatch")
                if operation not in issued.get("allowed_operations", []):
                    raise PermissionError("execution_operation_not_allowed")
                existing = db.execute(
                    "SELECT nonce,request_sha256,claim_ref,state FROM execution_claims WHERE grant_id=? AND execution_id=?",
                    (grant_id, execution_id),
                ).fetchone()
                if existing:
                    old_nonce, old_hash, claim_ref, state = existing
                    if old_nonce != nonce or old_hash != request_sha256:
                        raise ExecutionClaimConflict("execution_claim_payload_conflict")
                    db.execute("COMMIT")
                    return {"decision": "ALREADY_CLAIMED", "claim_ref": claim_ref, "state": state}
                nonce_row = db.execute(
                    "SELECT grant_id,execution_id FROM execution_claims WHERE nonce=?", (nonce,)
                ).fetchone()
                if nonce_row:
                    raise ExecutionClaimReplay("execution_claim_nonce_replayed")
                claim_ref = "CLAIM-" + uuid.uuid4().hex
                created_at = now.isoformat()
                db.execute(
                    """INSERT INTO execution_claims
                       (grant_id,execution_id,nonce,request_sha256,claim_ref,state,created_at)
                       VALUES(?,?,?,?,?,'DISPATCH_COMMITTED',?)""",
                    (grant_id, execution_id, nonce, request_sha256, claim_ref, created_at),
                )
                self._append_tx(db, "EXECUTION_CLAIMED", {
                    "claim_ref": claim_ref, "grant_id": grant_id, "work_id": work_id,
                    "identity": issued["identity"], "purpose": purpose, "operation": operation,
                    "policy_revision": policy_revision, "source_sha256": source_sha256,
                    "execution_id": execution_id, "nonce": nonce,
                    "request_sha256": request_sha256, "state": "DISPATCH_COMMITTED",
                }, events)
                db.execute("COMMIT")
                return {"decision": "CLAIMED_NEW", "claim_ref": claim_ref, "state": "DISPATCH_COMMITTED"}
            except Exception:
                db.execute("ROLLBACK")
                raise

    def get_claim(self, grant_id: str, execution_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as db:
            row = db.execute(
                """SELECT nonce,request_sha256,claim_ref,state,created_at
                   FROM execution_claims WHERE grant_id=? AND execution_id=?""",
                (grant_id, execution_id),
            ).fetchone()
        if row is None:
            return None
        return {
            "grant_id": grant_id, "execution_id": execution_id, "nonce": row[0],
            "request_sha256": row[1], "claim_ref": row[2], "state": row[3], "created_at": row[4],
        }
