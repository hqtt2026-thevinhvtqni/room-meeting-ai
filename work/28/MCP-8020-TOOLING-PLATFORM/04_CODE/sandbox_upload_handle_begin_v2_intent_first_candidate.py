"""Legacy BEGIN V2 candidate — SUPERSEDED / NOT COMPATIBLE WITH LEDGER AUTHORITY V2.

Do not call this module. The current ledger requires typed fresh Core authority
context for every BEGIN mutation. Use
sandbox_upload_handle_begin_v3_recovery_safe_candidate.py instead.
"""

Requires the isolated SQLiteUploadLedgerV2 API. Caller supplies fresh Core
authorization and an adapter backed by the F01-approved root (not yet available).
No pathname filesystem operations are performed by this module.
"""
from __future__ import annotations

import hashlib
import os
import re
import secrets

from sandbox_upload_posix_adapter_v1 import PosixWorkHandle


class HandleBeginV2Error(RuntimeError):
    pass


def _split_relative(value: str):
    if (not isinstance(value, str) or not value or value.startswith("/")
            or "\\" in value or "\x00" in value or ":" in value):
        raise HandleBeginV2Error("invalid relative destination")
    parts = value.split("/")
    if any(p in ("", ".", "..") or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", p)
               for p in parts):
        raise HandleBeginV2Error("invalid destination component")
    return "/".join(parts[:-1]) or ".", parts[-1]


def _authority_fields():
    return (
        "grant_id", "principal_id", "session_id", "canonical_work_id",
        "sandbox_work_id", "mapping_id", "mapping_version", "destination",
        "expires_at", "policy_version", "revocation_epoch",
    )


def begin_handle_upload_intent_first(*, adapter, lock_directory_fd: int,
                                     request: dict, authorize_begin, ledger,
                                     max_reserved_bytes: int,
                                     max_active_uploads: int):
    """Reserve durable intent before creating staging, then commit session.

    A PREPARED intent found on retry is deliberately not auto-cleaned here:
    recovery must use the dedicated recovery authorization callback and
    identity-aware reconciliation path. This prevents a retry from treating
    an old grant or an unknown filesystem state as authority.
    """
    required = (
        "principal_id", "canonical_work_id", "sandbox_work_id",
        "idempotency_key", "destination", "expected_bytes",
        "expected_sha256", "chunk_size", "chunk_count", "grant_id",
        "session_id", "mapping_id", "mapping_version", "expires_at",
        "policy_version", "revocation_epoch",
    )
    if not isinstance(request, dict) or any(k not in request for k in required):
        raise HandleBeginV2Error("incomplete begin request")
    key = request["idempotency_key"]
    if not isinstance(key, str) or not 16 <= len(key) <= 128:
        raise HandleBeginV2Error("invalid idempotency key")
    parent, final_leaf = _split_relative(request["destination"])
    expected, chunk_size, chunk_count = (
        request["expected_bytes"], request["chunk_size"], request["chunk_count"]
    )
    if any(isinstance(v, bool) or not isinstance(v, int)
           for v in (expected, chunk_size, chunk_count)):
        raise HandleBeginV2Error("invalid size or chunk metadata")
    if expected < 0 or chunk_size <= 0 or chunk_count < 0:
        raise HandleBeginV2Error("invalid size or chunk metadata")
    calculated = 0 if expected == 0 else (expected + chunk_size - 1) // chunk_size
    if chunk_count != calculated:
        raise HandleBeginV2Error("chunk_count does not match size and chunk_size")
    digest = request["expected_sha256"]
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise HandleBeginV2Error("invalid SHA-256")

    lock_name = "begin:" + hashlib.sha256(
        (request["principal_id"] + "\0" + request["canonical_work_id"] + "\0" + key).encode()
    ).hexdigest()

    with PosixWorkHandle.lock_upload(lock_directory_fd, lock_name):
        # Core authorization is always fresh, including retries.
        grant_row = authorize_begin(request)
        if not isinstance(grant_row, dict):
            raise HandleBeginV2Error("Core authorization must return a validated grant row")
        for field in required:
            if grant_row.get(field) != request[field]:
                raise HandleBeginV2Error("Core grant binding differs from request")

        old = ledger.by_key(request["principal_id"], request["canonical_work_id"], key)
        if old is not None:
            if any(old.get(f) != grant_row.get(f) for f in _authority_fields()):
                raise HandleBeginV2Error("idempotent session authority binding changed")
            for field in ("destination", "expected_bytes", "expected_sha256", "chunk_size", "chunk_count"):
                if old.get(field) != request[field]:
                    raise HandleBeginV2Error("idempotency key reused with different request")
            return {"upload_id": old["upload_id"], "state": old["state"],
                    "chunk_size": old["chunk_size"], "chunk_count": old["chunk_count"]}

        existing_intent = ledger.get_intent_by_key(
            request["principal_id"], request["canonical_work_id"], key
        )
        if existing_intent is not None:
            # PREPARED requires explicit recovery; SESSION_COMMITTED without a
            # matching session is a ledger invariant violation.
            if existing_intent["state"] == "PREPARED":
                raise HandleBeginV2Error("PREPARED begin intent requires authorized recovery")
            raise HandleBeginV2Error("begin intent exists without a matching committed session")

        intent_id = "BI-" + secrets.token_urlsafe(18)
        upload_id = "UP-" + secrets.token_urlsafe(18)
        staging_parent = ".upload-staging"
        staging_leaf = upload_id + ".part"
        intent = {field: grant_row[field] for field in (
            "grant_id", "principal_id", "session_id", "canonical_work_id",
            "sandbox_work_id", "mapping_id", "mapping_version", "destination",
            "expires_at", "policy_version", "revocation_epoch",
        )}
        intent.update({
            "intent_id": intent_id,
            "upload_id": upload_id,
            "staging_parent": staging_parent,
            "staging_leaf": staging_leaf,
            "expected_bytes": expected,
            "expected_sha256": digest,
            "chunk_size": chunk_size,
            "chunk_count": chunk_count,
            "idempotency_key": key,
        })

        # This durable transaction must complete before any filesystem create.
        ledger.reserve_begin_intent(intent, max_reserved_bytes, max_active_uploads)

        created_identity = None
        session_row = dict(grant_row)
        try:
            with adapter.work(request["sandbox_work_id"], create=False) as work:
                with work.parent(staging_parent, create=True) as staging_fd:
                    # ensure_child_dir must flush parent after mkdir. Flush Work
                    # root again before the child file is created.
                    with work.parent(".", create=False) as work_root_fd:
                        work.flush_directory(work_root_fd)
                    fd, created_identity = work.create_exclusive(staging_fd, staging_leaf, 0o600)
                    try:
                        work.flush_file(fd)
                    finally:
                        os.close(fd)
                    work.flush_directory(staging_fd)

                ledger.record_begin_staging_identity(
                    intent_id,
                    {"device": created_identity[0], "inode": created_identity[1]},
                )
                session_row.update({
                    "upload_id": upload_id,
                    "staging_parent": staging_parent,
                    "staging_leaf": staging_leaf,
                    "destination_parent": parent,
                    "destination_leaf": final_leaf,
                    "staging_device": created_identity[0],
                    "staging_inode": created_identity[1],
                    "location_schema_version": 2,
                    "filesystem_backend_id": "posix-dirfd-v1",
                    "location_migration_state": "VERIFIED_V2",
                })
                try:
                    ledger.commit_begin_intent(intent_id, session_row)
                except Exception:
                    # Resolve an ambiguous SQLite commit by authoritative
                    # readback. Never delete based solely on an exception.
                    committed = ledger.by_key(
                        request["principal_id"], request["canonical_work_id"], key
                    )
                    if committed is not None:
                        if (committed.get("upload_id") != upload_id
                                or committed.get("staging_device") != created_identity[0]
                                or committed.get("staging_inode") != created_identity[1]):
                            raise HandleBeginV2Error("ambiguous commit resolved to conflicting session")
                        return {"upload_id": committed["upload_id"], "state": committed["state"],
                                "chunk_size": committed["chunk_size"],
                                "chunk_count": committed["chunk_count"]}
                    intent_state = ledger.get_intent_by_key(
                        request["principal_id"], request["canonical_work_id"], key
                    )
                    if not intent_state or intent_state.get("state") != "PREPARED":
                        raise HandleBeginV2Error("ambiguous BEGIN commit cannot be safely resolved")
                    # Session is absent and intent remains PREPARED. Remove only
                    # the exact file created by this call, then release intent.
                    with work.parent(staging_parent, create=False) as staging_fd:
                        work.unlink_regular(staging_fd, staging_leaf, created_identity)
                        work.flush_directory(staging_fd)
                    ledger.abort_begin_intent(intent_id, "BEGIN_COMMIT_NOT_PRESENT_CLEANUP_VERIFIED")
                    raise
        except Exception:
            # Resolve current durable state before cleanup. Never clean a session
            # that committed despite an ambiguous client-side exception.
            committed = ledger.by_key(
                request["principal_id"], request["canonical_work_id"], key
            )
            current = ledger.get_intent_by_key(
                request["principal_id"], request["canonical_work_id"], key
            )
            if committed is None and current and current.get("state") == "PREPARED":
                if created_identity is None:
                    ledger.abort_begin_intent(intent_id, "BEGIN_FAILED_BEFORE_FILE_CREATE")
                else:
                    # Cleanup is allowed only against the exact inode created by
                    # this invocation; missing parent/entry is treated as already absent.
                    try:
                        with adapter.work(request["sandbox_work_id"], create=False) as cleanup_work:
                            with cleanup_work.parent(staging_parent, create=False) as cleanup_parent:
                                try:
                                    cleanup_work.unlink_regular(
                                        cleanup_parent, staging_leaf, created_identity
                                    )
                                    cleanup_work.flush_directory(cleanup_parent)
                                except FileNotFoundError:
                                    pass
                    except FileNotFoundError:
                        pass
                    ledger.abort_begin_intent(intent_id, "BEGIN_FAILED_IDENTITY_CLEANUP_VERIFIED")
            raise

        return {"upload_id": upload_id, "state": "UPLOADING",
                "chunk_size": chunk_size, "chunk_count": chunk_count}
