from dataclasses import replace
import pytest

from execution_host.r04_broker_ipc_contract import (
    Lease, LeaseState, Operation, PeerBinding, ProcessIdentity, ProtocolError,
    Request, apply_request, validate_operation_allowlist,
)


def identities():
    broker = ProcessIdentity(100, 1000, "vol1:file-broker", "S-1-5-18", 0)
    w14 = ProcessIdentity(200, 2000, "vol1:file-w14", "S-1-5-80-42", 0)
    binding = PeerBinding(
        broker=broker, w14=w14, grant_id="grant-A", execution_id="exec-A",
        policy_epoch=7, machine_enrollment_id="machine-A", lease_id="lease-A",
        lease_generation=3, snapshot_id="snapshot-A", workspace_root_id="root-A",
        job_identity="job-A", channel_nonce="channel-nonce",
    )
    return binding, w14


def req(binding, peer, op, seq, nonce, resource=""):
    return Request(
        operation=op, sequence=seq, request_id=f"req-{seq}", nonce=nonce,
        grant_id=binding.grant_id, execution_id=binding.execution_id,
        policy_epoch=binding.policy_epoch,
        machine_enrollment_id=binding.machine_enrollment_id,
        lease_id=binding.lease_id, lease_generation=binding.lease_generation,
        snapshot_id=binding.snapshot_id, workspace_root_id=binding.workspace_root_id,
        job_identity=binding.job_identity, channel_nonce=binding.channel_nonce,
        peer=peer, resource_id=resource,
    )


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


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("pid", True), ("pid", 100.0),
        ("creation_time", False), ("creation_time", 1000.0),
        ("session_id", True), ("session_id", 0.0),
    ],
)
def test_process_identity_rejects_bool_and_non_integer_numeric_fields(field, value):
    binding, _ = identities()
    identity = replace(binding.w14, **{field: value})
    with pytest.raises(ProtocolError, match="process_identity_numeric_field_invalid"):
        identity.validate()


@pytest.mark.parametrize("field,value", [
    ("policy_epoch", True), ("policy_epoch", 7.0),
    ("lease_generation", False), ("lease_generation", 3.0),
])
def test_peer_binding_rejects_bool_and_float_epoch_or_generation(field, value):
    binding, _ = identities()
    error_code = "policy_epoch_invalid" if field == "policy_epoch" else "lease_generation_invalid"
    with pytest.raises(ProtocolError, match=error_code):
        replace(binding, **{field: value}).validate()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("sequence", True), ("sequence", 1.0),
        ("policy_epoch", False), ("policy_epoch", 7.0),
    ],
)
def test_request_rejects_bool_and_float_sequence_or_epoch(field, value):
    binding, peer = identities()
    request = req(binding, peer, Operation.ACQUIRE, 1, "n1")
    with pytest.raises(ProtocolError, match="sequence_epoch_or_generation_invalid"):
        replace(request, **{field: value}).validate_shape()


def test_request_id_replay_rejected_even_with_new_nonce_and_sequence():
    binding, peer = identities()
    lease = apply_request(
        Lease(binding), req(binding, peer, Operation.ACQUIRE, 1, "nonce-1")
    )
    duplicate_id = replace(
        req(binding, peer, Operation.USE, 2, "nonce-2", "resource-1"),
        request_id="req-1",
    )
    with pytest.raises(ProtocolError, match="request_id_replay"):
        apply_request(lease, duplicate_id)


