"""Build a stable, run-scoped SHA-256 manifest for Work29 evidence."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path
from runtime_path_safety import SymlinkPathError, assert_no_symlink_in_chain

UTC7 = timezone(timedelta(hours=7))


def _identity(path: Path) -> tuple[int, int, int, int]:
    info = path.stat(follow_symlinks=False)
    if not stat.S_ISREG(info.st_mode):
        raise RuntimeError(f"non_regular_evidence_file: {path}")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def _hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_files(root: Path, excluded: set[Path]) -> list[Path]:
    files = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise RuntimeError(f"symlink_not_allowed: {path}")
        if path.is_dir():
            continue
        resolved = path.resolve()
        if root not in resolved.parents:
            raise RuntimeError(f"path_escape: {path}")
        if resolved not in excluded:
            files.append(path)
    return files


def build_manifest(root: Path, run_id: str, head_sha: str) -> dict:
    root = root.expanduser()
    assert_no_symlink_in_chain(root, role="evidence_root")
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("evidence root must be a directory")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", run_id):
        raise ValueError("invalid run_id")
    if not re.fullmatch(r"[0-9a-f]{40}", head_sha):
        raise ValueError("head_sha must be a full lowercase commit SHA")
    if root.name != run_id:
        raise ValueError("evidence root directory name must equal run_id")

    logs = root / "logs"
    assert_no_symlink_in_chain(logs, role="manifest_logs")
    logs.mkdir(parents=True, exist_ok=True)
    manifest_path = logs / "manifest.json"
    digest_path = logs / "manifest.sha256"
    temporary = manifest_path.with_suffix(".json.tmp")
    for artifact, role in ((manifest_path, "manifest_json"), (digest_path, "manifest_sha256"), (temporary, "manifest_temporary")):
        assert_no_symlink_in_chain(artifact, role=role)
    if any(path.is_symlink() or path.exists()
           for path in (manifest_path, digest_path, temporary)):
        raise FileExistsError("manifest artifacts already exist; refusing to overwrite or reuse a prior manifest")
    excluded = {manifest_path.resolve(), digest_path.resolve()}

    entries = []
    snapshots = {}
    for path in _safe_files(root, excluded):
        before = _identity(path)
        digest_first = _hash(path)
        middle = _identity(path)
        digest_second = _hash(path)
        after = _identity(path)
        if before != middle or middle != after or digest_first != digest_second:
            raise RuntimeError(f"file_changed_during_manifest: {path}")
        relative = path.relative_to(root).as_posix()
        entries.append({"path": relative, "size_bytes": after[2], "sha256": digest_second, "run_id": run_id})
        snapshots[relative] = (after, digest_second)

    # A second inventory catches files added or removed during hashing.
    final_files = _safe_files(root, excluded)
    final_names = {path.relative_to(root).as_posix() for path in final_files}
    if final_names != set(snapshots):
        raise RuntimeError("evidence_file_set_changed_during_manifest")

    # Final whole-set pass catches changes made while other files were hashed.
    for relative, (identity, digest) in snapshots.items():
        path = root / relative
        if _identity(path) != identity or _hash(path) != digest or _identity(path) != identity:
            raise RuntimeError(f"file_changed_before_manifest_commit: {relative}")

    document = {
        "schema_version": "1.0",
        "run_id": run_id,
        "head_sha": head_sha,
        "timestamp_utc7": datetime.now(UTC7).isoformat(timespec="seconds"),
        "root": str(root),
        "stable": True,
        "stability": "STABLE",
        "manifest_excludes": ["logs/manifest.json", "logs/manifest.sha256"],
        "files": entries,
    }
    payload = (json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    temporary.write_bytes(payload)
    os.replace(temporary, manifest_path)
    manifest_hash = hashlib.sha256(payload).hexdigest()
    digest_record = f"{manifest_hash}  manifest.json\n"
    digest_path.write_text(digest_record, encoding="ascii")
    try:
        if _hash(manifest_path) != manifest_hash or digest_path.read_text(encoding="ascii") != digest_record:
            raise RuntimeError("manifest_or_hash_file_changed_after_write")
        final_files = _safe_files(root, excluded)
        final_names = {path.relative_to(root).as_posix() for path in final_files}
        if final_names != set(snapshots):
            raise RuntimeError("evidence_file_set_changed_after_manifest_write")
        for relative, (identity, digest) in snapshots.items():
            path = root / relative
            if _identity(path) != identity or _hash(path) != digest or _identity(path) != identity:
                raise RuntimeError(f"evidence_file_changed_after_manifest_write: {relative}")
    except Exception:
        manifest_path.unlink(missing_ok=True)
        digest_path.unlink(missing_ok=True)
        raise
    return document


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--head-sha", required=True)
    args = parser.parse_args()
    try:
        result = build_manifest(args.root, args.run_id, args.head_sha)
    except SymlinkPathError as exc:
        print(json.dumps({"verdict": "BLOCKED", "reason": "symlink_path_not_allowed", "detail": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({"run_id": result["run_id"], "files": len(result["files"]),
                      "manifest": str(args.root / "logs" / "manifest.json"),
                      "sha256": (args.root / "logs" / "manifest.sha256").read_text().strip()},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
