"""Handle-oriented POSIX upload adapter (isolated; not wired into service).

All upload object operations use retained directory descriptors. The configured
Sandbox root and separately provisioned lock directory must be protected so
untrusted principals cannot rename or replace them. Windows is unsupported.
"""
from __future__ import annotations

import fcntl
import hashlib
import os
import stat
from contextlib import contextmanager
from typing import Iterator

from sandbox_upload_fs_backend_posix_v1 import (
    FilesystemObjectRejected,
    PosixHandleBackend,
    _parts,
)


class PosixUploadFilesystemAdapter:
    """Small adapter boundary for a single POSIX Sandbox root."""

    def __init__(self, sandbox_root: str):
        self._backend = PosixHandleBackend(sandbox_root)
        self._closed = False

    def close(self) -> None:
        if not self._closed:
            self._backend.close()
            self._closed = True

    def __enter__(self):
        if self._closed:
            raise RuntimeError("adapter is closed")
        return self

    def __exit__(self, *_):
        self.close()

    @contextmanager
    def work(self, work_id: str, *, create: bool = False) -> Iterator["PosixWorkHandle"]:
        if self._closed:
            raise RuntimeError("adapter is closed")
        with self._backend.work_dir(work_id, create=create) as work_fd:
            yield PosixWorkHandle(work_fd)


