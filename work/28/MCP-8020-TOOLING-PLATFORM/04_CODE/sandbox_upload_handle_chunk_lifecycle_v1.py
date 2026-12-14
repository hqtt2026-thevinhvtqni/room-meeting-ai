"""Handle-only chunk writer for Work 28 F02.

Isolated candidate. Caller must hold the same stable per-upload lock used by
finalize/abort/recovery and supply a fresh ledger row authorized by Core.
The writer never resolves a pathname or opens a file by pathname.
"""
from __future__ import annotations
import hashlib
import os


class HandleChunkError(RuntimeError):
    pass


def write_chunk_locked(*, adapter, upload_id: str, chunk_index: int,
                       payload: bytes, lock_directory_fd: int,
                       load_and_authorize, ledger, max_chunk_bytes: int):
    """Persist one contiguous chunk under the shared upload lock."""
    if not isinstance(payload, bytes) or not payload:
        raise HandleChunkError("chunk payload must be nonempty bytes")
    if len(payload) > max_chunk_bytes:
        raise HandleChunkError("chunk exceeds configured bound")
    if isinstance(chunk_index, bool) or not isinstance(chunk_index, int) or chunk_index < 0:
        raise HandleChunkError("invalid chunk index")
    digest = hashlib.sha256(payload).hexdigest()

    from sandbox_upload_posix_adapter_v1 import PosixWorkHandle
    from sandbox_upload_ledger_v2_migration import validate_v2_location

    with PosixWorkHandle.lock_upload(lock_directory_fd, upload_id):
        row = load_and_authorize()
        if not row or row.get("upload_id") != upload_id:
            raise HandleChunkError("fresh authorized ledger row is required")
        if row.get("state") != "UPLOADING":
            raise HandleChunkError("upload is not in UPLOADING state")
        parent, leaf, _, _, identity = validate_v2_location(row)
        offset = row.get("received_bytes")
        next_index = row.get("next_index")
        expected_bytes = row.get("expected_bytes")
        chunk_count = row.get("chunk_count")
        numeric = (offset, next_index, expected_bytes, chunk_count)
        if any(isinstance(v, bool) or not isinstance(v, int) for v in numeric):
            raise HandleChunkError("invalid upload cursor or size metadata")
        chunk_size = row.get("chunk_size")
        if (offset < 0 or next_index < 0 or expected_bytes < 0 or chunk_count < 0
                or isinstance(chunk_size, bool) or not isinstance(chunk_size, int)
                or chunk_size <= 0):
            raise HandleChunkError("invalid upload metadata")
        calculated_chunks = 0 if expected_bytes == 0 else (expected_bytes + chunk_size - 1) // chunk_size
        if chunk_count != calculated_chunks or next_index > chunk_count or offset > expected_bytes:
            raise HandleChunkError("ledger chunk cursor is inconsistent with declared size")
        if offset != min(next_index * chunk_size, expected_bytes):
            raise HandleChunkError("ledger byte cursor does not match next chunk index")

        old = ledger.get_chunk(upload_id, chunk_index)
        with adapter.work(row["sandbox_work_id"], create=False) as work:
            with work.parent(parent, create=False) as parent_fd:
                fd, opened_identity = work.open_regular(
                    parent_fd, leaf, os.O_RDWR, expected_identity=identity
                )
                try:
                    if opened_identity != identity:
                        raise HandleChunkError("staging identity mismatch")
                    if old is not None:
                        old_offset, old_length, old_digest = old
                        expected_old_length = min(chunk_size, expected_bytes - old_offset)
                        if (chunk_index >= next_index or old_offset != chunk_index * chunk_size
                                or old_length != expected_old_length
                                or old_length != len(payload) or old_digest != digest):
                            raise HandleChunkError("chunk replay differs from durable ledger")
                        existing = work.read_at(fd, old_offset, old_length, max_bytes=max_chunk_bytes)
                        if len(existing) != old_length or hashlib.sha256(existing).hexdigest() != old_digest:
                            raise HandleChunkError("durable chunk bytes do not match ledger")
                        return "REPLAY_IDENTICAL"

                    if chunk_index != next_index or chunk_index >= chunk_count:
                        raise HandleChunkError("chunk is not the exact next declared index")
                    expected_length = min(chunk_size, expected_bytes - offset)
                    if len(payload) != expected_length:
                        raise HandleChunkError("chunk length differs from declared chunk geometry")

                    current_size = os.fstat(fd).st_size
                    if current_size < offset:
                        raise HandleChunkError("staging file is shorter than committed ledger cursor")
                    if current_size != offset:
                        work.truncate_fd(fd, offset)
                        work.flush_file(fd)
                    written = work.write_at(fd, offset, payload, max_bytes=max_chunk_bytes)
                    if written != len(payload):
                        raise HandleChunkError("short chunk write")
                    work.flush_file(fd)
                    result = ledger.accept_chunk(upload_id, chunk_index, offset, len(payload), digest)
                    if result not in ("ACCEPTED", "REPLAY_IDENTICAL"):
                        raise HandleChunkError("ledger rejected durable chunk")
                    return result
                finally:
                    os.close(fd)
