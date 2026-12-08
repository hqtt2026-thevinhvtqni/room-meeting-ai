from __future__ import annotations

import hashlib
import os
import stat
import unicodedata
from pathlib import Path


class WorkspaceDigestError(RuntimeError):
    pass


_EXCLUDED_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}


def _validate_windows_component_name(name: str) -> None:
    component = unicodedata.normalize("NFC", name).rstrip(" .").casefold()
    stem = component.split(".", 1)[0].upper()
    reserved = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
    numbered_device = len(stem) == 4 and stem[:3] in {"COM", "LPT"} and stem[3] in "123456789"
    superscript_device = len(stem) == 4 and stem[:3] in {"COM", "LPT"} and stem[3] in "¹²³"
    if (
        not component
        or name.endswith((" ", "."))
        or stem in reserved
        or numbered_device
        or superscript_device
    ):
        raise WorkspaceDigestError("workspace_windows_ambiguous_name")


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
    directory_snapshot: dict[Path, tuple[int, int, int]] = {}
    windows_names: dict[str, str] = {}
    def walk_error(_error):
        raise WorkspaceDigestError("workspace_directory_unreadable")
    for current, dirs, names in os.walk(base, topdown=True, onerror=walk_error, followlinks=False):
        current_path = Path(current)
        try:
            current_info = current_path.stat()
        except OSError as exc:
            raise WorkspaceDigestError("workspace_directory_unreadable") from exc
        directory_snapshot[current_path] = (current_info.st_dev, current_info.st_ino, current_info.st_mtime_ns)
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
            _validate_windows_component_name(name)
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
            _validate_windows_component_name(name)
            component = unicodedata.normalize("NFC", name).casefold()
            relative_name = child.relative_to(base).as_posix()
            relative_key = unicodedata.normalize("NFC", relative_name).casefold()
            previous_name = windows_names.get(relative_key)
            if previous_name is not None and previous_name != relative_name:
                raise WorkspaceDigestError("workspace_case_or_unicode_collision")
            windows_names[relative_key] = relative_name
            if info.st_size > max_file_bytes:
                raise WorkspaceDigestError("workspace_file_too_large")
            files.append(child)

    for path in sorted(files, key=lambda p: p.relative_to(base).as_posix().encode("utf-8")):
        relative = path.relative_to(base).as_posix().encode("utf-8")
        try:
            before = path.lstat()
            if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
                raise WorkspaceDigestError("workspace_file_type_changed")
            if getattr(before, "st_file_attributes", 0) & 0x400:
                raise WorkspaceDigestError("workspace_link_or_reparse_point")
            with path.open("rb") as stream:
                opened = os.fstat(stream.fileno())
                data = stream.read(max_file_bytes + 1)
                after_handle = os.fstat(stream.fileno())
            after = path.lstat()
        except OSError as exc:
            raise WorkspaceDigestError("workspace_file_unreadable") from exc
        if len(data) > max_file_bytes:
            raise WorkspaceDigestError("workspace_file_too_large")
        if (
            before.st_dev != opened.st_dev
            or before.st_ino != opened.st_ino
            or opened.st_dev != after_handle.st_dev
            or opened.st_ino != after_handle.st_ino
            or before.st_size != after_handle.st_size
            or before.st_mtime_ns != after_handle.st_mtime_ns
            or after.st_dev != after_handle.st_dev
            or after.st_ino != after_handle.st_ino
            or len(data) != after_handle.st_size
        ):
            raise WorkspaceDigestError("workspace_changed_during_digest")
        digest.update(relative)
        digest.update(b"\0")
        digest.update(str(len(data)).encode("ascii"))
        digest.update(b"\0")
        digest.update(data)
        digest.update(b"\0")
    # Detect directory entry changes (new/deleted/renamed files) during the walk/read.
    for directory, expected in directory_snapshot.items():
        try:
            current = directory.stat()
        except OSError as exc:
            raise WorkspaceDigestError("workspace_directory_changed_during_digest") from exc
        observed = (current.st_dev, current.st_ino, current.st_mtime_ns)
        if observed != expected:
            raise WorkspaceDigestError("workspace_directory_changed_during_digest")
    return digest.hexdigest()
