from pathlib import Path

import pytest

from execution_host.workspace_lease import (
    SealedWorkspace,
    UnavailableWorkspaceLeaseProvider,
    WorkspaceLeaseError,
    validate_sealed_workspace,
)


def test_unconfigured_provider_fails_closed():
    provider = UnavailableWorkspaceLeaseProvider()
    with pytest.raises(
        WorkspaceLeaseError,
        match="immutable_workspace_broker_not_configured",
    ):
        provider.acquire(
            source_root=Path("/source"),
            expected_sha256="a" * 64,
            execution_id="exec-1",
        )


def test_sealed_workspace_requires_grant_bound_digest_and_attestation(tmp_path):
    sealed = SealedWorkspace(
        snapshot_root=tmp_path / "snapshot",
        output_root=tmp_path / "output",
        source_sha256="a" * 64,
        lease_id="lease-1",
        enforcement_profile="WINDOWS_RESTRICTED_IMMUTABLE_V1",
        attestation_id="attest-1",
        lease_attestation={"lease_id": "lease-1"},
        lease_attestation={"lease_id": "lease-1"},
    )
    validate_sealed_workspace(sealed, expected_sha256="a" * 64)

    with pytest.raises(WorkspaceLeaseError, match="workspace_lease_digest_mismatch"):
        validate_sealed_workspace(sealed, expected_sha256="b" * 64)


def test_sealed_workspace_rejects_missing_attestation(tmp_path):
    sealed = SealedWorkspace(
        snapshot_root=tmp_path / "snapshot",
        output_root=tmp_path / "output",
        source_sha256="a" * 64,
        lease_id="lease-1",
        enforcement_profile="WINDOWS_RESTRICTED_IMMUTABLE_V1",
        attestation_id="",
        lease_attestation={},
        lease_attestation={},
    )
    with pytest.raises(WorkspaceLeaseError, match="workspace_lease_attestation_missing"):
        validate_sealed_workspace(sealed, expected_sha256="a" * 64)


def test_sealed_workspace_requires_separate_output_root(tmp_path):
    same = tmp_path / "same"
    sealed = SealedWorkspace(
        snapshot_root=same,
        output_root=same,
        source_sha256="a" * 64,
        lease_id="lease-1",
        enforcement_profile="WINDOWS_RESTRICTED_IMMUTABLE_V1",
        attestation_id="attest-1",
        lease_attestation={"lease_id": "lease-1"},
    )
    with pytest.raises(WorkspaceLeaseError, match="workspace_output_must_be_separate"):
        validate_sealed_workspace(sealed, expected_sha256="a" * 64)


@pytest.mark.parametrize(
    ("snapshot_relative", "output_relative"),
    [
        ("snapshot", "snapshot/output"),
        ("snapshot/input", "snapshot"),
    ],
)
def test_sealed_workspace_rejects_nested_roots(
    tmp_path,
    snapshot_relative,
    output_relative,
):
    sealed = SealedWorkspace(
        snapshot_root=tmp_path / snapshot_relative,
        output_root=tmp_path / output_relative,
        source_sha256="a" * 64,
        lease_id="lease-1",
        enforcement_profile="WINDOWS_RESTRICTED_IMMUTABLE_V1",
        attestation_id="attest-1",
        lease_attestation={"lease_id": "lease-1"},
    )
    with pytest.raises(WorkspaceLeaseError, match="workspace_output_must_be_separate"):
        validate_sealed_workspace(sealed, expected_sha256="a" * 64)
