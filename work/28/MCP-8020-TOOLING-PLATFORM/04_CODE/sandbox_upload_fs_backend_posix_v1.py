"""POSIX handle-relative filesystem backend prototype for Work28 uploads.

ISOLATED PROTOTYPE: not integrated into SandboxBinaryUploadService.
Requires a pre-provisioned, trusted Sandbox root whose parent permissions prevent
untrusted rename/replacement of Work directories. Windows is deliberately denied.
"""
from __future__ import annotations

import os
import stat
from contextlib import contextmanager
from typing import Iterator


class FilesystemBackendUnavailable(RuntimeError):
    pass


class FilesystemObjectRejected(RuntimeError):
    pass


def _require_posix_dirfd() -> None:
    required = (os.open, os.mkdir, os.stat, os.unlink, os.link)
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        raise FilesystemBackendUnavailable("POSIX no-follow dir_fd backend unavailable")
    if any(fn not in os.supports_dir_fd for fn in required):
        raise FilesystemBackendUnavailable("required dir_fd operation unavailable")
    if os.stat not in os.supports_follow_symlinks:
        raise FilesystemBackendUnavailable("no-follow stat unavailable")


def _parts(relative: str) -> tuple[str, ...]:
    if not isinstance(relative, str) or not relative or relative.startswith("/") or "\\" in relative or "\x00" in relative:
        raise FilesystemObjectRejected("path must be a non-empty relative POSIX path")
    parts = tuple(relative.split("/"))
    if any(p in ("", ".", "..") or ":" in p for p in parts):
        raise FilesystemObjectRejected("invalid path component")
    return parts


def _open_absolute_directory(path: str) -> tuple[int, list[tuple[int, str, int, tuple[int, int]]]]:
    """Open an absolute directory without symlinks and retain every ancestor binding.

    Each chain entry holds (parent_fd, child_name, child_fd, child_identity).
    Keeping parent descriptors lets operations detect rename/replacement of any
    configured-root path component instead of trusting a pinned final inode only.
    """
    if not os.path.isabs(path):
        raise FilesystemObjectRejected("Sandbox root must be absolute")
    current = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    chain: list[tuple[int, str, int, tuple[int, int]]] = []
    try:
        for component in (p for p in path.split("/") if p):
            parent_fd = os.dup(current)
            try:
                nxt = os.open(
                    component,
                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                    dir_fd=current,
                )
            except Exception:
                os.close(parent_fd)
                raise
            st = os.fstat(nxt)
            if not stat.S_ISDIR(st.st_mode):
                os.close(nxt)
                os.close(parent_fd)
                raise FilesystemObjectRejected("Sandbox ancestor is not a directory")
            chain.append((parent_fd, component, nxt, (st.st_dev, st.st_ino)))
            # Keep the previous child descriptor: it is the parent anchor for
            # this link and is also retained as the preceding chain entry.
            current = nxt
        return current, chain
    except Exception:
        os.close(current)
        for parent_fd, _name, child_fd, _identity in chain:
            try:
                os.close(parent_fd)
            finally:
                if child_fd != current:
                    try:
                        os.close(child_fd)
                    except OSError:
                        pass
        raise

