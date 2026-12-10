"""Canonical derivation helpers for the R-04 IPC request boundary.

These helpers normalize already-constructed protocol objects. They do not
authenticate the peer, establish Core authority, or prove that object fields
came from trusted Windows APIs. The future Broker adapter must construct the
objects only after authenticating the IPC peer and resolving authoritative
lease data.
"""
from __future__ import annotations

import hashlib
import json

from execution_host.r04_broker_ipc_contract import PeerBinding, Request
from execution_host.r04_lease_binding_reconciliation import DurableLeaseBinding


def _canonical_json_bytes(document: dict[str, object]) -> bytes:
    return json.dumps(
        document,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def durable_binding_from_peer(binding: PeerBinding) -> DurableLeaseBinding:
    """Derive the durable tuple, deliberately excluding channel/process identity."""
    if not isinstance(binding, PeerBinding):
        raise ValueError("peer_binding_invalid")
    binding.validate()
    result = DurableLeaseBinding(
        machine_enrollment_id=binding.machine_enrollment_id,
        lease_id=binding.lease_id,
        lease_generation=binding.lease_generation,
        grant_id=binding.grant_id,
        execution_id=binding.execution_id,
        policy_epoch=binding.policy_epoch,
        snapshot_id=binding.snapshot_id,
        workspace_root_id=binding.workspace_root_id,
        job_identity=binding.job_identity,
    )
    result.validate()
    return result


def canonical_request_bytes(request: Request) -> bytes:
    """Serialize every IPC request field, including authenticated peer claims."""
    if not isinstance(request, Request):
        raise ValueError("request_invalid")
    request.validate_shape()
    peer = request.peer
    document: dict[str, object] = {
        "operation": request.operation.value,
        "sequence": request.sequence,
        "request_id": request.request_id,
        "nonce": request.nonce,
        "grant_id": request.grant_id,
        "execution_id": request.execution_id,
        "policy_epoch": request.policy_epoch,
        "machine_enrollment_id": request.machine_enrollment_id,
        "lease_id": request.lease_id,
        "lease_generation": request.lease_generation,
        "snapshot_id": request.snapshot_id,
        "workspace_root_id": request.workspace_root_id,
        "job_identity": request.job_identity,
        "channel_nonce": request.channel_nonce,
        "peer": {
            "pid": peer.pid,
            "creation_time": peer.creation_time,
            "image_file_id": peer.image_file_id,
            "user_sid": peer.user_sid,
            "session_id": peer.session_id,
        },
        "resource_id": request.resource_id,
    }
    return _canonical_json_bytes(document)


def canonical_request_digest(request: Request) -> str:
    """Compute the request digest; callers must not supply a digest string."""
    return "sha256:" + hashlib.sha256(canonical_request_bytes(request)).hexdigest()
