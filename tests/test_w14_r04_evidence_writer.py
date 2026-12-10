from __future__ import annotations

import pytest

from execution_host.r04_evidence_writer import (
    EvidenceWriterError,
    create_exclusive_evidence_file,
    finalize_evidence_file_handle,
    validate_evidence_leaf_name,
)


@pytest.mark.parametrize("name", ["run-20261210.json", "stdout.txt", "junit.xml", "a_1.log"])
def test_accepts_canonical_evidence_leaf_names(name):
    assert validate_evidence_leaf_name(name) == name


@pytest.mark.parametrize(
    "name",
    [
        "", ".", "..", "../escape", r"..\escape", "a/b", r"a\b",
        "C:evil.txt", "file:stream", "bad name.txt", "trailing.",
        "CON", "NUL.txt", "COM1.log", "LPT9.txt", "x\x00y",
    ],
)
def test_rejects_noncanonical_or_reserved_leaf_names(name):
    with pytest.raises(EvidenceWriterError):
        validate_evidence_leaf_name(name)


def test_rejects_missing_parent_handle_before_platform_call(monkeypatch):
    monkeypatch.setattr("execution_host.r04_evidence_writer.os.name", "nt")
    with pytest.raises(EvidenceWriterError, match="pinned_parent_handle_required"):
        create_exclusive_evidence_file(
            0, "evidence.txt", security_descriptor=b"test-only"
        )


def test_rejects_missing_security_descriptor_before_platform_call(monkeypatch):
    monkeypatch.setattr("execution_host.r04_evidence_writer.os.name", "nt")
    with pytest.raises(EvidenceWriterError, match="trusted_security_descriptor_required"):
        create_exclusive_evidence_file(123, "evidence.txt", security_descriptor=b"")


def test_native_create_fails_closed_off_windows():
    import os
    if os.name == "nt":
        pytest.skip("Native NtCreateFile path requires dedicated Windows acceptance")
    with pytest.raises(EvidenceWriterError, match="windows_only"):
        create_exclusive_evidence_file(
            123, "evidence.txt", security_descriptor=b"test-only"
        )



def test_finalizer_rejects_missing_handle_before_native_calls(monkeypatch):
    monkeypatch.setattr("execution_host.r04_evidence_writer.os.name", "nt")
    with pytest.raises(EvidenceWriterError, match="evidence_file_handle_required"):
        finalize_evidence_file_handle(0)


def test_finalizer_rejects_non_system_owner_profile_before_native_calls(monkeypatch):
    monkeypatch.setattr("execution_host.r04_evidence_writer.os.name", "nt")
    with pytest.raises(EvidenceWriterError, match="only_system_owned_evidence_file_profile_supported"):
        finalize_evidence_file_handle(123, expected_owner_sid="S-1-5-19")
