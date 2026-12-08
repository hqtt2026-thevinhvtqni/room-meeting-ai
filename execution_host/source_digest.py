from __future__ import annotations

import hashlib
import os
import stat
from pathlib import Path


class WorkspaceDigestError(RuntimeError):
    pass


_EXCLUDED_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}


def workspace_source_sha256(root: str | Path, *, max_file_bytes: int = 256 * 1024 * 1024) -> str:
    """Hash a deterministic workspace source manifest.

    Manifest format: sorted UTF-8 relative POSIX path, NUL, decimal byte length,
    NUL, raw file bytes, NUL. Git metadata and Python/tool caches are excluded.
    Symlinks, Windows reparse points, non-regular files and oversized files fail
    closed. This is a preflight content binding, not a handle-based TOCTOU guard.
    """
    base = Path(root)
    try:
        base_stat = base.lstat()
    except OSError as exc:
        raise WorkspaceDigestError("workspace_unreadable") from exc
    if stat.S_ISLNK(base_stat.st_mode) or not stat.S_ISDIR(base_stat.st_mode):
        raise WorkspaceDigestError("workspace_root_not_plain_directory")
    if getattr(base_stat, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
        raise WorkspaceDigestError("workspace_root_reparse_point")

    base = base.resolve(strict=True)
    digest = hashlib.sha256()
    files: list[Path] = []
    directory_snapshot: dict[Path, tuple[int, int]] = {}
    def walk_error(_error):
        raise WorkspaceDigestError("workspace_directory_unreadable")
    for current, dirs, names in os.walk(base, topdown=True, onerror=walk_error, followlinks=False):
        current_path = Path(current)
        try:
            current_info = current_path.stat()
        except OSError as exc:
            raise WorkspaceDigestError("workspace_directory_unreadable") from exc
        directory_snapshot[current_path] = (current_info.st_mtime_ns, current_info.st_ino)
        kept_dirs = []
        for name in sorted(dirs):
            child = current_path / name
            try:
                info = child.lstat()
            except OSError as exc:
                raise WorkspaceDigestError("workspace_entry_unreadable") from exc
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                raise WorkspaceDigestError("workspace_link_or_reparse_point")
            if not stat.S_ISDIR(info.st_mode):
                raise WorkspaceDigestError("workspace_non_directory_entry")
            if name in _EXCLUDED_DIRS:
                continue
            kept_dirs.append(name)
        dirs[:] = kept_dirs
        for name in sorted(names):
            child = current_path / name
            try:
                info = child.lstat()
            except OSError as exc:
                raise WorkspaceDigestError("workspace_entry_unreadable") from exc
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                raise WorkspaceDigestError("workspace_link_or_reparse_point")
            if not stat.S_ISREG(info.st_mode):
                raise WorkspaceDigestError("workspace_non_regular_file")
            if info.st_size > max_file_bytes:
                raise WorkspaceDigestError("workspace_file_too_large")
            files.append(child)

    for path in sorted(files, key=lambda p: p.relative_to(base).as_posix().encode("utf-8")):
        relative = path.relative_to(base).as_posix().encode("utf-8")
        try:
            before = path.stat()
            with path.open("rb") as stream:
                data = stream.read(max_file_bytes + 1)
            after = path.stat()
        except OSError as exc:
            raise WorkspaceDigestError("workspace_file_unreadable") from exc
        if len(data) > max_file_bytes:
            raise WorkspaceDigestError("workspace_file_too_large")
        if (
            before.st_size != after.st_size
            or before.st_mtime_ns != after.st_mtime_ns
            or len(data) != after.st_size
        ):
            raise WorkspaceDigestError("workspace_changed_during_digest")
        digest.update(relative)
        digest.update(b"\0")
        digest.update(str(len(data)).encode("ascii"))
        digest.update(b"\0")
        digest.update(data)
        digest.update(b"\0")
    return digest.hexdigest()
