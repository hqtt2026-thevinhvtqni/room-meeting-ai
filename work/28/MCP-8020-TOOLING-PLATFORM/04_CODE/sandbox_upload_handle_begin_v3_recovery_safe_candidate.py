"""Recovery-safe intent-first handle-only BEGIN candidate v3 for Work28.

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
from sandbox_upload_verified_authority_v1 import VerifiedUploadAuthorityContext, VerifiedUploadAuthorityError


class HandleBeginV3Error(RuntimeError):
    pass


def _split_relative(value: str):
    if (not isinstance(value, str) or not value or value.startswith("/")
            or "\\" in value or "\x00" in value or ":" in value):
        raise HandleBeginV3Error("invalid relative destination")
    parts = value.split("/")
    if any(p in ("", ".", "..") or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", p)
               for p in parts):
        raise HandleBeginV3Error("invalid destination component")
    return "/".join(parts[:-1]) or ".", parts[-1]


def _authority_fields():
    return (
        "grant_id", "principal_id", "session_id", "canonical_work_id",
        "sandbox_work_id", "mapping_id", "mapping_version", "destination",
        "expires_at", "policy_version", "revocation_epoch",
    )


def begin_handle_upload_intent_first_v3(*, adapter, lock_directory_fd: int,
                                     request: dict, authorize_begin, ledger,
                                     max_reserved_bytes: int,
                                     max_active_uploads: int):
    """Reserve durable intent before creating staging, then commit session.

    Any failure after durable reservation deliberately preserves PREPARED + quota; recovery is responsible for inspection and cleanup. A PREPARED intent found on retry is not auto-cleaned here:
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
        raise HandleBeginV3Error("incomplete begin request")
    key = request["idempotency_key"]
    if not isinstance(key, str) or not 16 <= len(key) <= 128:
        raise HandleBeginV3Error("invalid idempotency key")
    parent, final_leaf = _split_relative(request["destination"])
    expected, chunk_size, chunk_count = (
        request["expected_bytes"], request["chunk_size"], request["chunk_count"]
    )
    if any(isinstance(v, bool) or not isinstance(v, int)
           for v in (expected, chunk_size, chunk_count)):
        raise HandleBeginV3Error("invalid size or chunk metadata")
    if expected < 0 or chunk_size <= 0 or chunk_count < 0:
        raise HandleBeginV3Error("invalid size or chunk metadata")
    calculated = 0 if expected == 0 else (expected + chunk_size - 1) // chunk_size
    if chunk_count != calculated:
        raise HandleBeginV3Error("chunk_count does not match size and chunk_size")
    digest = request["expected_sha256"]
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise HandleBeginV3Error("invalid SHA-256")

    lock_name = "begin:" + hashlib.sha256(
        (request["principal_id"] + "\0" + request["canonical_work_id"] + "\0" + key).encode()
    ).hexdigest()

    with PosixWorkHandle.lock_upload(lock_directory_fd, lock_name):
        # Core authorization is always fresh, including retries.
        authorized = authorize_begin(request)
        if not isinstance(authorized, dict) or set(authorized) != {"grant_row", "authority_context"}:
            raise HandleBeginV3Error("Core BEGIN must return grant_row and immutable authority_context")
        grant_row = authorized["grant_row"]
        if not isinstance(grant_row, dict):
            raise HandleBeginV3Error("Core authorization must return a validated grant row")
        try:
            authority = VerifiedUploadAuthorityContext.from_core_result(authorized["authority_context"])
            authority.assert_matches_ledger_row(grant_row)
        except VerifiedUploadAuthorityError as exc:
            raise HandleBeginV3Error("fresh Core BEGIN authority context rejected") from exc
        for field in required:
            if grant_row.get(field) != request[field]:
                raise HandleBeginV3Error("Core grant binding differs from request")

        old = ledger.by_key(request["principal_id"], request["canonical_work_id"], key)
        if old is not None:
            if any(old.get(f) != grant_row.get(f) for f in _authority_fields()):
                raise HandleBeginV3Error("idempotent session authority binding changed")
            for field in ("destination", "expected_bytes", "expected_sha256", "chunk_size", "chunk_count"):
                if old.get(field) != request[field]:
                    raise HandleBeginV3Error("idempotency key reused with different request")
            return {"upload_id": old["upload_id"], "state": old["state"],
                    "chunk_size": old["chunk_size"], "chunk_count": old["chunk_count"]}

        existing_intent = ledger.get_intent_by_key(
            request["principal_id"], request["canonical_work_id"], key
        )
        if existing_intent is not None:
            # PREPARED requires explicit recovery; SESSION_COMMITTED without a
            # matching session is a ledger invariant violation.
            if existing_intent["state"] == "PREPARED":
                raise HandleBeginV3Error("PREPARED begin intent requires authorized recovery")
            raise HandleBeginV3Error("begin intent exists without a matching committed session")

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
        ledger.reserve_begin_intent(intent, max_reserved_bytes, max_active_uploads,\n                                   authority_context=authority)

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
                    {"device": created_identity[0], "inode": created_identity[1]},\n                    authority_context=authority,\n                )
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
                # On an ambiguous commit exception, leave PREPARED untouched.
                # The dedicated recovery path will re-read durable state under
                # the same idempotency lock and obtain fresh recover_begin auth.
                ledger.commit_begin_intent(intent_id, session_row, authority_context=authority)
        except Exception:
            # Never infer absence from an exception and never clean/release here.
            # In particular, create_exclusive may have created a directory entry
            # before post-create verification failed, while created_identity is
            # still None. Preserve PREPARED + quota for authorized recovery.
            committed = ledger.by_key(
                request["principal_id"], request["canonical_work_id"], key
            )
            current = ledger.get_intent_by_key(
                request["principal_id"], request["canonical_work_id"], key
            )
            if committed is not None:
                if (committed.get("upload_id") != upload_id
                        or created_identity is None
                        or committed.get("staging_device") != created_identity[0]
                        or committed.get("staging_inode") != created_identity[1]):
                    raise HandleBeginV3Error("ambiguous BEGIN result conflicts with durable session")
                return {"upload_id": committed["upload_id"], "state": committed["state"],
                        "chunk_size": committed["chunk_size"],
                        "chunk_count": committed["chunk_count"]}
            if current and current.get("state") == "PREPARED":
                # No filesystem mutation and no ledger terminal transition.
                # Recovery v4 must inspect the exact leaf under an opened parent.
                raise
            raise

        return {"upload_id": upload_id, "state": "UPLOADING",
                "chunk_size": chunk_size, "chunk_count": chunk_count}
