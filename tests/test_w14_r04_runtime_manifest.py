from __future__ import annotations

import hashlib
import json
import os

import pytest

from execution_host.r04_runtime_manifest import (
    RuntimeManifestError,
    verify_runtime_inventory,
    verify_signed_manifest,
)


def _manifest(files):
    return json.dumps(
        {"schema_version": 1, "python_version": "3.12.9", "files": files},
        separators=(",", ":"),
    ).encode()


def _entry(path, content):
    return {"path": path, "size": len(content), "sha256": hashlib.sha256(content).hexdigest()}


def _verify(raw, signature=b"signature", calls=None, signer="test-key"):
    def verifier(data, sig):
        if calls is not None:
            calls.append((data, sig))
        return signer if sig == b"signature" else None

    return verify_signed_manifest(
        raw, signature, verifier=verifier, allowed_signer_ids=frozenset({"test-key"})
    )


def test_signature_is_verified_over_exact_raw_bytes_before_json_parse():
    calls = []
    with pytest.raises(RuntimeManifestError, match="manifest_json_invalid"):
        _verify(b"{not-json", calls=calls)
    assert calls == [(b"{not-json", b"signature")]


def test_rejects_missing_signature_policy_before_parsing():
    with pytest.raises(RuntimeManifestError, match="trusted_signature_policy_required"):
        verify_signed_manifest(
            b"not-json", b"sig", verifier=lambda *_: "test-key",
            allowed_signer_ids=frozenset(),
        )


def test_rejects_unapproved_signer():
    with pytest.raises(RuntimeManifestError, match="manifest_signer_not_allowed"):
        _verify(_manifest([_entry("python.exe", b"python")]), signer="other-key")


@pytest.mark.parametrize(
    "path",
    [
        "../escape", "a/../escape", "/absolute", r"\\server\share",
        r"C:\python.exe", "file:stream", "a//b", "a/./b",
        "NUL.txt", "folder/COM1.dll", "trailing.", "trailing ",
    ],
)
def test_rejects_unsafe_manifest_paths(path):
    raw = _manifest([{"path": path, "size": 0, "sha256": "0" * 64}])
    with pytest.raises(RuntimeManifestError):
        _verify(raw)


def test_rejects_case_insensitive_duplicate_paths():
    raw = _manifest([
        {"path": "Python.exe", "size": 1, "sha256": "0" * 64},
        {"path": "python.EXE", "size": 1, "sha256": "0" * 64},
    ])
    with pytest.raises(RuntimeManifestError, match="manifest_duplicate_path"):
        _verify(raw)


def test_rejects_unknown_schema_fields():
    doc = {"schema_version": 1, "python_version": "3.12.9", "files": [], "trust": "caller"}
    with pytest.raises(RuntimeManifestError, match="manifest_schema_invalid"):
        _verify(json.dumps(doc).encode())


def test_exact_inventory_and_hashes_pass(tmp_path):
    payload = b"approved runtime bytes"
    (tmp_path / "python.exe").write_bytes(payload)
    manifest = _verify(_manifest([_entry("python.exe", payload)]))
    verify_runtime_inventory(tmp_path, manifest)


def test_extra_file_is_rejected(tmp_path):
    payload = b"approved"
    (tmp_path / "python.exe").write_bytes(payload)
    (tmp_path / "unexpected.pth").write_text("import os", encoding="utf-8")
    manifest = _verify(_manifest([_entry("python.exe", payload)]))
    with pytest.raises(RuntimeManifestError, match="runtime_inventory_mismatch"):
        verify_runtime_inventory(tmp_path, manifest)


def test_modified_file_is_rejected(tmp_path):
    (tmp_path / "python.exe").write_bytes(b"modified")
    manifest = _verify(_manifest([_entry("python.exe", b"approved")]))
    with pytest.raises(RuntimeManifestError, match="runtime_file_size_mismatch|runtime_file_digest_mismatch"):
        verify_runtime_inventory(tmp_path, manifest)


def test_missing_file_is_rejected(tmp_path):
    manifest = _verify(_manifest([_entry("python.exe", b"approved")]))
    with pytest.raises(RuntimeManifestError, match="runtime_inventory_mismatch"):
        verify_runtime_inventory(tmp_path, manifest)


def test_symlink_file_is_rejected(tmp_path):
    target = tmp_path / "target.bin"
    target.write_bytes(b"x")
    link = tmp_path / "python.exe"
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("Symlink creation is unavailable to this test identity")
    manifest = _verify(_manifest([_entry("python.exe", b"x")]))
    with pytest.raises(RuntimeManifestError, match="runtime_file_reparse_or_type_invalid"):
        verify_runtime_inventory(tmp_path, manifest)


def test_rejects_duplicate_json_keys_after_signature_check():
    raw = b'{"schema_version":1,"schema_version":1,"python_version":"3.12.9","files":[{"path":"python.exe","size":0,"sha256":"' + b"0" * 64 + b'"}]}'
    with pytest.raises(RuntimeManifestError, match="manifest_duplicate_json_key"):
        _verify(raw)


def test_rejects_boolean_schema_version():
    raw = b'{"schema_version":true,"python_version":"3.12.9","files":[{"path":"python.exe","size":0,"sha256":"' + b"0" * 64 + b'"}]}'
    with pytest.raises(RuntimeManifestError, match="manifest_schema_version_unsupported"):
        _verify(raw)


@pytest.mark.parametrize("path", ["pýthon.exe", "CON .txt", "folder/LPT1 .dll"])
def test_rejects_windows_ambiguous_manifest_paths(path):
    raw = _manifest([{"path": path, "size": 0, "sha256": "0" * 64}])
    with pytest.raises(RuntimeManifestError):
        _verify(raw)
