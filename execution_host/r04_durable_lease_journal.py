"""Durable, non-authoritative lease journal for R-04 crash recovery.

This SQLite journal records lease intent and lifecycle history. It does not
authenticate peers, inspect Windows processes/Job Objects, hold HANDLEs, issue
capabilities, or decide that an execution is safe to resume or release.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from contextlib import closing
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from execution_host.r04_lease_binding_reconciliation import (
    CommittedRequest,
    ReconciliationResult,
    RequestIntent,
    reconcile_committed_request,
)


class JournalError(RuntimeError):
    pass


class StaleLeaseError(JournalError):
    pass


@dataclass(frozen=True)
class LeaseRecord:
    lease_id: str
    grant_id: str
    execution_id: str
    policy_epoch: int
    state: str
    sequence: int
    generation: int
    last_event_hash: str


class SQLiteLeaseJournal:
    """Append-only event journal with atomic materialized lease heads.

    SQLite WAL + synchronous=FULL are requested on every connection. The
    containing directory ACL, disk/controller guarantees, backup policy and
    Windows LocalSystem deployment remain external acceptance requirements.
    """

    _SCHEMA = """
    CREATE TABLE IF NOT EXISTS lease_heads (
      lease_id TEXT PRIMARY KEY,
      grant_id TEXT NOT NULL,
      execution_id TEXT NOT NULL,
      policy_epoch INTEGER NOT NULL CHECK(policy_epoch > 0),
      state TEXT NOT NULL,
      sequence INTEGER NOT NULL CHECK(sequence >= 0),
      generation INTEGER NOT NULL CHECK(generation > 0),
      last_event_hash TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS lease_events (
      lease_id TEXT NOT NULL,
      sequence INTEGER NOT NULL,
      generation INTEGER NOT NULL,
      event_type TEXT NOT NULL,
      state_before TEXT NOT NULL,
      state_after TEXT NOT NULL,
      payload_json TEXT NOT NULL,
      previous_hash TEXT NOT NULL,
      event_hash TEXT NOT NULL,
      PRIMARY KEY(lease_id, sequence),
      FOREIGN KEY(lease_id) REFERENCES lease_heads(lease_id)
    );
    CREATE INDEX IF NOT EXISTS lease_events_generation
      ON lease_events(lease_id, generation);
    CREATE TABLE IF NOT EXISTS request_receipts (
      lease_id TEXT NOT NULL,
      generation INTEGER NOT NULL CHECK(generation > 0),
      sequence INTEGER NOT NULL CHECK(sequence > 0),
      request_id TEXT NOT NULL,
      nonce TEXT NOT NULL,
      operation TEXT NOT NULL,
      binding_fingerprint TEXT NOT NULL,
      request_digest TEXT NOT NULL,
      result_state TEXT NOT NULL,
      event_hash TEXT NOT NULL,
      PRIMARY KEY(lease_id, generation, sequence),
      UNIQUE(lease_id, generation, request_id),
      UNIQUE(lease_id, generation, nonce),
      FOREIGN KEY(lease_id, sequence)
        REFERENCES lease_events(lease_id, sequence)
    );
    CREATE INDEX IF NOT EXISTS request_receipts_identity
      ON request_receipts(lease_id, generation, request_id, nonce);
    CREATE TABLE IF NOT EXISTS dispatch_outbox (
      lease_id TEXT NOT NULL,
      generation INTEGER NOT NULL CHECK(generation > 0),
      sequence INTEGER NOT NULL CHECK(sequence > 0),
      dispatch_id TEXT NOT NULL UNIQUE,
      request_id TEXT NOT NULL,
      nonce TEXT NOT NULL,
      binding_fingerprint TEXT NOT NULL,
      request_digest TEXT NOT NULL,
      state TEXT NOT NULL CHECK(state = 'INTENT'),
      event_hash TEXT NOT NULL,
      PRIMARY KEY(lease_id, generation),
      FOREIGN KEY(lease_id, sequence)
        REFERENCES lease_events(lease_id, sequence)
    );
    """

    _ALLOWED_TRANSITIONS = {
        ("ACTIVE", "USE_COMMITTED"): "ACTIVE",
        ("ACTIVE", "FINALIZE_STARTED"): "FINALIZING",
        ("FINALIZING", "FINALIZE_COMMITTED"): "FINALIZED",
        ("ACTIVE", "REVOKE_STARTED"): "REVOKING",
        ("FINALIZED", "REVOKE_STARTED"): "REVOKING",
    }
    _RECOVERY_FENCE_STATES = frozenset({"ACTIVE", "FINALIZING", "FINALIZED", "REVOKING"})
    _REQUEST_EVENT_TYPES = {
        "ACQUIRE": "ACQUIRE_COMMITTED",
        "USE": "USE_COMMITTED",
        "FINALIZE_BEGIN": "FINALIZE_STARTED",
        "FINALIZE_COMMIT": "FINALIZE_COMMITTED",
        "REVOKE": "REVOKE_STARTED",
    }

    def __init__(self, path: str | Path):
        self.path = str(path)
        if self.path == ":memory:":
            raise ValueError("in_memory_database_not_durable")
        self._initialize()

    @staticmethod
    def _require_positive_int(value: object, error_code: str) -> int:
        # bool is a subclass of int in Python; exact type checking is deliberate.
        if type(value) is not int or value <= 0:
            raise ValueError(error_code)
        return value

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        db.execute("PRAGMA synchronous=FULL")
        return db

    def _initialize(self) -> None:
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db:
            mode = db.execute("PRAGMA journal_mode=WAL").fetchone()[0]
            if str(mode).lower() != "wal":
                raise JournalError("wal_mode_unavailable")
            db.executescript(self._SCHEMA)

    @staticmethod
    def _canonical(value: dict[str, Any]) -> str:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

    @staticmethod
    def _hash_event(body: dict[str, Any]) -> str:
        raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _append(self, db: sqlite3.Connection, *, lease_id: str, sequence: int,
                generation: int, event_type: str, before: str, after: str,
                payload: dict[str, Any], previous_hash: str) -> str:
        body = {
            "lease_id": lease_id, "sequence": sequence, "generation": generation,
            "event_type": event_type, "state_before": before, "state_after": after,
            "payload_json": self._canonical(payload), "previous_hash": previous_hash,
        }
        digest = self._hash_event(body)
        db.execute(
            """INSERT INTO lease_events
            (lease_id,sequence,generation,event_type,state_before,state_after,
             payload_json,previous_hash,event_hash)
            VALUES(?,?,?,?,?,?,?,?,?)""",
            (lease_id, sequence, generation, event_type, before, after,
             body["payload_json"], previous_hash, digest),
        )
        return digest

    def create_request(self, lease_id: str, grant_id: str, execution_id: str,
                       policy_epoch: int, *, binding_fingerprint: str,
                       request_id: str, nonce: str,
                       request_digest: str) -> LeaseRecord:
        """Atomically create an ACTIVE lease and persist its ACQUIRE receipt."""
        for name, value in (
            ("lease_id", lease_id), ("grant_id", grant_id),
            ("execution_id", execution_id), ("request_id", request_id),
            ("nonce", nonce),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name}_required")
        policy_epoch = self._require_positive_int(policy_epoch, "policy_epoch_invalid")
        for name, value in (("binding_fingerprint", binding_fingerprint),
                            ("request_digest", request_digest)):
            if not isinstance(value, str) or re.fullmatch(r"sha256:[0-9a-f]{64}", value) is None:
                raise ValueError(f"{name}_invalid")

        receipt_payload = {
            "request_id": request_id,
            "nonce": nonce,
            "operation": "ACQUIRE",
            "binding_fingerprint": binding_fingerprint,
            "request_digest": request_digest,
        }
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute(
                    """INSERT INTO lease_heads
                    VALUES(?,?,?,?,?,?,?,?)""",
                    (lease_id, grant_id, execution_id, policy_epoch,
                     "ACTIVE", 1, 1, ""),
                )
                genesis_payload = {
                    "binding_fingerprint": binding_fingerprint,
                    "grant_id": grant_id,
                    "execution_id": execution_id,
                    "policy_epoch": policy_epoch,
                    "_request_receipt": receipt_payload,
                }
                digest = self._append(
                    db, lease_id=lease_id, sequence=1, generation=1,
                    event_type="ACQUIRE_COMMITTED", before="NEW", after="ACTIVE",
                    payload=genesis_payload, previous_hash="0" * 64,
                )
                db.execute(
                    """INSERT INTO request_receipts
                    (lease_id,generation,sequence,request_id,nonce,operation,
                     binding_fingerprint,request_digest,result_state,event_hash)
                    VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (lease_id, 1, 1, request_id, nonce, "ACQUIRE",
                     binding_fingerprint, request_digest, "ACTIVE", digest),
                )
                db.execute(
                    "UPDATE lease_heads SET last_event_hash=? WHERE lease_id=?",
                    (digest, lease_id),
                )
                db.commit()
            except sqlite3.IntegrityError as exc:
                db.rollback()
                raise JournalError("lease_or_request_receipt_conflict") from exc
            except Exception:
                db.rollback()
                raise
        return self.get(lease_id)

    def create(self, lease_id: str, grant_id: str, execution_id: str,
               policy_epoch: int, *, binding_fingerprint: str) -> LeaseRecord:
        if not all(isinstance(v, str) and v.strip() for v in
                   (lease_id, grant_id, execution_id, binding_fingerprint)):
            raise ValueError("lease_binding_fields_required")
        policy_epoch = self._require_positive_int(policy_epoch, "policy_epoch_invalid")
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute(
                    """INSERT INTO lease_heads
                    VALUES(?,?,?,?,?,?,?,?)""",
                    (lease_id, grant_id, execution_id, policy_epoch,
                     "ACTIVE", 1, 1, ""),
                )
                digest = self._append(
                    db, lease_id=lease_id, sequence=1, generation=1,
                    event_type="ACQUIRE_COMMITTED", before="NEW", after="ACTIVE",
                    payload={"binding_fingerprint": binding_fingerprint, "grant_id": grant_id,
                             "execution_id": execution_id, "policy_epoch": policy_epoch},
                    previous_hash="0" * 64,
                )
                db.execute("UPDATE lease_heads SET last_event_hash=? WHERE lease_id=?",
                           (digest, lease_id))
                db.commit()
            except Exception:
                db.rollback()
                raise
        return self.get(lease_id)

    def transition(self, lease_id: str, *, expected_sequence: int,
                   event_type: str, next_state: str,
                   payload: dict[str, Any] | None = None) -> LeaseRecord:
        expected_sequence = self._require_positive_int(
            expected_sequence, "expected_sequence_invalid"
        )
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                row = db.execute("SELECT * FROM lease_heads WHERE lease_id=?",
                                 (lease_id,)).fetchone()
                if row is None:
                    raise JournalError("lease_not_found")
                if row["sequence"] != expected_sequence:
                    raise StaleLeaseError("lease_sequence_conflict")
                events = db.execute(
                    "SELECT * FROM lease_events WHERE lease_id=? ORDER BY sequence",
                    (lease_id,),
                ).fetchall()
                receipts = db.execute(
                    "SELECT * FROM request_receipts WHERE lease_id=? ORDER BY generation,sequence",
                    (lease_id,),
                ).fetchall()
                dispatches = db.execute(
                    "SELECT * FROM dispatch_outbox WHERE lease_id=? ORDER BY generation,sequence",
                    (lease_id,),
                ).fetchall()
                if (not self._chain_is_valid(events, head=row, receipts=receipts)
                        or not self._dispatch_rows_valid(events, dispatches)):
                    raise JournalError("lease_event_chain_invalid")
                if event_type in self._REQUEST_EVENT_TYPES.values():
                    raise JournalError("request_receipt_required")
                required = self._ALLOWED_TRANSITIONS.get((row["state"], event_type))
                if required is None or required != next_state:
                    raise JournalError("transition_not_allowed")
                seq = row["sequence"] + 1
                digest = self._append(
                    db, lease_id=lease_id, sequence=seq,
                    generation=row["generation"], event_type=event_type,
                    before=row["state"], after=next_state,
                    payload=payload or {}, previous_hash=row["last_event_hash"],
                )
                cursor = db.execute(
                    """UPDATE lease_heads SET state=?,sequence=?,last_event_hash=?
                    WHERE lease_id=? AND sequence=?""",
                    (next_state, seq, digest, lease_id, expected_sequence),
                )
                if cursor.rowcount != 1:
                    raise StaleLeaseError("lease_compare_and_swap_failed")
                db.commit()
            except Exception:
                db.rollback()
                raise
        return self.get(lease_id)

    @classmethod
    def _chain_is_valid(cls, events: list[sqlite3.Row], *,
                        head: sqlite3.Row,
                        receipts: list[sqlite3.Row] | tuple[sqlite3.Row, ...] = ()) -> bool:
        if not events:
            return False

        first = events[0]
        if (first["sequence"] != 1
                or first["generation"] != 1
                or first["event_type"] != "ACQUIRE_COMMITTED"
                or first["state_before"] != "NEW"
                or first["state_after"] != "ACTIVE"
                or first["previous_hash"] != "0" * 64):
            return False

        try:
            genesis_payload = json.loads(first["payload_json"])
        except (TypeError, ValueError, json.JSONDecodeError):
            return False
        expected_binding = {
            "binding_fingerprint": genesis_payload.get("binding_fingerprint")
                if isinstance(genesis_payload, dict) else None,
            "grant_id": head["grant_id"],
            "execution_id": head["execution_id"],
            "policy_epoch": head["policy_epoch"],
        }
        if not isinstance(genesis_payload, dict):
            return False
        genesis_binding = {
            key: genesis_payload.get(key) for key in expected_binding
        }
        extra_genesis_fields = set(genesis_payload) - set(expected_binding)
        if (genesis_binding != expected_binding
                or extra_genesis_fields not in (set(), {"_request_receipt"})
                or not isinstance(expected_binding["binding_fingerprint"], str)
                or not expected_binding["binding_fingerprint"].strip()):
            return False

        previous_hash = "0" * 64
        previous_state = "NEW"
        previous_generation = 1
        expected_sequence = 1
        receipt_by_sequence = {item["sequence"]: item for item in receipts}
        matched_receipt_sequences: set[int] = set()
        for row in events:
            try:
                parsed_payload = json.loads(row["payload_json"])
                if (not isinstance(parsed_payload, dict)
                        or cls._canonical(parsed_payload) != row["payload_json"]):
                    return False
                body = {
                    "lease_id": row["lease_id"], "sequence": row["sequence"],
                    "generation": row["generation"], "event_type": row["event_type"],
                    "state_before": row["state_before"], "state_after": row["state_after"],
                    "payload_json": row["payload_json"], "previous_hash": row["previous_hash"],
                }
                event_digest = cls._hash_event(body)
            except (TypeError, ValueError, UnicodeError):
                return False
            if (row["sequence"] != expected_sequence
                    or row["previous_hash"] != previous_hash
                    or row["state_before"] != previous_state
                    or event_digest != row["event_hash"]):
                return False

            receipt_data = parsed_payload.get("_request_receipt")
            stored_receipt = receipt_by_sequence.get(row["sequence"])
            if receipt_data is None:
                if stored_receipt is not None:
                    return False
            else:
                expected_receipt_fields = {
                    "request_id", "nonce", "operation", "binding_fingerprint",
                    "request_digest",
                }
                if (not isinstance(receipt_data, dict)
                        or set(receipt_data) != expected_receipt_fields
                        or stored_receipt is None):
                    return False
                if (cls._REQUEST_EVENT_TYPES.get(receipt_data.get("operation"))
                        != row["event_type"]):
                    return False
                for field in ("request_id", "nonce"):
                    if (not isinstance(receipt_data.get(field), str)
                            or not receipt_data[field].strip()):
                        return False
                for field in ("binding_fingerprint", "request_digest"):
                    value = receipt_data.get(field)
                    if (not isinstance(value, str)
                            or re.fullmatch(r"sha256:[0-9a-f]{64}", value) is None):
                        return False
                expected_values = {
                    "lease_id": row["lease_id"],
                    "generation": row["generation"],
                    "sequence": row["sequence"],
                    "request_id": receipt_data.get("request_id"),
                    "nonce": receipt_data.get("nonce"),
                    "operation": receipt_data.get("operation"),
                    "binding_fingerprint": receipt_data.get("binding_fingerprint"),
                    "request_digest": receipt_data.get("request_digest"),
                    "result_state": row["state_after"],
                    "event_hash": row["event_hash"],
                }
                if any(stored_receipt[key] != value
                       for key, value in expected_values.items()):
                    return False
                matched_receipt_sequences.add(row["sequence"])

            if expected_sequence == 1:
                if row["generation"] != 1:
                    return False
            elif row["event_type"] == "RECOVERY_FENCE":
                if (previous_state not in cls._RECOVERY_FENCE_STATES
                        or row["generation"] != previous_generation + 1
                        or row["state_after"] != "UNKNOWN"):
                    return False
            else:
                expected_state = cls._ALLOWED_TRANSITIONS.get(
                    (previous_state, row["event_type"])
                )
                if (row["generation"] != previous_generation
                        or expected_state is None
                        or row["state_after"] != expected_state):
                    return False

            previous_hash = row["event_hash"]
            previous_state = row["state_after"]
            previous_generation = row["generation"]
            expected_sequence += 1

        if matched_receipt_sequences != set(receipt_by_sequence):
            return False

        return (
            expected_sequence - 1 == head["sequence"]
            and previous_hash == head["last_event_hash"]
            and previous_state == head["state"]
            and previous_generation == head["generation"]
        )

    @classmethod
    def _dispatch_rows_valid(cls, events, dispatches) -> bool:
        """Verify dispatch intents against their hash-bound USE lease events."""
        by_sequence = {}
        for row in dispatches:
            sequence = row["sequence"]
            if type(sequence) is not int or sequence in by_sequence:
                return False
            by_sequence[sequence] = row
        matched = set()
        for event in events:
            try:
                payload = json.loads(event["payload_json"])
            except (TypeError, ValueError, json.JSONDecodeError):
                return False
            if not isinstance(payload, dict):
                return False
            marker = payload.get("_dispatch_intent")
            stored = by_sequence.get(event["sequence"])
            if marker is None:
                if stored is not None:
                    return False
                continue
            if (not isinstance(marker, dict)
                    or set(marker) != {"dispatch_id", "request_id", "nonce",
                                        "binding_fingerprint", "request_digest"}
                    or event["event_type"] != "USE_COMMITTED"):
                return False
            receipt = payload.get("_request_receipt")
            if (not isinstance(receipt, dict)
                    or receipt.get("operation") != "USE"
                    or any(marker.get(key) != receipt.get(key)
                           for key in ("request_id", "nonce",
                                       "binding_fingerprint", "request_digest"))):
                return False
            if stored is None:
                return False
            expected = {
                "lease_id": event["lease_id"], "generation": event["generation"],
                "sequence": event["sequence"], "dispatch_id": marker.get("dispatch_id"),
                "request_id": marker.get("request_id"), "nonce": marker.get("nonce"),
                "binding_fingerprint": marker.get("binding_fingerprint"),
                "request_digest": marker.get("request_digest"),
                "state": "INTENT", "event_hash": event["event_hash"],
            }
            if any(stored[key] != value for key, value in expected.items()):
                return False
            if (not isinstance(expected["dispatch_id"], str)
                    or not expected["dispatch_id"].strip()
                    or len(expected["dispatch_id"]) > 128
                    or not isinstance(expected["binding_fingerprint"], str)
                    or re.fullmatch(r"sha256:[0-9a-f]{64}", expected["binding_fingerprint"]) is None
                    or not isinstance(expected["request_digest"], str)
                    or re.fullmatch(r"sha256:[0-9a-f]{64}", expected["request_digest"]) is None):
                return False
            matched.add(event["sequence"])
        return matched == set(by_sequence)

    def get_dispatch_intent(self, lease_id: str, dispatch_id: str) -> dict[str, Any] | None:
        """Read a committed intent; it is never proof that a worker started."""
        if (not isinstance(dispatch_id, str) or not dispatch_id.strip()
                or len(dispatch_id) > 128
                or any(ord(ch) < 32 or ord(ch) == 127 for ch in dispatch_id)):
            raise ValueError("dispatch_id_invalid")
        with closing(self._connect()) as db:
            head = db.execute(
                "SELECT * FROM lease_heads WHERE lease_id=?", (lease_id,)
            ).fetchone()
            if head is None:
                raise JournalError("lease_not_found")
            events = db.execute(
                "SELECT * FROM lease_events WHERE lease_id=? ORDER BY sequence",
                (lease_id,),
            ).fetchall()
            receipts = db.execute(
                "SELECT * FROM request_receipts WHERE lease_id=? ORDER BY generation,sequence",
                (lease_id,),
            ).fetchall()
            dispatches = db.execute(
                "SELECT * FROM dispatch_outbox WHERE lease_id=? ORDER BY generation,sequence",
                (lease_id,),
            ).fetchall()
        if (not self._chain_is_valid(events, head=head, receipts=receipts)
                or not self._dispatch_rows_valid(events, dispatches)):
            raise JournalError("lease_event_chain_invalid")
        found = next((dict(row) for row in dispatches
                      if row["dispatch_id"] == dispatch_id), None)
        if found is None:
            return None
        found["recovery_disposition"] = (
            "UNKNOWN_NO_REDISPATCH" if head["state"] == "UNKNOWN"
            else "INTENT_ONLY_NOT_EXECUTION_PROOF"
        )
        return found

    def recover_after_restart(self, recovery_id: str) -> list[LeaseRecord]:
        """Verify every candidate chain, then fence all nonterminal leases atomically."""
        if not isinstance(recovery_id, str) or not recovery_id.strip():
            raise ValueError("recovery_id_required")
        recovered: list[str] = []
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                rows = db.execute(
                    "SELECT * FROM lease_heads ORDER BY lease_id"
                ).fetchall()
                # Validate every head, including already terminal/fenced rows, before
                # deciding which nonterminal leases need a new recovery fence.
                for row in rows:
                    events = db.execute(
                        "SELECT * FROM lease_events WHERE lease_id=? ORDER BY sequence",
                        (row["lease_id"],),
                    ).fetchall()
                    receipts = db.execute(
                        "SELECT * FROM request_receipts WHERE lease_id=? ORDER BY generation,sequence",
                        (row["lease_id"],),
                    ).fetchall()
                    dispatches = db.execute(
                        "SELECT * FROM dispatch_outbox WHERE lease_id=? ORDER BY generation,sequence",
                        (row["lease_id"],),
                    ).fetchall()
                    if (not self._chain_is_valid(events, head=row, receipts=receipts)
                            or not self._dispatch_rows_valid(events, dispatches)):
                        raise JournalError("lease_event_chain_invalid")
                candidates = [
                    row for row in rows
                    if row["state"] not in ("RELEASED", "UNKNOWN")
                ]
                for row in candidates:
                    seq = row["sequence"] + 1
                    generation = row["generation"] + 1
                    digest = self._append(
                        db, lease_id=row["lease_id"], sequence=seq,
                        generation=generation, event_type="RECOVERY_FENCE",
                        before=row["state"], after="UNKNOWN",
                        payload={"recovery_id": recovery_id,
                                 "reason": "restart_requires_fresh_os_reconciliation"},
                        previous_hash=row["last_event_hash"],
                    )
                    db.execute(
                        """UPDATE lease_heads SET state='UNKNOWN',sequence=?,
                        generation=?,last_event_hash=? WHERE lease_id=?""",
                        (seq, generation, digest, row["lease_id"]),
                    )
                    recovered.append(row["lease_id"])
                db.commit()
            except Exception:
                db.rollback()
                raise
        return [self.get(item) for item in recovered]

    def commit_request(self, lease_id: str, *, expected_sequence: int,
                       generation: int, request_id: str, nonce: str,
                       operation: str, binding_fingerprint: str,
                       request_digest: str,
                       dispatch_id: str | None = None) -> LeaseRecord:
        """Atomically append one lifecycle event and its durable request receipt.

        This is a reference persistence primitive only. It does not authenticate
        the caller, authorize the operation, or dispatch a worker.
        """
        expected_sequence = self._require_positive_int(
            expected_sequence, "expected_sequence_invalid"
        )
        generation = self._require_positive_int(generation, "lease_generation_invalid")
        for name, value in (("request_id", request_id), ("nonce", nonce),
                            ("operation", operation)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name}_required")
        for name, value in (("binding_fingerprint", binding_fingerprint),
                            ("request_digest", request_digest)):
            if not isinstance(value, str) or re.fullmatch(r"sha256:[0-9a-f]{64}", value) is None:
                raise ValueError(f"{name}_invalid")

        transitions = {
            "USE": ("USE_COMMITTED", "ACTIVE"),
            "FINALIZE_BEGIN": ("FINALIZE_STARTED", "FINALIZING"),
            "FINALIZE_COMMIT": ("FINALIZE_COMMITTED", "FINALIZED"),
            "REVOKE": ("REVOKE_STARTED", "REVOKING"),
        }
        selected = transitions.get(operation)
        if selected is None:
            raise JournalError("request_operation_not_supported")
        event_type, next_state = selected
        if dispatch_id is not None:
            if operation != "USE":
                raise JournalError("dispatch_intent_requires_use_operation")
            if (not isinstance(dispatch_id, str) or not dispatch_id.strip()
                    or len(dispatch_id) > 128
                    or any(ord(ch) < 32 or ord(ch) == 127 for ch in dispatch_id)):
                raise ValueError("dispatch_id_invalid")

        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                head = db.execute(
                    "SELECT * FROM lease_heads WHERE lease_id=?", (lease_id,)
                ).fetchone()
                if head is None:
                    raise JournalError("lease_not_found")
                if head["sequence"] != expected_sequence:
                    raise StaleLeaseError("lease_sequence_conflict")
                if head["generation"] != generation:
                    raise StaleLeaseError("lease_generation_conflict")
                events = db.execute(
                    "SELECT * FROM lease_events WHERE lease_id=? ORDER BY sequence",
                    (lease_id,),
                ).fetchall()
                receipts = db.execute(
                    "SELECT * FROM request_receipts WHERE lease_id=? ORDER BY generation,sequence",
                    (lease_id,),
                ).fetchall()
                dispatches = db.execute(
                    "SELECT * FROM dispatch_outbox WHERE lease_id=? ORDER BY generation,sequence",
                    (lease_id,),
                ).fetchall()
                if (not self._chain_is_valid(events, head=head, receipts=receipts)
                        or not self._dispatch_rows_valid(events, dispatches)):
                    raise JournalError("lease_event_chain_invalid")
                genesis = json.loads(events[0]["payload_json"])
                if genesis.get("binding_fingerprint") != binding_fingerprint:
                    raise JournalError("request_binding_fingerprint_mismatch")
                required = self._ALLOWED_TRANSITIONS.get((head["state"], event_type))
                if required is None or required != next_state:
                    raise JournalError("transition_not_allowed")

                receipt_payload = {
                    "request_id": request_id,
                    "nonce": nonce,
                    "operation": operation,
                    "binding_fingerprint": binding_fingerprint,
                    "request_digest": request_digest,
                }
                sequence = expected_sequence + 1
                event_payload = {"_request_receipt": receipt_payload}
                if dispatch_id is not None:
                    event_payload["_dispatch_intent"] = {
                        "dispatch_id": dispatch_id,
                        "request_id": request_id,
                        "nonce": nonce,
                        "binding_fingerprint": binding_fingerprint,
                        "request_digest": request_digest,
                    }
                digest = self._append(
                    db, lease_id=lease_id, sequence=sequence,
                    generation=generation, event_type=event_type,
                    before=head["state"], after=next_state,
                    payload=event_payload,
                    previous_hash=head["last_event_hash"],
                )
                db.execute(
                    """INSERT INTO request_receipts
                    (lease_id,generation,sequence,request_id,nonce,operation,
                     binding_fingerprint,request_digest,result_state,event_hash)
                    VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (lease_id, generation, sequence, request_id, nonce, operation,
                     binding_fingerprint, request_digest, next_state, digest),
                )
                if dispatch_id is not None:
                    db.execute(
                        """INSERT INTO dispatch_outbox
                        (lease_id,generation,sequence,dispatch_id,request_id,nonce,
                         binding_fingerprint,request_digest,state,event_hash)
                        VALUES(?,?,?,?,?,?,?,?,?,?)""",
                        (lease_id, generation, sequence, dispatch_id, request_id,
                         nonce, binding_fingerprint, request_digest, "INTENT", digest),
                    )
                cursor = db.execute(
                    """UPDATE lease_heads SET state=?,sequence=?,last_event_hash=?
                    WHERE lease_id=? AND sequence=? AND generation=?""",
                    (next_state, sequence, digest, lease_id, expected_sequence, generation),
                )
                if cursor.rowcount != 1:
                    raise StaleLeaseError("lease_compare_and_swap_failed")
                db.commit()
            except sqlite3.IntegrityError as exc:
                db.rollback()
                raise JournalError("request_receipt_replay_conflict") from exc
            except Exception:
                db.rollback()
                raise
        return self.get(lease_id)

    def get_request_receipts(self, lease_id: str, *,
                             generation: int) -> tuple[dict[str, Any], ...]:
        """Return receipts only after the full lease event chain verifies."""
        generation = self._require_positive_int(generation, "lease_generation_invalid")
        with closing(self._connect()) as db:
            head = db.execute(
                "SELECT * FROM lease_heads WHERE lease_id=?", (lease_id,)
            ).fetchone()
            if head is None:
                raise JournalError("lease_not_found")
            events = db.execute(
                "SELECT * FROM lease_events WHERE lease_id=? ORDER BY sequence",
                (lease_id,),
            ).fetchall()
            receipts = db.execute(
                """SELECT * FROM request_receipts
                WHERE lease_id=? AND generation=? ORDER BY sequence""",
                (lease_id, generation),
            ).fetchall()
            all_receipts = db.execute(
                "SELECT * FROM request_receipts WHERE lease_id=? ORDER BY generation,sequence",
                (lease_id,),
            ).fetchall()
        if not self._chain_is_valid(events, head=head, receipts=all_receipts):
            raise JournalError("lease_event_chain_invalid")
        return tuple(dict(item) for item in receipts)

    def reconcile_request(self, intent: RequestIntent) -> ReconciliationResult:
        """Classify a lost response from verified SQLite head and durable receipts.

        Read-only reference integration. UNKNOWN/NOT_COMMITTED never dispatches,
        authorizes, retries, resumes, or releases a worker.
        """
        if not isinstance(intent, RequestIntent):
            raise ValueError("request_intent_invalid")
        intent.validate()
        with closing(self._connect()) as db:
            head = db.execute(
                "SELECT * FROM lease_heads WHERE lease_id=?", (intent.lease_id,)
            ).fetchone()
            if head is None:
                raise JournalError("lease_not_found")
            events = db.execute(
                "SELECT * FROM lease_events WHERE lease_id=? ORDER BY sequence",
                (intent.lease_id,),
            ).fetchall()
            receipts = db.execute(
                "SELECT * FROM request_receipts WHERE lease_id=? ORDER BY generation,sequence",
                (intent.lease_id,),
            ).fetchall()
        verified = self._chain_is_valid(events, head=head, receipts=receipts)
        records: tuple[CommittedRequest, ...] = ()
        if verified:
            records = tuple(
                CommittedRequest(
                    lease_id=row["lease_id"],
                    lease_generation=row["generation"],
                    sequence=row["sequence"],
                    request_id=row["request_id"],
                    nonce=row["nonce"],
                    operation=row["operation"],
                    binding_fingerprint=row["binding_fingerprint"],
                    request_digest=row["request_digest"],
                    result_state=row["result_state"],
                    event_hash="sha256:" + row["event_hash"],
                )
                for row in receipts
                if row["generation"] == intent.lease_generation
            )
        return reconcile_committed_request(
            intent,
            durable_head_sequence=head["sequence"],
            durable_head_generation=head["generation"],
            durable_head_state=head["state"],
            head_chain_verified=verified,
            records=records,
        )

    def get(self, lease_id: str) -> LeaseRecord:
        with closing(self._connect()) as db:
            row = db.execute("SELECT * FROM lease_heads WHERE lease_id=?",
                             (lease_id,)).fetchone()
        if row is None:
            raise JournalError("lease_not_found")
        return LeaseRecord(**dict(row))

    def get_binding_fingerprint(self, lease_id: str) -> str:
        """Return the genesis binding fingerprint only after full-chain verification."""
        with closing(self._connect()) as db:
            head = db.execute(
                "SELECT * FROM lease_heads WHERE lease_id=?", (lease_id,)
            ).fetchone()
            if head is None:
                raise JournalError("lease_not_found")
            events = db.execute(
                "SELECT * FROM lease_events WHERE lease_id=? ORDER BY sequence",
                (lease_id,),
            ).fetchall()
            receipts = db.execute(
                "SELECT * FROM request_receipts WHERE lease_id=? ORDER BY generation,sequence",
                (lease_id,),
            ).fetchall()
        if not self._chain_is_valid(events, head=head, receipts=receipts):
            raise JournalError("lease_event_chain_invalid")
        if not events or events[0]["event_type"] != "ACQUIRE_COMMITTED":
            raise JournalError("lease_genesis_event_invalid")
        try:
            payload = json.loads(events[0]["payload_json"])
        except (TypeError, ValueError) as exc:
            raise JournalError("lease_genesis_payload_invalid") from exc
        fingerprint = payload.get("binding_fingerprint")
        if (not isinstance(fingerprint, str)
                or re.fullmatch(r"sha256:[0-9a-f]{64}", fingerprint) is None):
            raise JournalError("lease_genesis_binding_fingerprint_invalid")
        return fingerprint

    def verify_chain(self, lease_id: str) -> bool:
        with closing(self._connect()) as db:
            head = db.execute(
                "SELECT * FROM lease_heads WHERE lease_id=?",
                (lease_id,),
            ).fetchone()
            if head is None:
                raise JournalError("lease_not_found")
            rows = db.execute(
                "SELECT * FROM lease_events WHERE lease_id=? ORDER BY sequence",
                (lease_id,),
            ).fetchall()
            receipts = db.execute(
                "SELECT * FROM request_receipts WHERE lease_id=? ORDER BY generation,sequence",
                (lease_id,),
            ).fetchall()
            dispatches = db.execute(
                "SELECT * FROM dispatch_outbox WHERE lease_id=? ORDER BY generation,sequence",
                (lease_id,),
            ).fetchall()
        return (self._chain_is_valid(rows, head=head, receipts=receipts)
                and self._dispatch_rows_valid(rows, dispatches))
