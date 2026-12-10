from __future__ import annotations

"""Deterministic, non-privileged R-04 runtime manifest validation primitives.

This module does NOT establish a Windows trust boundary. The signature verifier
must be supplied by a separately authenticated machine-policy adapter; this
module never chooses or loads a trust anchor. Native handle/ACL validation and
process launch are intentionally out of scope.
"""

import hashlib
import json
import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping


class RuntimeManifestError(RuntimeError):
    """A runtime manifest or its file inventory failed closed."""


@dataclass(frozen=True)
class VerifiedManifest:
    signer_id: str
    manifest_sha256: str
    python_version: str
    files: tuple[tuple[str, int, str], ...]


SignatureVerifier = Callable[[bytes, bytes], str | None]
_SHA256 = re.compile(r"[0-9a-f]{64}")
_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
_ALLOWED_TOP_LEVEL = {"schema_version", "python_version", "files"}
_ALLOWED_FILE_KEYS = {"path", "size", "sha256"}


def _canonical_relative_path(value: object) -> str:
    if not isinstance(value, str) or not value or "\x00" in value:
        raise RuntimeManifestError("manifest_path_invalid")
    # Schema v1 is ASCII-only: Python Unicode casefold is not equivalent to
    # Windows/NTFS ordinal path comparison used by the native broker.
    if not value.isascii():
        raise RuntimeManifestError("manifest_path_ambiguous")
    if value.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", value):
        raise RuntimeManifestError("manifest_path_must_be_relative")
    if "\\" in value or ":" in value:
        raise RuntimeManifestError("manifest_path_separator_or_ads_invalid")
    parts = value.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise RuntimeManifestError("manifest_path_component_invalid")
    if any(part.endswith((".", " ")) for part in parts):
        raise RuntimeManifestError("manifest_path_component_ambiguous")
    reserved = {"CON", "PRN", "AUX", "NUL"}
    reserved.update(f"{p}{n}" for p in ("COM", "LPT") for n in range(1, 10))
    if any(part.split(".", 1)[0].rstrip(" .").upper() in reserved for part in parts):
        raise RuntimeManifestError("manifest_path_reserved_name")
    return "/".join(parts)


def _pairs_no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeManifestError("manifest_duplicate_json_key")
        result[key] = value
    return result


def verify_signed_manifest(
    raw_manifest: bytes,
    signature: bytes,
    *,
    verifier: SignatureVerifier,
    allowed_signer_ids: frozenset[str],
) -> VerifiedManifest:
    """Authenticate raw bytes BEFORE parsing or trusting manifest fields.

    The verifier is a trusted adapter bound to an independently authenticated
    machine policy. Passing an arbitrary verifier or signer set from an
    untrusted caller is explicitly outside this function's security contract.
    """
    if not isinstance(raw_manifest, bytes) or not raw_manifest:
        raise RuntimeManifestError("manifest_bytes_missing")
    if not isinstance(signature, bytes) or not signature:
        raise RuntimeManifestError("manifest_signature_missing")
    if not callable(verifier) or not allowed_signer_ids:
        raise RuntimeManifestError("trusted_signature_policy_required")
    try:
        signer_id = verifier(raw_manifest, signature)
    except Exception as exc:
        raise RuntimeManifestError("manifest_signature_verification_error") from exc
    if not isinstance(signer_id, str) or signer_id not in allowed_signer_ids:
        raise RuntimeManifestError("manifest_signer_not_allowed")

    try:
        doc = json.loads(raw_manifest.decode("utf-8"), object_pairs_hook=_pairs_no_duplicates)
    except RuntimeManifestError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise RuntimeManifestError("manifest_json_invalid") from exc
    if not isinstance(doc, dict) or set(doc) != _ALLOWED_TOP_LEVEL:
        raise RuntimeManifestError("manifest_schema_invalid")
    if isinstance(doc["schema_version"], bool) or not isinstance(doc["schema_version"], int) or doc["schema_version"] != 1:
        raise RuntimeManifestError("manifest_schema_version_unsupported")
    version = doc["python_version"]
    if not isinstance(version, str) or not _VERSION.fullmatch(version):
        raise RuntimeManifestError("manifest_python_version_invalid")
    entries = doc["files"]
    if not isinstance(entries, list) or not entries:
        raise RuntimeManifestError("manifest_files_invalid")

    normalized: list[tuple[str, int, str]] = []
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != _ALLOWED_FILE_KEYS:
            raise RuntimeManifestError("manifest_file_entry_invalid")
        path = _canonical_relative_path(entry["path"])
        if path.casefold() in seen:
            raise RuntimeManifestError("manifest_duplicate_path")
        seen.add(path.casefold())
        size = entry["size"]
        digest = entry["sha256"]
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise RuntimeManifestError("manifest_file_size_invalid")
        if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
            raise RuntimeManifestError("manifest_file_digest_invalid")
        normalized.append((path, size, digest))
    normalized.sort(key=lambda item: item[0].casefold())
    return VerifiedManifest(
        signer_id=signer_id,
        manifest_sha256=hashlib.sha256(raw_manifest).hexdigest(),
        python_version=version,
        files=tuple(normalized),
    )


def verify_runtime_inventory(root: str | os.PathLike[str], manifest: VerifiedManifest) -> None:
    """Compare a non-privileged test/staging tree to the exact signed inventory.

    This path-based helper is not safe for privileged use and does not prevent
    TOCTOU races. Production acceptance requires a native handle-relative
    verifier that pins the runtime tree through process lifetime.
    """
    base = Path(root)
    try:
        root_stat = base.lstat()
    except OSError as exc:
        raise RuntimeManifestError("runtime_root_unavailable") from exc
    if stat.S_ISLNK(root_stat.st_mode) or not stat.S_ISDIR(root_stat.st_mode):
        raise RuntimeManifestError("runtime_root_not_plain_directory")

    actual: dict[str, Path] = {}
    try:
        for current, dirs, files in os.walk(base, topdown=True, followlinks=False):
            current_path = Path(current)
            for name in list(dirs):
                path = current_path / name
                st = path.lstat()
                if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
                    raise RuntimeManifestError("runtime_directory_reparse_or_type_invalid")
            for name in files:
                path = current_path / name
                st = path.lstat()
                if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
                    raise RuntimeManifestError("runtime_file_reparse_or_type_invalid")
                if getattr(st, "st_nlink", 1) != 1:
                    raise RuntimeManifestError("runtime_file_hardlink_rejected")
                rel = path.relative_to(base).as_posix()
                key = rel.casefold()
                if key in actual:
                    raise RuntimeManifestError("runtime_casefold_path_collision")
                actual[key] = path
    except OSError as exc:
        raise RuntimeManifestError("runtime_inventory_read_error") from exc

    expected = {path.casefold(): (path, size, digest) for path, size, digest in manifest.files}
    if set(actual) != set(expected):
        raise RuntimeManifestError("runtime_inventory_mismatch")

    for key, path in actual.items():
        _, expected_size, expected_digest = expected[key]
        try:
            with path.open("rb") as stream:
                digest = hashlib.sha256()
                size = 0
                while chunk := stream.read(1024 * 1024):
                    size += len(chunk)
                    digest.update(chunk)
        except OSError as exc:
            raise RuntimeManifestError("runtime_file_read_error") from exc
        if size != expected_size:
            raise RuntimeManifestError("runtime_file_size_mismatch")
        if digest.hexdigest() != expected_digest:
            raise RuntimeManifestError("runtime_file_digest_mismatch")
