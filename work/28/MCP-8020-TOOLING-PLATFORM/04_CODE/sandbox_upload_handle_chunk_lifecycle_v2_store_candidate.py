"""Handle-only chunk lifecycle adapter for SQLiteUploadLedgerV2 candidate.

Caller must provide fresh Core authorization under the same stable upload lock
used by finalize/abort/recovery. Not wired to MCP or active service.
"""
from __future__ import annotations

import hashlib
import os

from sandbox_upload_posix_adapter_v1 import PosixWorkHandle
from sandbox_upload_ledger_v2_migration import validate_v2_location
from sandbox_upload_verified_authority_v1 import VerifiedUploadAuthorityContext, VerifiedUploadAuthorityError


class HandleChunkV2Error(RuntimeError):
    pass


def write_chunk_locked_v2(*, adapter, upload_id: str, chunk_index: int,
                          payload: bytes, lock_directory_fd: int,
                          load_and_authorize, ledger,
                          max_chunk_bytes: int):
    if not isinstance(payload, bytes) or not payload:
        raise HandleChunkV2Error("chunk payload must be nonempty bytes")
    if isinstance(max_chunk_bytes, bool) or not isinstance(max_chunk_bytes, int) or max_chunk_bytes < 1:
        raise HandleChunkV2Error("invalid chunk byte limit")
    if len(payload) > max_chunk_bytes:
        raise HandleChunkV2Error("chunk exceeds configured bound")
    if isinstance(chunk_index, bool) or not isinstance(chunk_index, int) or chunk_index < 0:
        raise HandleChunkV2Error("invalid chunk index")
    digest = hashlib.sha256(payload).hexdigest()

    with PosixWorkHandle.lock_upload(lock_directory_fd, upload_id):
        authorized = load_and_authorize()
        if not isinstance(authorized, dict) or set(authorized) != {"row", "authority_context"}:
            raise HandleChunkV2Error("Core callback must return row and immutable authority_context")
        row = authorized["row"]
        if not isinstance(row, dict):
            raise HandleChunkV2Error("Core callback must return a durable ledger row")
        current_row = ledger.get(upload_id)
        if current_row != row:
            raise HandleChunkV2Error("Core callback row is not the current locked ledger row")
        try:
            authority = VerifiedUploadAuthorityContext.from_core_result(authorized["authority_context"])
            authority.assert_matches_ledger_row(current_row)
        except VerifiedUploadAuthorityError as exc:
            raise HandleChunkV2Error("fresh Core CHUNK authority context rejected") from exc
        row = current_row
        if row.get("upload_id") != upload_id or row.get("state") != "UPLOADING":
            raise HandleChunkV2Error("fresh authorized UPLOADING ledger row is required")
        parent, leaf, _, _, identity = validate_v2_location(row)
        offset = row.get("received_bytes")
        next_index = row.get("next_index")
        expected_bytes = row.get("expected_bytes")
        chunk_size = row.get("chunk_size")
        chunk_count = row.get("chunk_count")
        numeric = (offset, next_index, expected_bytes, chunk_size, chunk_count)
        if any(isinstance(v, bool) or not isinstance(v, int) for v in numeric):
            raise HandleChunkV2Error("invalid upload cursor or size metadata")
        if offset < 0 or next_index < 0 or expected_bytes < 0 or chunk_size <= 0 or chunk_count < 0:
            raise HandleChunkV2Error("invalid upload metadata")
        calculated = 0 if expected_bytes == 0 else (expected_bytes + chunk_size - 1) // chunk_size
        if chunk_count != calculated or next_index > chunk_count or offset > expected_bytes:
            raise HandleChunkV2Error("ledger cursor differs from declared chunk geometry")
        if offset != min(next_index * chunk_size, expected_bytes):
            raise HandleChunkV2Error("ledger byte cursor is inconsistent")

        old = ledger.get_chunk(upload_id, chunk_index)
        with adapter.work(row["sandbox_work_id"], create=False) as work:
            with work.parent(parent, create=False) as parent_fd:
                fd, opened_identity = work.open_regular(
                    parent_fd, leaf, os.O_RDWR, expected_identity=identity
                )
                try:
                    if opened_identity != identity:
                        raise HandleChunkV2Error("staging identity mismatch")
                    if old is not None:
                        old_offset = old["byte_offset"]
                        old_length = old["byte_length"]
                        old_digest = old["sha256"]
                        expected_old_offset = chunk_index * chunk_size
                        expected_old_length = min(chunk_size, expected_bytes - expected_old_offset)
                        if (chunk_index >= next_index or old_offset != expected_old_offset
                                or old_length != expected_old_length or len(payload) != old_length
                                or digest != old_digest):
                            raise HandleChunkV2Error("chunk replay differs from durable ledger")
                        existing = work.read_at(fd, old_offset, old_length, max_bytes=max_chunk_bytes)
                        if len(existing) != old_length or hashlib.sha256(existing).hexdigest() != old_digest:
                            raise HandleChunkV2Error("durable bytes do not match chunk ledger")
                        return "REPLAY_IDENTICAL"

                    if chunk_index != next_index or chunk_index >= chunk_count:
                        raise HandleChunkV2Error("chunk is not the exact next declared index")
                    expected_length = min(chunk_size, expected_bytes - offset)
                    if len(payload) != expected_length:
                        raise HandleChunkV2Error("chunk length differs from fixed geometry")
                    current_size = os.fstat(fd).st_size
                    if current_size < offset:
                        raise HandleChunkV2Error("staging file shorter than committed cursor")
                    if current_size > offset:
                        # Crash after file flush but before ledger commit:
                        # truncate only the uncommitted tail under the stable lock.
                        work.truncate_fd(fd, offset)
                        work.flush_file(fd)
                    written = work.write_at(fd, offset, payload, max_bytes=max_chunk_bytes)
                    if written != len(payload):
                        raise HandleChunkV2Error("short chunk write")
                    work.flush_file(fd)
                    result = ledger.accept_chunk(upload_id, chunk_index, offset, len(payload), digest,
                                                 authority_context=authority)
                    if result != {"next_index": chunk_index + 1,
                                  "received_bytes": offset + len(payload)}:
                        raise HandleChunkV2Error("ledger returned an unexpected committed cursor")
                    return "ACCEPTED"
                finally:
                    os.close(fd)
