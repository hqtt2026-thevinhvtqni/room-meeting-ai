from __future__ import annotations

import os
import pytest

from execution_host.r04_evidence_root import (
    EvidenceRootError,
    EvidenceRootIdentity,
    VerifiedEvidenceRoot,
    open_verified_evidence_root,
)


def _args():
    return dict(
        broker_impersonation_token_handle=11,
        w14_impersonation_token_handle=12,
        worker_impersonation_token_handle=13,
        expected_volume_serial=123456789,
    )


@pytest.mark.parametrize(
    "tokens",
    [
        (0, 12, 13),
        (11, 0, 13),
        (11, 12, 0),
        (11, 11, 13),
        (11, 12, 12),
    ],
)
def test_rejects_missing_or_reused_token_handles_before_native_calls(monkeypatch, tokens):
    monkeypatch.setattr("execution_host.r04_evidence_root.os.name", "nt")
    with pytest.raises(EvidenceRootError, match="three_distinct_impersonation_tokens_required"):
        open_verified_evidence_root(
            r"D:\ROOM-HOP-EVIDENCE",
            broker_impersonation_token_handle=tokens[0],
            w14_impersonation_token_handle=tokens[1],
            worker_impersonation_token_handle=tokens[2],
            expected_volume_serial=123456789,
        )


def test_rejects_non_system_owner_profile_before_native_calls(monkeypatch):
    monkeypatch.setattr("execution_host.r04_evidence_root.os.name", "nt")
    with pytest.raises(EvidenceRootError, match="only_system_owned_evidence_root_profile_supported"):
        open_verified_evidence_root(
            r"D:\ROOM-HOP-EVIDENCE",
            **_args(),
            expected_owner_sid="S-1-5-19",
        )



def test_rejects_missing_expected_volume_identity_before_native_calls(monkeypatch):
    monkeypatch.setattr("execution_host.r04_evidence_root.os.name", "nt")
    with pytest.raises(EvidenceRootError, match="trusted_expected_volume_serial_required"):
        open_verified_evidence_root(
            r"D:\\ROOM-HOP-EVIDENCE",
            **{**_args(), "expected_volume_serial": 0},
        )

def test_fails_closed_off_windows():
    if os.name == "nt":
        pytest.skip("Native evidence root acceptance requires isolated Windows")
    with pytest.raises(EvidenceRootError, match="windows_only"):
        open_verified_evidence_root(r"D:\ROOM-HOP-EVIDENCE", **_args())


def test_rejects_noncanonical_path_before_native_open(monkeypatch):
    monkeypatch.setattr("execution_host.r04_evidence_root.os.name", "nt")
    with pytest.raises(EvidenceRootError):
        open_verified_evidence_root(r"D:\ROOM-HOP-EVIDENCE\..\escape", **_args())



def test_verified_evidence_root_exposes_separate_writer_handle_and_closes_it(monkeypatch):
    import execution_host.r04_evidence_root as module

    events = []

    class FakeKernel:
        @staticmethod
        def CloseHandle(handle):
            events.append(("writer_close", int(handle.value)))
            return 1

    class FakeChain:
        leaf_handle = 101
        identities = ("pinned-ancestor",)

        def close(self):
            events.append(("chain_close", None))

    monkeypatch.setattr(module, "_native", lambda: (None, FakeKernel()))
    lease = VerifiedEvidenceRoot(
        FakeChain(),
        202,
        EvidenceRootIdentity(123456789, b"evidence-leaf-id", "S-1-5-18", True),
    )
    assert lease.directory_handle == 202
    assert lease.identities == ("pinned-ancestor",)
    lease.close()
    assert events == [("writer_close", 202), ("chain_close", None)]
    with pytest.raises(EvidenceRootError, match="evidence_root_lease_closed"):
        _ = lease.directory_handle
