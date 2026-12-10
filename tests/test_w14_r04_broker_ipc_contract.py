from dataclasses import replace
import pytest

from execution_host.r04_broker_ipc_contract import (
    Lease, LeaseState, Operation, PeerBinding, ProcessIdentity, ProtocolError,
    Request, apply_request, validate_operation_allowlist,
)


def identities():
    broker = ProcessIdentity(100, 1000, "vol1:file-broker", "S-1-5-18", 0)
    w14 = ProcessIdentity(200, 2000, "vol1:file-w14", "S-1-5-80-42", 0)
    binding = PeerBinding(broker, w14, "grant-A", "exec-A", 7, "channel-nonce")
    return binding, w14


def req(binding, peer, op, seq, nonce, resource=""):
    return Request(op, seq, f"req-{seq}", nonce, binding.grant_id,
                   binding.execution_id, binding.policy_epoch, peer, resource)


def test_acquire_use_finalize_revoke_release_requires_all_release_predicates():
    binding, peer = identities()
    lease = apply_request(Lease(binding), req(binding, peer, Operation.ACQUIRE, 1, "n1"))
    assert lease.state == LeaseState.ACTIVE
    lease = apply_request(lease, req(binding, peer, Operation.USE, 2, "n2", "evidence-root"))
    lease = apply_request(lease, req(binding, peer, Operation.FINALIZE_BEGIN, 3, "n3"))
    lease = apply_request(lease, req(binding, peer, Operation.FINALIZE_COMMIT, 4, "n4", "item-1"))
    assert lease.state == LeaseState.FINALIZED
    lease = apply_request(lease, req(binding, peer, Operation.REVOKE, 5, "n5"))
    with pytest.raises(ProtocolError, match="release_predicates_not_proven"):
        apply_request(lease, req(binding, peer, Operation.RELEASE, 6, "n6"),
                      evidence_sealed=True, all_writer_handles_closed=True,
                      job_terminated=True, durable_release_recorded=False)
    lease = apply_request(lease, req(binding, peer, Operation.RELEASE, 6, "n6"),
                          evidence_sealed=True, all_writer_handles_closed=True,
                          job_terminated=True, durable_release_recorded=True)
    assert lease.state == LeaseState.RELEASED


def test_sequence_replay_and_nonce_replay_are_rejected():
    binding, peer = identities()
    lease = apply_request(Lease(binding), req(binding, peer, Operation.ACQUIRE, 1, "same"))
    with pytest.raises(ProtocolError, match="sequence_gap_or_replay"):
        apply_request(lease, req(binding, peer, Operation.USE, 1, "other", "r"))
    with pytest.raises(ProtocolError, match="nonce_replay"):
        apply_request(lease, req(binding, peer, Operation.USE, 2, "same", "r"))


@pytest.mark.parametrize("field,value", [
    ("grant_id", "other"), ("execution_id", "other"), ("policy_epoch", 8),
])
def test_binding_mismatch_rejected(field, value):
    binding, peer = identities()
    lease = Lease(binding)
    request = req(binding, peer, Operation.ACQUIRE, 1, "n1")
    request = replace(request, **{field: value})
    with pytest.raises(ProtocolError, match="grant_execution_or_policy_epoch_mismatch"):
        apply_request(lease, request)


def test_peer_substitution_pid_reuse_or_wrong_creation_identity_rejected():
    binding, peer = identities()
    lease = Lease(binding)
    impostor = replace(peer, creation_time=peer.creation_time + 1)
    with pytest.raises(ProtocolError, match="ipc_peer_binding_mismatch"):
        apply_request(lease, req(binding, impostor, Operation.ACQUIRE, 1, "n1"))


def test_broker_and_w14_cannot_share_process_identity():
    binding, _ = identities()
    bad = replace(binding, w14=binding.broker)
    with pytest.raises(ProtocolError, match="broker_and_w14_identity_must_differ"):
        bad.validate()


def test_recovery_enters_unknown_and_never_infers_release():
    binding, peer = identities()
    lease = apply_request(Lease(binding), req(binding, peer, Operation.RECOVER, 1, "recover"))
    assert lease.state == LeaseState.UNKNOWN
    with pytest.raises(ProtocolError, match="operation_not_allowed_in_state"):
        apply_request(lease, req(binding, peer, Operation.RELEASE, 2, "release"),
                      evidence_sealed=True, all_writer_handles_closed=True,
                      job_terminated=True, durable_release_recorded=True)


def test_invalid_state_transition_and_use_after_finalize_rejected():
    binding, peer = identities()
    lease = apply_request(Lease(binding), req(binding, peer, Operation.ACQUIRE, 1, "n1"))
    lease = apply_request(lease, req(binding, peer, Operation.FINALIZE_BEGIN, 2, "n2"))
    with pytest.raises(ProtocolError, match="operation_not_allowed_in_state"):
        apply_request(lease, req(binding, peer, Operation.USE, 3, "n3", "r"))


def test_allowlist_is_closed_and_recovery_isolated():
    validate_operation_allowlist((Operation.USE, Operation.FINALIZE_BEGIN))
    with pytest.raises(ProtocolError):
        validate_operation_allowlist(())
    with pytest.raises(ProtocolError, match="recovery_must_be_isolated_operation"):
        validate_operation_allowlist((Operation.RECOVER, Operation.RELEASE))


def test_contract_has_no_handle_or_authority_issuer_surface():
    import execution_host.r04_broker_ipc_contract as module
    assert not hasattr(module, "CreateFileW")
    assert not hasattr(module, "DuplicateHandle")
    assert not hasattr(module, "mint_capability")
    assert not hasattr(module, "open_named_pipe")
