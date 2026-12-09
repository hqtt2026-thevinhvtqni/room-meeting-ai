from __future__ import annotations

import os
import shutil
import stat
from pathlib import Path

from .source_digest import WorkspaceDigestError, workspace_source_sha256


_EXCLUDED_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
_REPARSE_POINT = 0x400


class SnapshotMaterializationError(RuntimeError):
    """A source tree could not be copied into an isolated staging snapshot."""


def _is_reparse_point(info: os.stat_result) -> bool:
    return bool(getattr(info, "st_file_attributes", 0) & _REPARSE_POINT)


def _assert_plain_directory(path: Path) -> os.stat_result:
    try:
        info = path.lstat()
    except OSError as exc:
        raise SnapshotMaterializationError("snapshot_directory_unreadable") from exc
    if stat.S_ISLNK(info.st_mode) or _is_reparse_point(info) or not stat.S_ISDIR(info.st_mode):
        raise SnapshotMaterializationError("snapshot_link_or_non_directory")
    return info


def _assert_plain_file(path: Path, info: os.stat_result) -> None:
    if stat.S_ISLNK(info.st_mode) or _is_reparse_point(info) or not stat.S_ISREG(info.st_mode):
        raise SnapshotMaterializationError("snapshot_link_or_non_regular_file")
    # A source file with multiple hard links is not accepted as an unambiguous
    # source object. This is a rejection rule, not a claim that it closes races.
    if getattr(info, "st_nlink", 1) != 1:
        raise SnapshotMaterializationError("snapshot_hard_link_source_rejected")


def materialize_unsealed_snapshot(
    source_root: str | Path,
    destination_root: str | Path,
    *,
    expected_sha256: str,
    max_file_bytes: int = 256 * 1024 * 1024,
) -> str:
    """Copy a digest-bound source tree into a new, unsealed staging directory.

    SECURITY LIMITATION: this is a staging/materialization primitive only.
    It does not apply ACLs, create a restricted token, protect the parent
    namespace, pin directory handles, or establish an immutable execution
    lease. It MUST NOT be used to authorize process launch. W14's unavailable
    lease provider remains the dispatch gate until a separately reviewed
    Windows broker supplies OS enforcement and attestation.
    """
    source_input = Path(source_root)
    destination = Path(destination_root)
    if not expected_sha256 or len(expected_sha256) != 64:
        raise SnapshotMaterializationError("snapshot_expected_digest_invalid")

    # Inspect the caller-supplied root before resolving it; resolve() alone
    # would follow a symlink/reparse point and hide that boundary violation.
    _assert_plain_directory(source_input)
    _assert_plain_directory(destination.parent)
    try:
        source = source_input.resolve(strict=True)
        parent = destination.parent.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise SnapshotMaterializationError("snapshot_path_unavailable") from exc

    if source == parent or source in parent.parents or parent in source.parents:
        raise SnapshotMaterializationError("snapshot_staging_must_be_separate")
    if destination.exists() or destination.is_symlink():
        raise SnapshotMaterializationError("snapshot_destination_must_not_exist")
    _assert_plain_directory(source)

    try:
        observed_source_digest = workspace_source_sha256(source, max_file_bytes=max_file_bytes)
    except WorkspaceDigestError as exc:
        raise SnapshotMaterializationError(str(exc)) from exc
    if observed_source_digest != expected_sha256:
        raise SnapshotMaterializationError("snapshot_source_digest_mismatch")

    created = False
    try:
        destination.mkdir(mode=0o700)
        created = True
        for current, dirs, files in os.walk(source, topdown=True, followlinks=False):
            current_path = Path(current)
            current_info = _assert_plain_directory(current_path)
            relative_dir = current_path.relative_to(source)
            target_dir = destination / relative_dir if relative_dir.parts else destination
            if not target_dir.exists():
                target_dir.mkdir()

            kept_dirs: list[str] = []
            for name in sorted(dirs):
                if name in _EXCLUDED_DIRS:
                    continue
                source_dir = current_path / name
                info = _assert_plain_directory(source_dir)
                kept_dirs.append(name)
                target = target_dir / name
                target.mkdir()
                after = source_dir.lstat()
                if (info.st_dev, info.st_ino, info.st_mtime_ns) != (
                    after.st_dev, after.st_ino, after.st_mtime_ns
                ):
                    raise SnapshotMaterializationError("snapshot_directory_changed_during_copy")
            dirs[:] = kept_dirs

            for name in sorted(files):
                source_file = current_path / name
                before = source_file.lstat()
                _assert_plain_file(source_file, before)
                relative_file = source_file.relative_to(source)
                target_file = destination / relative_file
                flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
                fd = os.open(target_file, flags, 0o600)
                try:
                    with source_file.open("rb") as src, os.fdopen(fd, "wb") as dst:
                        opened = os.fstat(src.fileno())
                        if (
                            stat.S_ISLNK(opened.st_mode)
                            or not stat.S_ISREG(opened.st_mode)
                            or _is_reparse_point(opened)
                            or getattr(opened, "st_nlink", 1) != 1
                            or (before.st_dev, before.st_ino) != (opened.st_dev, opened.st_ino)
                        ):
                            raise SnapshotMaterializationError("snapshot_file_changed_before_open")
                        copied = 0
                        while True:
                            chunk = src.read(1024 * 1024)
                            if not chunk:
                                break
                            copied += len(chunk)
                            if copied > max_file_bytes:
                                raise SnapshotMaterializationError("snapshot_file_too_large")
                            dst.write(chunk)
                        dst.flush()
                        os.fsync(dst.fileno())
                        after_handle = os.fstat(src.fileno())
                    after_path = source_file.lstat()
                    _assert_plain_file(source_file, after_path)
                    if (
                        copied != after_handle.st_size
                        or before.st_size != after_handle.st_size
                        or before.st_mtime_ns != after_handle.st_mtime_ns
                        or (after_handle.st_dev, after_handle.st_ino)
                        != (after_path.st_dev, after_path.st_ino)
                    ):
                        raise SnapshotMaterializationError("snapshot_file_changed_during_copy")
                except Exception:
                    # fdopen owns fd after it succeeds; if open failed, close it.
                    try:
                        os.close(fd)
                    except OSError:
                        pass
                    raise

        try:
            final_source_digest = workspace_source_sha256(source, max_file_bytes=max_file_bytes)
            snapshot_digest = workspace_source_sha256(destination, max_file_bytes=max_file_bytes)
        except WorkspaceDigestError as exc:
            raise SnapshotMaterializationError(str(exc)) from exc
        if final_source_digest != expected_sha256:
            raise SnapshotMaterializationError("snapshot_source_changed_during_materialization")
        if snapshot_digest != expected_sha256:
            raise SnapshotMaterializationError("snapshot_materialized_digest_mismatch")
        return snapshot_digest
    except Exception:
        if created:
            shutil.rmtree(destination, ignore_errors=True)
        raise
