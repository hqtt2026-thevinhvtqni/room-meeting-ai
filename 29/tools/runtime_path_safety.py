"""Fail-closed path checks performed before any path resolution."""
from __future__ import annotations

import os
from pathlib import Path


class SymlinkPathError(ValueError, RuntimeError):
    def __init__(self, target: Path, symlink_path: Path, role: str) -> None:
        self.target = target
        self.symlink_path = symlink_path
        self.role = role
        super().__init__(f"symlink_detected:{role}:symlink={symlink_path}:target={target}")


def assert_no_symlink_in_chain(path: Path | str, *, role: str = "path") -> Path:
    raw = Path(path).expanduser()
    if ".." in raw.parts:
        raise ValueError(f"parent_traversal_not_allowed:{role}:{raw}")
    absolute = raw if raw.is_absolute() else Path.cwd() / raw
    current = Path(absolute.anchor)
    candidates = [current]
    for part in absolute.parts[1:]:
        current = current / part
        candidates.append(current)
    for candidate in candidates:
        try:
            linked = candidate.is_symlink()
        except OSError as exc:
            raise SymlinkPathError(raw, candidate, f"{role}:lstat_error:{type(exc).__name__}") from exc
        if linked:
            raise SymlinkPathError(raw, candidate, role)
    return raw
