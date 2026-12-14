"""Durable, handle-only upload publication primitive for Work 28.

This module is an integration candidate, not a registered/live service.
All filesystem access is delegated to the retained-handle POSIX adapter.
Windows remains denied until its native handle backend exists.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Protocol


class DurablePublishError(RuntimeError):
    pass


class UploadBackend(Protocol):
    def open_regular(self, parent_fd: int, leaf: str, flags: int = ...,
                     *, expected_identity: tuple[int, int] | None = ...) -> tuple[int, tuple[int, int]]: ...
    def digest_fd(self, file_fd: int, *, max_bytes: int,
                   chunk_size: int = ...) -> tuple[str, int]: ...
    def flush_file(self, file_fd: int) -> None: ...
    def promote_no_replace(self, source_parent_fd: int, source_leaf: str,
                           source_identity: tuple[int, int],
                           destination_parent_fd: int, destination_leaf: str) -> tuple[int, int]: ...
    def flush_directory(self, directory_fd: int) -> None: ...
    def unlink_regular(self, parent_fd: int, leaf: str,
                       expected_identity: tuple[int, int]) -> None: ...


@dataclass(frozen=True)
class PublishResult:
    sha256: str
    byte_count: int
    final_identity: tuple[int, int]
    readback_verified: bool


def _close(fd: int) -> None:
    import os
    os.close(fd)


def _digest_open_file(backend: UploadBackend, parent_fd: int, leaf: str,
                      identity: tuple[int, int], max_bytes: int) -> tuple[str, int, tuple[int, int]]:
    import os
    fd, actual_identity = backend.open_regular(parent_fd, leaf, os.O_RDONLY,
                                               expected_identity=identity)
    try:
        digest, size = backend.digest_fd(fd, max_bytes=max_bytes)
        return digest, size, actual_identity
    finally:
        _close(fd)


def publish_durable(
    *,
    backend: UploadBackend,
    staging_parent_fd: int,
    staging_leaf: str,
    staging_identity: tuple[int, int],
    destination_parent_fd: int,
    destination_leaf: str,
    expected_sha256: str,
    expected_bytes: int,
    persist_finalizing,
    persist_published_identity,
    persist_completed,
) -> PublishResult:
    """Publish no-replace and mark COMPLETED only after durable readback.

    Callback contract:
      persist_finalizing() durably records FINALIZING + expected digest/size.
      persist_published_identity(final_identity, digest, size) durably binds the
        verified destination inode while the session remains FINALIZING.
      persist_completed(final_identity, digest, size) durably records COMPLETED
        only after staging unlink and parent flush.
    Caller must hold the persistent per-upload lock and have already authorized
    this operation against the current Core grant/revocation epoch.
    """
    if (not isinstance(expected_sha256, str) or len(expected_sha256) != 64
            or any(c not in "0123456789abcdef" for c in expected_sha256)):
        raise DurablePublishError("invalid expected SHA-256")
    if isinstance(expected_bytes, bool) or not isinstance(expected_bytes, int) or expected_bytes < 0:
        raise DurablePublishError("invalid expected byte count")

    import os
    source_fd, opened_identity = backend.open_regular(
        staging_parent_fd, staging_leaf, os.O_RDONLY,
        expected_identity=staging_identity,
    )
    try:
        backend.flush_file(source_fd)
        digest, size = backend.digest_fd(source_fd, max_bytes=expected_bytes)
        if opened_identity != staging_identity:
            raise DurablePublishError("staging identity changed")
        if size != expected_bytes or digest != expected_sha256:
            raise DurablePublishError("staging digest or byte count mismatch")
    finally:
        _close(source_fd)

    # Persist intent before the externally visible destination link.
    persist_finalizing()
    backend.flush_directory(staging_parent_fd)

    try:
        final_identity = backend.promote_no_replace(
            staging_parent_fd, staging_leaf, staging_identity,
            destination_parent_fd, destination_leaf,
        )
    except FileExistsError as exc:
        raise DurablePublishError("destination exists; refusing overwrite") from exc

    # Directory entry durability precedes any COMPLETED ledger state.
    backend.flush_directory(destination_parent_fd)
    final_digest, final_size, readback_identity = _digest_open_file(
        backend, destination_parent_fd, destination_leaf,
        final_identity, expected_bytes,
    )
    if (readback_identity != staging_identity or final_identity != staging_identity
            or final_size != expected_bytes or final_digest != expected_sha256):
        raise DurablePublishError("published destination readback mismatch")

    # Bind the exact destination inode in durable ledger state before removing
    # the staging name. A crash after unlink must never leave an unbound target.
    persist_published_identity(final_identity, final_digest, final_size)

    # Cleanup is identity-checked. A crash before this point leaves a recoverable
    # source+destination pair; a crash after it leaves a ledger-bound destination.
    backend.unlink_regular(staging_parent_fd, staging_leaf, staging_identity)
    backend.flush_directory(staging_parent_fd)

    persist_completed(final_identity, final_digest, final_size)
    return PublishResult(final_digest, final_size, final_identity, True)


def inspect_recovery_destination(
    *, backend: UploadBackend, destination_parent_fd: int,
    destination_leaf: str, expected_sha256: str, expected_bytes: int,
    known_final_identity: tuple[int, int] | None = None,
) -> PublishResult | None:
    """Return verified published object for idempotent recovery, else None.

    File-not-found means publication did not leave a destination. Any identity,
    size or digest mismatch is a hard block, never auto-repair.
    """
    import os
    try:
        fd, identity = backend.open_regular(
            destination_parent_fd, destination_leaf, os.O_RDONLY,
            expected_identity=known_final_identity,
        )
    except FileNotFoundError:
        return None
    try:
        digest, size = backend.digest_fd(fd, max_bytes=expected_bytes)
    finally:
        _close(fd)
    if size != expected_bytes or digest != expected_sha256:
        raise DurablePublishError("recovery destination exists but does not match ledger")
    return PublishResult(digest, size, identity, True)
