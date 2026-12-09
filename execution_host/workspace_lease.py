from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol


class WorkspaceLeaseError(RuntimeError):
    """A grant-bound immutable workspace lease could not be established."""


@dataclass(frozen=True)
class SealedWorkspace:
    """Attested result returned by a privileged workspace-sealing broker.

    The broker, not this Python process, must enforce the Windows security
    boundary: protected parent namespace, restricted execution token/ACL,
    immutable source tree, and a separate writable output tree. Paths and a
    digest alone are not proof of those properties.
    """

    snapshot_root: Path
    output_root: Path
    source_sha256: str
    lease_id: str
    enforcement_profile: str
    attestation_id: str
    lease_attestation: dict[str, Any]


class WorkspaceLeaseProvider(Protocol):
    def acquire(
        self,
        *,
        source_root: Path,
        expected_sha256: str,
        execution_id: str,
    ) -> SealedWorkspace:
        """Seal the exact source snapshot and retain its lease until explicit release."""
        ...

    def release(self, lease_id: str) -> None:
        """Release only after W10 returns a verified terminal receipt."""
        ...


class UnavailableWorkspaceLeaseProvider:
    """Safe default until a reviewed Windows broker is installed.

    Deliberately does not emulate immutability with chmod/read-only flags or
    file handles. A caller must treat this as BLOCKED and must not launch a
    child process.
    """

    def acquire(
        self,
        *,
        source_root: Path,
        expected_sha256: str,
        execution_id: str,
    ) -> SealedWorkspace:
        raise WorkspaceLeaseError(
            "immutable_workspace_broker_not_configured"
        )

    def release(self, lease_id: str) -> None:
        raise WorkspaceLeaseError("immutable_workspace_broker_not_configured")


def validate_sealed_workspace(
    sealed: SealedWorkspace,
    *,
    expected_sha256: str,
) -> None:
    """Validate broker receipt fields before W14 may launch a process.

    This validates binding/shape only. The broker's OS enforcement and
    attestation must be independently verified by Windows integration tests.
    """
    if not isinstance(sealed, SealedWorkspace):
        raise WorkspaceLeaseError("invalid_workspace_lease_receipt")
    if not expected_sha256 or sealed.source_sha256 != expected_sha256:
        raise WorkspaceLeaseError("workspace_lease_digest_mismatch")
    if not sealed.lease_id or not sealed.attestation_id or not isinstance(sealed.lease_attestation, dict):
        raise WorkspaceLeaseError("workspace_lease_attestation_missing")
    if sealed.lease_attestation.get("lease_id") != sealed.lease_id:
        raise WorkspaceLeaseError("workspace_lease_attestation_binding_mismatch")
    if sealed.enforcement_profile != "WINDOWS_RESTRICTED_IMMUTABLE_V1":
        raise WorkspaceLeaseError("workspace_lease_profile_unsupported")
    if not sealed.snapshot_root.is_absolute() or not sealed.output_root.is_absolute():
        raise WorkspaceLeaseError("workspace_lease_paths_not_absolute")
    snapshot_root = sealed.snapshot_root.resolve()
    output_root = sealed.output_root.resolve()
    if (
        snapshot_root == output_root
        or snapshot_root in output_root.parents
        or output_root in snapshot_root.parents
    ):
        raise WorkspaceLeaseError("workspace_output_must_be_separate")


def require_workspace_lease_integration() -> None:
    """Block dispatch until a real Windows lease broker is wired end-to-end.

    This deliberately has no environment-variable override. A configuration
    flag or caller assertion must never turn the current receipt scaffold into
    a claimed OS security boundary.
    """
    raise WorkspaceLeaseError(
        "immutable_workspace_lease_not_integrated"
    )