def test_recovery_cannot_reopen_a_released_lease():
    binding, peer = identities()
    lease = apply_request(Lease(binding), req(binding, peer, Operation.ACQUIRE, 1, "n1"))
    lease = apply_request(lease, req(binding, peer, Operation.REVOKE, 2, "n2"))
    lease = apply_request(
        lease, req(binding, peer, Operation.RELEASE, 3, "n3"),
        evidence_sealed=True, all_writer_handles_closed=True,
        job_terminated=True, durable_release_recorded=True,
    )
    with pytest.raises(ProtocolError, match="operation_not_allowed_in_state"):
        apply_request(lease, req(binding, peer, Operation.RECOVER, 4, "n4"))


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
    with pytest.raises(ProtocolError, match="lease_machine_execution_binding_mismatch"):
        apply_request(lease, request)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("machine_enrollment_id", "machine-B"),
        ("lease_id", "lease-B"),
        ("lease_generation", 4),
        ("snapshot_id", "snapshot-B"),
        ("workspace_root_id", "root-B"),
        ("job_identity", "job-B"),
        ("channel_nonce", "channel-B"),
    ],
)
def test_request_must_match_full_machine_and_workspace_lease_binding(field, value):
    binding, peer = identities()
    request = req(binding, peer, Operation.ACQUIRE, 1, "n1")
    with pytest.raises(ProtocolError, match="lease_machine_execution_binding_mismatch"):
        apply_request(Lease(binding), replace(request, **{field: value}))


@pytest.mark.parametrize("field,value", [
    ("machine_enrollment_id", ""),
    ("lease_id", ""),
    ("snapshot_id", ""),
    ("workspace_root_id", ""),
    ("job_identity", ""),
    ("channel_nonce", ""),
    ("lease_generation", True),
    ("lease_generation", 3.0),
])
def test_request_rejects_missing_or_malformed_machine_workspace_binding(field, value):
    binding, peer = identities()
    request = req(binding, peer, Operation.ACQUIRE, 1, "n1")
    with pytest.raises(ProtocolError):
        replace(request, **{field: value}).validate_shape()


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


def test_release_predicates_must_be_actual_booleans():
    binding, peer = identities()
    lease = apply_request(Lease(binding), req(binding, peer, Operation.ACQUIRE, 1, "n1"))
    lease = apply_request(lease, req(binding, peer, Operation.REVOKE, 2, "n2"))
    with pytest.raises(ProtocolError, match="release_predicate_type_invalid"):
        apply_request(
            lease, req(binding, peer, Operation.RELEASE, 3, "n3"),
            evidence_sealed="true", all_writer_handles_closed=True,
            job_terminated=True, durable_release_recorded=True,
        )


def test_request_resource_id_must_be_string():
    binding, peer = identities()
    request = req(binding, peer, Operation.USE, 1, "n1", "resource")
    with pytest.raises(ProtocolError, match="resource_id_type_invalid"):
        replace(request, resource_id=123).validate_shape()


def test_lease_state_and_replay_collections_must_have_valid_shape():
    binding, peer = identities()
    request = req(binding, peer, Operation.ACQUIRE, 1, "n1")
    with pytest.raises(ProtocolError, match="lease_state_shape_invalid"):
        apply_request(replace(Lease(binding), last_sequence=True), request)


def test_recovery_enters_unknown_and_never_infers_release():
    binding, peer = identities()
    lease = apply_request(Lease(binding), req(binding, peer, Operation.RECOVER, 1, "recover"))
    assert lease.state == LeaseState.UNKNOWN
    with pytest.raises(ProtocolError, match="operation_not_allowed_in_state"):
        apply_request(lease, req(binding, peer, Operation.RECOVER, 2, "recover-again"))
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



@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("request_id", "r" * 129, "request_id_required"),
        ("nonce", "n" * 257, "nonce_required"),
        ("channel_nonce", "c" * 257, "channel_nonce_required"),
        ("job_identity", "j" * 257, "job_identity_required"),
        ("resource_id", "x" * 513, "resource_id_invalid"),
        ("request_id", "bad\\nrequest", "request_id_required"),
    ],
)
def test_request_rejects_oversized_or_control_character_text(field, value, error):
    binding, peer = identities()
    request = req(binding, peer, Operation.USE, 1, "nonce", "resource")
    with pytest.raises(ProtocolError, match=error):
        replace(request, **{field: value}).validate_shape()


def test_process_identity_requires_bounded_image_id_and_canonical_sid_shape():
    binding, _ = identities()
    with pytest.raises(ProtocolError, match="process_identity_binding_missing"):
        replace(binding.w14, image_file_id="x" * 513).validate()
    with pytest.raises(ProtocolError, match="process_identity_sid_invalid"):
        replace(binding.w14, user_sid="not-a-sid").validate()
