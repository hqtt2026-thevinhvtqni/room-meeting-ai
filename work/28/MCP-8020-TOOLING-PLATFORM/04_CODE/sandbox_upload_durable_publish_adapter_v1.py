"""Handle-only durable publication bridge for Work 28.

Isolated integration candidate; active MCP service is not wired to it.
Requires provisioned POSIX Sandbox root and separately protected lock-dir FD.
No OS permission changes are performed. Windows is unsupported.
"""
from __future__ import annotations

import re
from contextlib import ExitStack
from dataclasses import dataclass
from typing import Callable

from sandbox_upload_posix_adapter_v1 import PosixUploadFilesystemAdapter, PosixWorkHandle
from sandbox_upload_durable_publish_v1 import publish_durable, PublishResult


class AdapterPublishError(RuntimeError):
    pass


def _relative_parts(value: str) -> tuple[str, str]:
    if not isinstance(value, str) or not value or value.startswith(("/", "\\\\")):
        raise AdapterPublishError("path must be a nonempty Work-relative path")
    if "\\\\" in value or ":" in value or "\\x00" in value:
        raise AdapterPublishError("path contains unsupported separator or drive syntax")
    parts = value.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise AdapterPublishError("path contains empty, dot or traversal component")
    if any(not re.fullmatch(r"[A-Za-z0-9._ -]{1,255}", part) for part in parts):
        raise AdapterPublishError("path contains unsupported component characters")
    return "/".join(parts[:-1]), parts[-1]


@dataclass(frozen=True)
class PublishPlan:
    """Fresh ledger-derived plan produced under the upload lock after Core auth."""
    work_id: str
    staging_relative: str
    destination_relative: str
    staging_identity: tuple[int, int]
    expected_sha256: str
    expected_bytes: int
    persist_finalizing: Callable[[], None]
    persist_published_identity: Callable[[tuple[int, int], str, int], None]
    persist_completed: Callable[[tuple[int, int], str, int], None]


class _Backend:
    def __init__(self, work: PosixWorkHandle):
        self.work = work

    def open_regular(self, parent_fd, leaf, flags, *, expected_identity):
        return self.work.open_regular(parent_fd, leaf, flags, expected_identity=expected_identity)

    def digest_fd(self, file_fd, *, max_bytes, chunk_size=1024 * 1024):
        return PosixWorkHandle.digest_fd(file_fd, max_bytes=max_bytes, chunk_size=chunk_size)

    def flush_file(self, file_fd):
        PosixWorkHandle.flush_file(file_fd)

    def promote_no_replace(self, source_parent_fd, source_leaf, source_identity,
                           destination_parent_fd, destination_leaf):
        return PosixWorkHandle.promote_no_replace(
            source_parent_fd, source_leaf, source_identity,
            destination_parent_fd, destination_leaf)

    def flush_directory(self, directory_fd):
        PosixWorkHandle.flush_directory(directory_fd)

    def unlink_regular(self, parent_fd, leaf, expected_identity):
        PosixWorkHandle.unlink_regular(parent_fd, leaf, expected_identity)


def publish_in_work(
    *, adapter: PosixUploadFilesystemAdapter, lock_directory_fd: int,
    upload_id: str, resolve_and_authorize: Callable[[], PublishPlan],
) -> PublishResult:
    """Resolve current ledger row + Core grant while holding stable upload lock.

    resolve_and_authorize MUST reread the ledger, validate V2 metadata/state,
    perform fresh Core grant/revocation-epoch authorization, and return a plan
    based only on that fresh row. It raises on any mismatch/denial. The lock
    spans resolution, FINALIZING, publication, readback, cleanup and COMPLETED.
    """
    if not isinstance(upload_id, str) or not upload_id or len(upload_id) > 256:
        raise AdapterPublishError("invalid upload id")

    with PosixWorkHandle.lock_upload(lock_directory_fd, upload_id):
        plan = resolve_and_authorize()
        if not isinstance(plan, PublishPlan):
            raise AdapterPublishError("resolver must return a PublishPlan")
        src_parent, src_leaf = _relative_parts(plan.staging_relative)
        dst_parent, dst_leaf = _relative_parts(plan.destination_relative)
        if plan.staging_relative == plan.destination_relative:
            raise AdapterPublishError("staging and destination must differ")

        with adapter.work(plan.work_id, create=False) as work:
            with ExitStack() as stack:
                src_fd = stack.enter_context(work.parent(src_parent, create=False))
                dst_fd = stack.enter_context(work.parent(dst_parent, create=False))
                return publish_durable(
                    backend=_Backend(work),
                    staging_parent_fd=src_fd,
                    staging_leaf=src_leaf,
                    staging_identity=plan.staging_identity,
                    destination_parent_fd=dst_fd,
                    destination_leaf=dst_leaf,
                    expected_sha256=plan.expected_sha256,
                    expected_bytes=plan.expected_bytes,
                    persist_finalizing=plan.persist_finalizing,
                    persist_published_identity=plan.persist_published_identity,
                    persist_completed=plan.persist_completed,
                )