class PosixHandleBackend:
    """All object access is relative to retained directory descriptors."""

    def __init__(self, sandbox_root: str):
        _require_posix_dirfd()
        self._root_fd, self._ancestor_chain = _open_absolute_directory(os.path.abspath(sandbox_root))
        try:
            root_stat = os.fstat(self._root_fd)
            self._verify_trusted_directory(self._root_fd, require_owner=True)
            self.root_identity = (root_stat.st_dev, root_stat.st_ino)
            self._closed = False
            self._revalidate_root_chain()
        except Exception:
            os.close(self._root_fd)
            for parent_fd, _name, child_fd, _identity in self._ancestor_chain:
                os.close(parent_fd)
                if child_fd != self._root_fd:
                    os.close(child_fd)
            raise

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            os.close(self._root_fd)
            for parent_fd, _name, child_fd, _identity in self._ancestor_chain:
                os.close(parent_fd)
                if child_fd != self._root_fd:
                    os.close(child_fd)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _revalidate_root_chain(self) -> None:
        """Fail closed if any configured-root ancestor was renamed or replaced."""
        for parent_fd, child_name, child_fd, expected in self._ancestor_chain:
            parent_stat = os.fstat(parent_fd)
            child_stat = os.fstat(child_fd)
            if not stat.S_ISDIR(parent_stat.st_mode) or not stat.S_ISDIR(child_stat.st_mode):
                raise FilesystemObjectRejected("Sandbox ancestor chain is no longer a directory")
            if (child_stat.st_dev, child_stat.st_ino) != expected:
                raise FilesystemObjectRejected("retained Sandbox ancestor identity changed")
            try:
                named = os.stat(child_name, dir_fd=parent_fd, follow_symlinks=False)
            except OSError as exc:
                raise FilesystemObjectRejected("Sandbox ancestor path binding is unavailable") from exc
            if (not stat.S_ISDIR(named.st_mode)
                    or (named.st_dev, named.st_ino) != expected):
                raise FilesystemObjectRejected("Sandbox ancestor path was renamed or replaced")

    def _check(self):
        if self._closed:
            raise FilesystemBackendUnavailable("backend is closed")
        self._revalidate_root_chain()

    @staticmethod
    def _verify_dir(fd: int) -> None:
        if not stat.S_ISDIR(os.fstat(fd).st_mode):
            raise FilesystemObjectRejected("opened object is not a directory")

    @staticmethod
    def _verify_trusted_directory(fd: int, *, require_owner: bool) -> None:
        st = os.fstat(fd)
        if not stat.S_ISDIR(st.st_mode):
            raise FilesystemObjectRejected("opened object is not a directory")
        if require_owner and st.st_uid != os.geteuid():
            raise FilesystemObjectRejected("directory is not owned by the service account")
        if st.st_mode & 0o022:
            raise FilesystemObjectRejected("directory is writable by group or others")

    @staticmethod
    def _verify_regular(fd: int) -> tuple[int, int]:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise FilesystemObjectRejected("opened object is not a regular file")
        return st.st_dev, st.st_ino

    @contextmanager
    def work_dir(self, work_id: str, *, create: bool = False) -> Iterator[int]:
        self._check()
        (name,) = _parts(work_id)
        if create:
            try:
                os.mkdir(name, 0o700, dir_fd=self._root_fd)
            except FileExistsError:
                pass
        fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=self._root_fd)
        try:
            self._verify_trusted_directory(fd, require_owner=True)
            yield fd
        finally:
            os.close(fd)

    @staticmethod
    def ensure_child_dir(parent_fd: int, name: str, mode: int = 0o700) -> int:
        (component,) = _parts(name)
        created = False
        try:
            os.mkdir(component, mode, dir_fd=parent_fd)
            created = True
        except FileExistsError:
            pass
        if created:
            # Persist the new directory entry in its parent before callers
            # create durable descendants or publish files beneath it.
            os.fsync(parent_fd)
        fd = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent_fd)
        try:
            PosixHandleBackend._verify_trusted_directory(fd, require_owner=True)
            return fd
        except Exception:
            os.close(fd)
            raise

    @staticmethod
    @contextmanager
    def parent_dir(work_fd: int, relative_parent: str, *, create: bool = False) -> Iterator[int]:
        current = os.dup(work_fd)
        try:
            for component in _parts(relative_parent):
                if create:
                    nxt = PosixHandleBackend.ensure_child_dir(current, component)
                else:
                    nxt = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=current)
                    PosixHandleBackend._verify_dir(nxt)
                os.close(current)
                current = nxt
            yield current
        finally:
            os.close(current)

    @staticmethod
    def create_exclusive(parent_fd: int, name: str, mode: int = 0o600) -> tuple[int, tuple[int, int]]:
        parts = _parts(name)
        if len(parts) != 1:
            raise FilesystemObjectRejected("leaf name required")
        leaf = parts[0]
        fd = os.open(leaf, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode, dir_fd=parent_fd)
        try:
            identity = PosixHandleBackend._verify_regular(fd)
            return fd, identity
        except Exception:
            os.close(fd)
            raise

    @staticmethod
    def open_regular(parent_fd: int, name: str, flags: int = os.O_RDONLY) -> tuple[int, tuple[int, int]]:
        (leaf,) = _parts(name)
        fd = os.open(leaf, flags | os.O_NOFOLLOW, dir_fd=parent_fd)
        try:
            identity = PosixHandleBackend._verify_regular(fd)
            return fd, identity
        except Exception:
            os.close(fd)
            raise

    @staticmethod
    def verify_identity(fd: int, expected: tuple[int, int]) -> None:
        if PosixHandleBackend._verify_regular(fd) != expected:
            raise FilesystemObjectRejected("file identity changed")

    @staticmethod
    def link_no_replace(source_dir_fd: int, source_name: str,
                        destination_dir_fd: int, destination_name: str) -> None:
        (src,) = _parts(source_name)
        (dst,) = _parts(destination_name)
        # link() is atomic no-replace: EEXIST is propagated, never overwritten.
        os.link(src, dst, src_dir_fd=source_dir_fd, dst_dir_fd=destination_dir_fd,
                follow_symlinks=False)

    @staticmethod
    def unlink_file(parent_fd: int, name: str) -> None:
        (leaf,) = _parts(name)
        st = os.stat(leaf, dir_fd=parent_fd, follow_symlinks=False)
        if not stat.S_ISREG(st.st_mode):
            raise FilesystemObjectRejected("refusing to unlink non-regular object")
        os.unlink(leaf, dir_fd=parent_fd)

    @staticmethod
    def fsync_dir(dir_fd: int) -> None:
        os.fsync(dir_fd)