class PosixWorkHandle:
    """Borrowed Work directory handle; valid only inside adapter.work()."""

    def __init__(self, work_fd: int):
        self._work_fd = work_fd

    @contextmanager
    def parent(self, relative_parent: str, *, create: bool = False) -> Iterator[int]:
        if relative_parent in ("", "."):
            fd = os.dup(self._work_fd)
            try:
                yield fd
            finally:
                os.close(fd)
            return
        current = os.dup(self._work_fd)
        try:
            for component in _parts(relative_parent):
                if create:
                    nxt = PosixHandleBackend.ensure_child_dir(current, component)
                else:
                    nxt = os.open(
                        component,
                        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                        dir_fd=current,
                    )
                    PosixHandleBackend._verify_trusted_directory(
                        nxt, require_owner=True
                    )
                os.close(current)
                current = nxt
            borrowed = os.dup(current)
            try:
                yield borrowed
            finally:
                os.close(borrowed)
        finally:
            os.close(current)

    @staticmethod
    def _leaf(leaf: str) -> str:
        (name,) = _parts(leaf)
        return name

    def create_exclusive(self, parent_fd: int, leaf: str, mode: int = 0o600):
        return PosixHandleBackend.create_exclusive(parent_fd, self._leaf(leaf), mode)

    def open_regular(
        self,
        parent_fd: int,
        leaf: str,
        flags: int = os.O_RDONLY,
        *,
        expected_identity: tuple[int, int] | None = None,
    ):
        if flags & (os.O_CREAT | os.O_EXCL | os.O_TRUNC):
            raise ValueError("open_regular does not permit create, exclusive, or truncate flags")
        fd, identity = PosixHandleBackend.open_regular(
            parent_fd, self._leaf(leaf), flags
        )
        try:
            if expected_identity is not None and identity != expected_identity:
                raise FilesystemObjectRejected("file identity changed")
            return fd, identity
        except Exception:
            os.close(fd)
            raise

    @staticmethod
    def verify_identity(file_fd: int, expected_identity: tuple[int, int]) -> None:
        PosixHandleBackend.verify_identity(file_fd, expected_identity)

    @staticmethod
    def read_at(file_fd: int, offset: int, length: int, *, max_bytes: int) -> bytes:
        PosixHandleBackend._verify_regular(file_fd)
        if offset < 0 or length < 0 or max_bytes < 0 or length > max_bytes:
            raise ValueError("read range exceeds configured bounds")
        data = os.pread(file_fd, length, offset)
        if len(data) > max_bytes:
            raise FilesystemObjectRejected("read exceeded configured bound")
        return data

    @staticmethod
    def write_at(file_fd: int, offset: int, data: bytes, *, max_bytes: int) -> int:
        PosixHandleBackend._verify_regular(file_fd)
        if offset < 0 or not isinstance(data, bytes) or max_bytes < 0 or len(data) > max_bytes:
            raise ValueError("write range exceeds configured bounds")
        written = 0
        while written < len(data):
            count = os.pwrite(file_fd, data[written:], offset + written)
            if count <= 0:
                raise OSError("short write made no progress")
            written += count
        return written

    @staticmethod
    def digest_fd(file_fd: int, *, max_bytes: int, chunk_size: int = 1024 * 1024) -> tuple[str, int]:
        PosixHandleBackend._verify_regular(file_fd)
        if max_bytes < 0 or chunk_size <= 0:
            raise ValueError("invalid digest bounds")
        digest = hashlib.sha256()
        offset = 0
        while True:
            remaining = max_bytes - offset
            if remaining < 0:
                raise FilesystemObjectRejected("file exceeds digest bound")
            block = os.pread(file_fd, min(chunk_size, remaining + 1), offset)
            if not block:
                return digest.hexdigest(), offset
            if len(block) > remaining:
                raise FilesystemObjectRejected("file exceeds digest bound")
            digest.update(block)
            offset += len(block)

    @staticmethod
    def enumerate_regular(directory_fd: int) -> list[tuple[str, tuple[int, int], int]]:
        PosixHandleBackend._verify_trusted_directory(directory_fd, require_owner=True)
        entries = []
        for name in sorted(os.listdir(directory_fd)):
            (leaf,) = _parts(name)
            info = os.stat(leaf, dir_fd=directory_fd, follow_symlinks=False)
            if not stat.S_ISREG(info.st_mode):
                raise FilesystemObjectRejected(
                    f"unsupported or non-regular directory entry: {leaf}"
                )
            entries.append((leaf, (info.st_dev, info.st_ino), info.st_size))
        return entries

    @staticmethod
    @contextmanager
    def lock_upload(lock_directory_fd: int, upload_id: str) -> Iterator[None]:
        """Cross-process lock with durable, persistent lock-file identity.

        The caller must supply a retained descriptor to a separately provisioned,
        service-owned lock directory. A newly created directory entry is fsynced
        before this function relies on its inode for serialization. Lock files
        are never unlinked: unlinking can split waiters across inodes.
        """
        PosixHandleBackend._verify_trusted_directory(
            lock_directory_fd, require_owner=True
        )
        if not isinstance(upload_id, str) or not upload_id or len(upload_id) > 256:
            raise ValueError("invalid upload id")
        lock_name = hashlib.sha256(upload_id.encode("utf-8")).hexdigest() + ".lock"
        flags = os.O_RDWR | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)

        # O_EXCL distinguishes the creator without a racy exists/stat precheck.
        try:
            fd = os.open(
                lock_name, flags | os.O_CREAT | os.O_EXCL,
                0o600, dir_fd=lock_directory_fd,
            )
            created = True
        except FileExistsError:
            fd = os.open(lock_name, flags, dir_fd=lock_directory_fd)
            created = False

        try:
            PosixHandleBackend._verify_regular(fd)
            opened = os.fstat(fd)
            if opened.st_uid != os.geteuid() or opened.st_mode & 0o077:
                raise FilesystemObjectRejected(
                    "lock file ownership or mode is not trusted"
                )
            opened_identity = (opened.st_dev, opened.st_ino)

            # Flush on every open, not only the creator: another process may
            # open the newly created entry before its creator reaches fsync.
            # Every participant therefore establishes directory-entry
            # durability before it can enter the critical section.
            os.fsync(lock_directory_fd)

            # Confirm the directory entry still names the opened inode. The
            # lock root must remain protected against untrusted rename/replace
            # (a separate F01 deployment/ancestry requirement).
            named = os.stat(
                lock_name, dir_fd=lock_directory_fd, follow_symlinks=False
            )
            if (not stat.S_ISREG(named.st_mode)
                    or (named.st_dev, named.st_ino) != opened_identity):
                raise FilesystemObjectRejected(
                    "lock directory entry identity differs from opened file"
                )

            fcntl.flock(fd, fcntl.LOCK_EX)
            try:
                # Recheck after acquiring the lock so a replaced entry fails
                # closed before the caller enters its critical section.
                named = os.stat(
                    lock_name, dir_fd=lock_directory_fd, follow_symlinks=False
                )
                if (not stat.S_ISREG(named.st_mode)
                        or (named.st_dev, named.st_ino) != opened_identity):
                    raise FilesystemObjectRejected(
                        "lock entry changed while acquiring serialization"
                    )
                PosixHandleBackend._verify_regular(fd)
                current = os.fstat(fd)
                if ((current.st_dev, current.st_ino) != opened_identity
                        or current.st_uid != os.geteuid()
                        or current.st_mode & 0o077):
                    raise FilesystemObjectRejected(
                        "opened lock identity or permissions changed"
                    )
                yield
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    @staticmethod
    def truncate_fd(file_fd: int, size: int) -> None:
        PosixHandleBackend._verify_regular(file_fd)
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ValueError("invalid truncate size")
        os.ftruncate(file_fd, size)

    @staticmethod
    def flush_file(file_fd: int) -> None:
        PosixHandleBackend._verify_regular(file_fd)
        os.fsync(file_fd)

    @staticmethod
    def flush_directory(directory_fd: int) -> None:
        PosixHandleBackend._verify_dir(directory_fd)
        os.fsync(directory_fd)

    @staticmethod
    def promote_no_replace(
        source_parent_fd: int,
        source_leaf: str,
        source_identity: tuple[int, int],
        destination_parent_fd: int,
        destination_leaf: str,
    ) -> tuple[int, int]:
        """Atomically create destination without overwrite, then verify identity."""
        src = PosixWorkHandle._leaf(source_leaf)
        dst = PosixWorkHandle._leaf(destination_leaf)
        before = os.stat(src, dir_fd=source_parent_fd, follow_symlinks=False)
        if not stat.S_ISREG(before.st_mode):
            raise FilesystemObjectRejected("staging entry is not a regular file")
        if (before.st_dev, before.st_ino) != source_identity:
            raise FilesystemObjectRejected("staging entry identity changed")
        os.link(
            src,
            dst,
            src_dir_fd=source_parent_fd,
            dst_dir_fd=destination_parent_fd,
            follow_symlinks=False,
        )
        published = os.stat(dst, dir_fd=destination_parent_fd, follow_symlinks=False)
        identity = (published.st_dev, published.st_ino)
        if not stat.S_ISREG(published.st_mode) or identity != source_identity:
            raise FilesystemObjectRejected("published entry identity mismatch")
        os.fsync(destination_parent_fd)
        return identity

    @staticmethod
    def unlink_regular(
        parent_fd: int, leaf: str, expected_identity: tuple[int, int]
    ) -> None:
        name = PosixWorkHandle._leaf(leaf)
        current = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        if not stat.S_ISREG(current.st_mode):
            raise FilesystemObjectRejected("refusing to unlink non-regular entry")
        if (current.st_dev, current.st_ino) != expected_identity:
            raise FilesystemObjectRejected("entry identity changed before unlink")
        os.unlink(name, dir_fd=parent_fd)
        os.fsync(parent_fd)
