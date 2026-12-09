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
                    completed_at TEXT,
                    result_sha256 TEXT,
                    exit_status TEXT,
                    completion_manifest_json TEXT,
                    PRIMARY KEY (grant_id, execution_id)
                )
            """)
            columns = {row[1] for row in db.execute("PRAGMA table_info(execution_claims)")}
            for column, declaration in (
                ("completed_at", "TEXT"),
                ("result_sha256", "TEXT"),
                ("exit_status", "TEXT"),
                ("completion_manifest_json", "TEXT"),
            ):
                if column not in columns:
                    db.execute(f"ALTER TABLE execution_claims ADD COLUMN {column} {declaration}")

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
                if any(e.get("event_type") == "GRANT_REVOKED" for e in matching):
                    raise PermissionError("execution_grant_revoked")
                if now >= datetime.fromisoformat(issued["expires_at"]):
                    raise PermissionError("execution_grant_expired")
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

    def complete_execution_claim(
        self, *, grant_id: str, grant_token_sha256: str, work_id: str,
        execution_id: str, claim_ref: str, request_sha256: str,
        source_sha256: str, policy_revision: str, result_sha256: str,
        exit_status: str, output_refs: list[str], evidence_refs: list[str],
        handoff_ids: list[str],
    ) -> dict[str, Any]:
        """Durably close an already-authorized claim; idempotent, no re-dispatch.

        Completion is allowed after grant expiry/revocation because the atomic
        claim was committed while the grant was active. Revocation blocks new
        claims, not recording the outcome of an already committed dispatch.
        """
        now = datetime.now(timezone.utc).isoformat()
        for field, value in (
            ("request_sha256", request_sha256),
            ("source_sha256", source_sha256),
            ("policy_revision", policy_revision),
            ("result_sha256", result_sha256),
        ):
            if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
                raise ValueError("invalid_" + field)
        if exit_status not in {"PASS", "FAILED", "BLOCKED", "TIMEOUT", "DENIED", "CANCELLED"}:
            raise ValueError("invalid_exit_status")
        for name, values in (
            ("output_refs", output_refs), ("evidence_refs", evidence_refs),
            ("handoff_ids", handoff_ids),
        ):
            if not isinstance(values, list) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError("invalid_" + name)
        result_manifest = {
            "schema_version": 1,
            "work_id": work_id,
            "grant_id": grant_id,
            "execution_id": execution_id,
            "claim_ref": claim_ref,
            "request_sha256": request_sha256,
            "source_sha256": source_sha256,
            "policy_revision": policy_revision,
            "exit_status": exit_status,
            "output_refs": list(output_refs),
            "evidence_refs": list(evidence_refs),
            "handoff_ids": list(handoff_ids),
        }
        manifest_bytes = _canonical(result_manifest)
        manifest_json = manifest_bytes.decode("utf-8")
        calculated_result_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
        if not hmac.compare_digest(calculated_result_sha256, result_sha256):
            raise ValueError("result_sha256_mismatch")

        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                events = self._read_events(db)
                issued = next(
                    (e for e in events if e.get("event_type") == "GRANT_ISSUED" and e.get("grant_id") == grant_id),
                    None,
                )
                if issued is None:
                    raise KeyError("unknown_grant")
                if not hmac.compare_digest(grant_token_sha256, issued.get("token_sha256", "")):
                    raise PermissionError("execution_grant_invalid")
                if (
                    issued.get("work_id") != work_id
                    or issued.get("source_sha256") != source_sha256
                    or issued.get("policy_revision") != policy_revision
                ):
                    raise PermissionError("execution_claim_binding_mismatch")
                row = db.execute(
                    """SELECT nonce,request_sha256,claim_ref,state,result_sha256,exit_status,
                              completion_manifest_json
                       FROM execution_claims WHERE grant_id=? AND execution_id=?""",
                    (grant_id, execution_id),
                ).fetchone()
                if row is None:
                    raise KeyError("execution_claim_not_found")
                nonce, old_hash, old_claim_ref, state, old_result, old_exit, old_manifest_json = row
                if old_claim_ref != claim_ref or old_hash != request_sha256:
                    raise PermissionError("execution_claim_binding_mismatch")
                claim_event = next(
                    (e for e in events if e.get("event_type") == "EXECUTION_CLAIMED" and e.get("claim_ref") == claim_ref),
                    None,
                )
                if (
                    claim_event is None
                    or claim_event.get("execution_id") != execution_id
                    or claim_event.get("work_id") != work_id
                    or claim_event.get("source_sha256") != source_sha256
                    or claim_event.get("policy_revision") != policy_revision
                ):
                    raise ExecutionAuthorityStoreError("execution_claim_event_binding_invalid")
                if state == "COMPLETED":
                    if old_manifest_json == manifest_json:
                        db.execute("COMMIT")
                        return {
                            "decision": "ALREADY_COMPLETED", "claim_ref": claim_ref,
                            "execution_id": execution_id, "state": state,
                            "result_sha256": old_result, "exit_status": old_exit,
                        }
                    raise ExecutionClaimConflict("execution_claim_completion_conflict")
                if state != "DISPATCH_COMMITTED":
                    raise ExecutionClaimConflict("execution_claim_not_completable")
                db.execute(
                    """UPDATE execution_claims
                       SET state='COMPLETED',completed_at=?,result_sha256=?,exit_status=?,
                           completion_manifest_json=?
                       WHERE grant_id=? AND execution_id=? AND state='DISPATCH_COMMITTED'""",
                    (now, result_sha256, exit_status, manifest_json, grant_id, execution_id),
                )
                self._append_tx(db, "EXECUTION_COMPLETED", {
                    "grant_id": grant_id,
                    "work_id": work_id,
                    "execution_id": execution_id,
                    "claim_ref": claim_ref,
                    "request_sha256": request_sha256,
                    "source_sha256": source_sha256,
                    "policy_revision": policy_revision,
                    "result_sha256": result_sha256,
                    "exit_status": exit_status,
                    "output_refs": list(output_refs),
                    "evidence_refs": list(evidence_refs),
                    "handoff_ids": list(handoff_ids),
                }, events)
                db.execute("COMMIT")
                return {
                    "decision": "COMPLETED", "claim_ref": claim_ref,
                    "execution_id": execution_id, "state": "COMPLETED",
                    "result_sha256": result_sha256, "exit_status": exit_status,
                    "completed_at": now,
                }
            except Exception:
                db.execute("ROLLBACK")
                raise

    def get_claim(self, grant_id: str, execution_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as db:
            row = db.execute(
                """SELECT nonce,request_sha256,claim_ref,state,created_at,
                          completed_at,result_sha256,exit_status,completion_manifest_json
                   FROM execution_claims WHERE grant_id=? AND execution_id=?""",
                (grant_id, execution_id),
            ).fetchone()
        if row is None:
            return None
        return {
            "grant_id": grant_id, "execution_id": execution_id, "nonce": row[0],
            "request_sha256": row[1], "claim_ref": row[2], "state": row[3], "created_at": row[4],
            "completed_at": row[5], "result_sha256": row[6], "exit_status": row[7],
            "completion_manifest": json.loads(row[8]) if row[8] else None,
        }
