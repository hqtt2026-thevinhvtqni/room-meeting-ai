import pytest

from execution_host.workspace_lease import (
    WorkspaceLeaseError,
    require_workspace_lease_integration,
)


def test_w14_dispatch_gate_blocks_until_real_lease_integration():
    with pytest.raises(
        WorkspaceLeaseError,
        match="immutable_workspace_lease_not_integrated",
    ):
        require_workspace_lease_integration()
