"""Lifecycle bridge from handle-only publication/abort adapters to SQLite Ledger V2.

Isolated candidate. This module does not register MCP tools or perform Core calls.
The supplied authorization callback must be fresh, operation-scoped and fail closed.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from sandbox_upload_durable_publish_adapter_v1 import PublishPlan


class LedgerLifecycleBridgeError(RuntimeError):
    pass


def _required(row: dict, key: str, *, allow_empty: bool = False):
    value = row.get(key)
    if value is None or (value == "" and not allow_empty):
        raise LedgerLifecycleBridgeError(f"missing ledger field: {key}")
    return value


def _relative(parent: str, leaf: str) -> str:
    if not isinstance(parent, str) or not isinstance(leaf, str) or not leaf:
        raise LedgerLifecycleBridgeError("invalid V2 parent/leaf")
    return f"{parent}/{leaf}" if parent not in ("", ".") else leaf


def resolve_publish_plan_v2(
    *, ledger, upload_id: str, authorize: Callable[[dict, str], bool]
) -> PublishPlan:
    """Re-read the session and authorize FINALIZE while caller holds upload lock."""
    if not isinstance(upload_id, str) or not upload_id or len(upload_id) > 256:
        raise LedgerLifecycleBridgeError("invalid upload id")
    row = ledger.get(upload_id)
    if not isinstance(row, dict):
        raise LedgerLifecycleBridgeError("upload session not found")
    if row.get("state") != "UPLOADING":
        raise LedgerLifecycleBridgeError("upload is not UPLOADING")
    if authorize(row, "finalize") is not True:
        raise LedgerLifecycleBridgeError("fresh Core authorization denied")

    staging = _relative(_required(row, "staging_parent", allow_empty=True), _required(row, "staging_leaf"))
    destination = _relative(_required(row, "destination_parent", allow_empty=True), _required(row, "destination_leaf"))
    if staging == destination:
        raise LedgerLifecycleBridgeError("staging and destination collide")

    identity = (_required(row, "staging_device"), _required(row, "staging_inode"))
    if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in identity):
        raise LedgerLifecycleBridgeError("invalid staging identity")
    expected_bytes = row.get("expected_bytes")
    if isinstance(expected_bytes, bool) or not isinstance(expected_bytes, int) or expected_bytes < 0:
        raise LedgerLifecycleBridgeError("invalid expected byte count")
    expected_sha = _required(row, "expected_sha256")
    if not isinstance(expected_sha, str) or len(expected_sha) != 64 or any(c not in "0123456789abcdef" for c in expected_sha):
        raise LedgerLifecycleBridgeError("invalid expected SHA-256")
    if row.get("received_bytes") != expected_bytes or row.get("next_index") != row.get("chunk_count"):
        raise LedgerLifecycleBridgeError("upload is incomplete")

    def persist_finalizing():
        ledger.transition_nonterminal(
            upload_id, "UPLOADING", "FINALIZING", "UPLOAD_FINALIZE_INTENT", expected_sha
        )

    def persist_published_identity(final_identity, digest, size):
        ledger.record_published_identity(
            upload_id,
            {"device": final_identity[0], "inode": final_identity[1]},
            digest,
            size,
        )

    def persist_completed(final_identity, digest, size):
        ledger.complete_upload(
            upload_id,
            {"device": final_identity[0], "inode": final_identity[1]},
            digest,
            size,
        )

    return PublishPlan(
        work_id=_required(row, "sandbox_work_id"),
        staging_relative=staging,
        destination_relative=destination,
        staging_identity=identity,
        expected_sha256=expected_sha,
        expected_bytes=expected_bytes,
        persist_finalizing=persist_finalizing,
        persist_published_identity=persist_published_identity,
        persist_completed=persist_completed,
    )


def transition_abort_intent_v2(*, ledger, upload_id: str):
    """Persist ABORTING before any identity-checked staging cleanup."""
    row = ledger.get(upload_id)
    if not isinstance(row, dict):
        raise LedgerLifecycleBridgeError("upload session not found")
    if row.get("state") != "UPLOADING":
        raise LedgerLifecycleBridgeError("only UPLOADING can enter ABORTING")
    return ledger.transition_nonterminal(
        upload_id, "UPLOADING", "ABORTING", "UPLOAD_ABORT_INTENT",
        row.get("expected_sha256"),
    )


def persist_abort_terminal_v2(*, ledger, upload_id: str, outcome: str = "CLEANUP_VERIFIED"):
    """Commit ABORTED + exact quota release + audit in the store's one transaction."""
    row = ledger.get(upload_id)
    if not isinstance(row, dict) or row.get("state") != "ABORTING":
        raise LedgerLifecycleBridgeError("only ABORTING can become ABORTED")
    return ledger.abort_upload(upload_id, outcome)


def recovery_authorization_v2(*, ledger, upload_id: str, authorize: Callable[[dict, str], bool], operation: str):
    """Return a fresh authorized row; callers must still hold the stable upload lock."""
    if operation not in ("recover_abort", "recover_finalize"):
        raise LedgerLifecycleBridgeError("unsupported recovery operation")
    row = ledger.get(upload_id)
    if not isinstance(row, dict):
        raise LedgerLifecycleBridgeError("upload session not found")
    expected_state = "ABORTING" if operation == "recover_abort" else "FINALIZING"
    if row.get("state") != expected_state:
        raise LedgerLifecycleBridgeError("recovery state mismatch")
    if authorize(row, operation) is not True:
        raise LedgerLifecycleBridgeError("fresh Core recovery authorization denied")
    return row
