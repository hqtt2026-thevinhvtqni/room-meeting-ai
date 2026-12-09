"""W14 at-most-once dispatch orchestration to W10 after lease acquisition."""
from __future__ import annotations

from typing import Any, Callable

from .core_grant import (
    CoreGrantDenied, CoreGrantUnavailable, claim_core_execution,
)
from .dispatch_ledger import DurableDispatchLedger, LedgerConflict
from .w10_pipe_client import W10NamedPipeClient, W10PipeError


def dispatch_to_w10(
    *,
    work_id: str,
    grant_id: str,
    grant_token: str,
    operation: str,
    execution_id: str,
    nonce: str,
    request_sha256: str,
    source_sha256: str,
    policy_revision: str,
    expires_at: str,
    lease_attestation: dict[str, Any],
    ledger: DurableDispatchLedger,
    pipe_client: W10NamedPipeClient,
    release_lease: Callable[[str], None],
    core_claim: Callable[..., dict[str, Any]] = claim_core_execution,
) -> dict[str, Any]:
    """Lease must already be held. Claim is committed before the one IPC send.

    Any ambiguous Core/IPC outcome is IN_DOUBT. This function never retries.
    Lease release occurs only after W10 returns a durable COMPLETED receipt.
    """
    if operation != "browser.observe.blank.v1":
        return {"status": "BLOCKED", "reason": "execution_operation_not_allowed"}
    lease_id = lease_attestation.get("lease_id") if isinstance(lease_attestation, dict) else None
    if not isinstance(lease_id, str) or not lease_id.startswith("LEASE-"):
        return {"status": "BLOCKED", "reason": "workspace_lease_attestation_required"}

    try:
        claim = core_claim(
            work_id=work_id, grant_id=grant_id, grant_token=grant_token,
            operation=operation, execution_id=execution_id, nonce=nonce,
            request_sha256=request_sha256, source_sha256=source_sha256,
            policy_revision=policy_revision,
        )
    except CoreGrantDenied:
        try:
            release_lease(lease_id)
        except Exception:
            return {"status": "IN_DOUBT", "reason": "lease_release_after_claim_denial_failed"}
        return {"status": "BLOCKED", "reason": "core_atomic_claim_denied"}
    except CoreGrantUnavailable:
        # The Core transaction may have committed before the response was lost.
        # Keep/quarantine the lease; query status out-of-band; never retry claim.
        return {"status": "IN_DOUBT", "reason": "core_claim_outcome_unknown"}

    if claim.get("decision") != "CLAIMED_NEW" or not isinstance(claim.get("claim_ref"), str):
        return {"status": "IN_DOUBT", "reason": "core_claim_not_new_or_ambiguous"}

    envelope = {
        "schema_version": 1,
        "execution_id": execution_id,
        "grant_ref": grant_id,
        "claim_ref": claim["claim_ref"],
        "work_id": work_id,
        "operation": operation,
        "params": {},
        "nonce": nonce,
        "expires_at": expires_at,
        "source_sha256": source_sha256,
        "policy_revision": policy_revision,
        "request_sha256": request_sha256,
        "lease_attestation": lease_attestation,
    }

    try:
        local_claim = ledger.claim(
            grant_id=grant_id, execution_id=execution_id,
            work_id=work_id, request=envelope,
        )
        if local_claim.get("decision") != "CLAIMED":
            return {"status": "IN_DOUBT", "reason": "w14_dispatch_ledger_not_new"}
    except Exception:
        # Core claim is already committed. Do not attempt a second dispatch.
        try:
            ledger.mark_unknown(grant_id=grant_id, execution_id=execution_id)
        except Exception:
            pass
        return {"status": "IN_DOUBT", "reason": "w14_dispatch_ledger_outcome_unknown"}

    try:
        response = pipe_client.send(envelope)
    except W10PipeError:
        ledger.mark_unknown(grant_id=grant_id, execution_id=execution_id)
        return {"status": "IN_DOUBT", "reason": "w10_ipc_outcome_unknown"}

    receipt = response.get("receipt") if isinstance(response, dict) else None
    if (
        response.get("status") != "COMPLETED"
        or not isinstance(receipt, dict)
        or receipt.get("state") != "COMPLETED"
        or receipt.get("execution_id") != execution_id
        or receipt.get("request_sha256") != request_sha256
    ):
        ledger.mark_unknown(grant_id=grant_id, execution_id=execution_id)
        return {"status": "IN_DOUBT", "reason": "w10_terminal_receipt_not_verified"}

    try:
        release_lease(lease_id)
    except Exception:
        ledger.mark_unknown(grant_id=grant_id, execution_id=execution_id)
        return {"status": "IN_DOUBT", "reason": "workspace_lease_release_unverified"}

    try:
        ledger.complete(
            grant_id=grant_id, execution_id=execution_id, result=receipt,
        )
    except Exception:
        return {"status": "IN_DOUBT", "reason": "w14_terminal_ledger_commit_unknown"}
    return {"status": "COMPLETED", "receipt": receipt, "claim_ref": claim["claim_ref"]}
