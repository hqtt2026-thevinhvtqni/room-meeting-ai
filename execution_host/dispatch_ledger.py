from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from contextlib import closing
from pathlib import Path
from typing import Any


class LedgerConflict(RuntimeError):
    """An execution key was reused with a different request."""


class DurableDispatchLedger:
    """SQLite-backed, fail-closed single-dispatch ledger.

    A claim is committed with synchronous=FULL before control is returned to
    the caller. A process crash after that point is deliberately ambiguous:
    the same key is never dispatched again. This provides at-most-one
    handoff attempt, not exactly-once execution.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        with closing(self._connect()) as db:
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS dispatch_ledger (
                    grant_id TEXT NOT NULL,
                    execution_id TEXT NOT NULL,
                    work_id TEXT NOT NULL,
                    request_sha256 TEXT NOT NULL,
                    state TEXT NOT NULL,
                    result_json TEXT,
                    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                    PRIMARY KEY (grant_id, execution_id)
                )
                """
            )

    def _connect(self):
        db = sqlite3.connect(str(self.path), timeout=10, isolation_level=None)
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA foreign_keys=ON")
        return db

    @staticmethod
    def fingerprint(work_id: str, request: dict[str, Any]) -> str:
        canonical = json.dumps(
            {"work_id": work_id, "execution_request": request},
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    def claim(
        self,
        *,
        grant_id: str,
        execution_id: str,
        work_id: str,
        request: dict[str, Any],
    ) -> dict[str, Any]:
        digest = self.fingerprint(work_id, request)
        with self._lock, closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                """SELECT work_id, request_sha256, state, result_json
                   FROM dispatch_ledger WHERE grant_id=? AND execution_id=?""",
                (grant_id, execution_id),
            ).fetchone()
            if row is not None:
                db.execute("COMMIT")
                old_work, old_digest, state, result_json = row
                if old_work != work_id or old_digest != digest:
                    raise LedgerConflict("execution_key_reused_with_different_request")
                if state == "COMPLETED" and result_json:
                    return {"decision": "REPLAY", "result": json.loads(result_json)}
                return {"decision": "IN_DOUBT", "state": state}
            db.execute(
                """INSERT INTO dispatch_ledger
                   (grant_id, execution_id, work_id, request_sha256, state)
                   VALUES (?, ?, ?, ?, 'DISPATCH_COMMITTED')""",
                (grant_id, execution_id, work_id, digest),
            )
            db.execute("COMMIT")
        return {"decision": "CLAIMED", "request_sha256": digest}

    def complete(self, *, grant_id: str, execution_id: str, result: dict[str, Any]) -> None:
        encoded = json.dumps(result, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        with self._lock, closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            cur = db.execute(
                """UPDATE dispatch_ledger SET state='COMPLETED', result_json=?,
                   updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now')
                   WHERE grant_id=? AND execution_id=? AND state='DISPATCH_COMMITTED'""",
                (encoded, grant_id, execution_id),
            )
            if cur.rowcount != 1:
                db.execute("ROLLBACK")
                raise RuntimeError("dispatch_ledger_completion_transition_rejected")
            db.execute("COMMIT")

    def mark_unknown(self, *, grant_id: str, execution_id: str) -> None:
        with self._lock, closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                """UPDATE dispatch_ledger SET state='UNKNOWN_OUTCOME',
                   updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now')
                   WHERE grant_id=? AND execution_id=? AND state='DISPATCH_COMMITTED'""",
                (grant_id, execution_id),
            )
            db.execute("COMMIT")
