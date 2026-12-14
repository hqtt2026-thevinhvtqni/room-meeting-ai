"""Handle-only upload begin/staging creation for Work 28 F02.

Creates staging relative to a retained Work directory handle, flushes its
directory entry, and inserts V2 logical location plus object identity in the
same SQLite session/quota/audit transaction. Isolated POSIX candidate only.
"""
from __future__ import annotations
import hashlib
import re
import secrets
import os

from sandbox_upload_posix_adapter_v1 import PosixWorkHandle


class HandleBeginError(RuntimeError):
    pass


def _split_relative(value: str):
    if not isinstance(value, str) or not value or value.startswith("/") or "\\" in value or "\x00" in value or ":" in value:
        raise HandleBeginError("invalid relative destination")
    parts = value.split("/")
    if any(p in ("", ".", "..") or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", p) for p in parts):
        raise HandleBeginError("invalid destination component")
    return "/".join(parts[:-1]) or ".", parts[-1]


def begin_handle_upload(*, adapter, lock_directory_fd: int, request: dict,
                        authorize_begin, ledger, max_reserved_bytes: int,
                        max_active_uploads: int):
    """Create a V2 session only after fresh Core authorization.

    authorize_begin(request) returns a complete grant-bound session row except
    upload_id, staging/final logical location and staging identity. The caller
    must validate every Core grant field and request limit before returning.
    """
    required = ("principal_id", "canonical_work_id", "sandbox_work_id",
                "idempotency_key", "destination", "expected_bytes",
                "expected_sha256", "chunk_size", "chunk_count", "grant_id",
                "session_id", "mapping_id", "mapping_version", "expires_at",
                "policy_version", "revocation_epoch")
    if not isinstance(request, dict) or any(k not in request for k in required):
        raise HandleBeginError("incomplete begin request")
    key = request["idempotency_key"]
    if not isinstance(key, str) or not 16 <= len(key) <= 128:
        raise HandleBeginError("invalid idempotency key")
    parent, final_leaf = _split_relative(request["destination"])
    expected = request["expected_bytes"]
    chunk_size = request["chunk_size"]
    chunk_count = request["chunk_count"]
    if any(isinstance(v, bool) or not isinstance(v, int) for v in (expected, chunk_size, chunk_count)):
        raise HandleBeginError("invalid size or chunk metadata")
    if expected < 0 or chunk_size <= 0 or chunk_count < 0:
        raise HandleBeginError("negative or zero size metadata")
    calculated_chunks = 0 if expected == 0 else (expected + chunk_size - 1) // chunk_size
    if chunk_count != calculated_chunks:
        raise HandleBeginError("chunk_count does not match declared size and chunk_size")
    digest = request["expected_sha256"]
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise HandleBeginError("invalid SHA-256")
    idem_lock = "begin:" + hashlib.sha256(
        (request["principal_id"] + "\0" + request["canonical_work_id"] + "\0" + key).encode()
    ).hexdigest()

    with PosixWorkHandle.lock_upload(lock_directory_fd, idem_lock):
        # Reauthorize even an idempotent retry; an old session is not a bearer grant.
        row = authorize_begin(request)
        if not isinstance(row, dict):
            raise HandleBeginError("Core authorization must return a validated session row")
        for field in required:
            if row.get(field) != request[field]:
                raise HandleBeginError("authorized grant row does not match request")
        if row.get("destination") != request["destination"]:
            raise HandleBeginError("Core normalized destination mismatch")

        old = ledger.by_key(request["principal_id"], request["canonical_work_id"], key)
        if old:
            # Idempotency must not let a newly authorized but differently bound
            # Core grant inherit an older session. Compare the full authority tuple.
            binding_fields = (
                "grant_id", "principal_id", "session_id", "canonical_work_id",
                "sandbox_work_id", "mapping_id", "mapping_version", "destination",
                "expires_at", "policy_version", "revocation_epoch",
            )
            if any(old.get(field) != row.get(field) for field in binding_fields):
                raise HandleBeginError("idempotent session authority binding changed")
            request_fields = (
                ("destination", request["destination"]),
                ("expected_bytes", expected),
                ("expected_sha256", digest),
                ("chunk_size", chunk_size),
                ("chunk_count", chunk_count),
            )
            if any(old.get(field) != value for field, value in request_fields):
                raise HandleBeginError("idempotency key reused with different request")
            return {"upload_id": old["upload_id"], "state": old["state"],
                    "chunk_size": old["chunk_size"], "chunk_count": old["chunk_count"]}

        upload_id = "UP-" + secrets.token_urlsafe(18)
        staging_parent = ".upload-staging"
        staging_leaf = upload_id + ".part"
        created_identity = None
        with adapter.work(request["sandbox_work_id"], create=False) as work:
            with work.parent(staging_parent, create=True) as staging_fd:
                # Flush Work root AFTER create=True may have added .upload-staging.
                # ensure_child_dir also fsyncs each parent immediately after mkdir.
                with work.parent(".", create=False) as work_root_fd:
                    work.flush_directory(work_root_fd)
                fd, created_identity = work.create_exclusive(staging_fd, staging_leaf, 0o600)
                try:
                    work.flush_file(fd)
                finally:
                    os.close(fd)
                work.flush_directory(staging_fd)

            row = dict(row)
            row.update({
                "upload_id": upload_id,
                "state": "UPLOADING",
                "received_bytes": 0,
                "next_index": 0,
                "staging_parent": staging_parent,
                "staging_leaf": staging_leaf,
                "destination_parent": parent,
                "destination_leaf": final_leaf,
                "staging_device": created_identity[0],
                "staging_inode": created_identity[1],
                "final_device": None,
                "final_inode": None,
                "location_schema_version": 2,
                "filesystem_backend_id": "posix-dirfd-v1",
                "location_migration_state": "VERIFIED_V2",
                # Keep old columns only as inert forensic placeholders. No
                # filesystem operation may consult these values.
                "staging_path": "<LEGACY_PATH_BLOCKED>",
                "final_path": "<LEGACY_PATH_BLOCKED>",
            })
            try:
                ledger.begin(row, max_bytes=max_reserved_bytes, max_active=max_active_uploads)
            except Exception:
                with work.parent(staging_parent, create=False) as staging_fd:
                    work.unlink_regular(staging_fd, staging_leaf, created_identity)
                    work.flush_directory(staging_fd)
                raise

        return {"upload_id": upload_id, "state": "UPLOADING",
                "chunk_size": row["chunk_size"], "chunk_count": row["chunk_count"]}
