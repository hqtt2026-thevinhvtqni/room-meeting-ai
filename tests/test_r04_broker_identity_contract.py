from __future__ import annotations

import pytest

from execution_host.r04_broker_identity_contract import (
    LOCAL_SERVICE_SID,
    LOCAL_SYSTEM_SID,
    BrokerIdentityProfile,
    IdentityContractError,
    ProfileState,
    ServiceSidType,
    assess_broker_identity_profile,
)


VALID_SERVICE_SID = "S-1-5-80-111-222-333-444-555"


def valid_profile(**overrides):
    values = {
        "service_name": "RoomHopWorkspaceBroker",
        "base_account_sid": LOCAL_SERVICE_SID,
        "service_sid": VALID_SERVICE_SID,
        "service_sid_type": ServiceSidType.UNRESTRICTED,
        "object_owner_sid": LOCAL_SYSTEM_SID,
        "dacl_profile_version": "R04-ACL-V1",
        "w14_direct_filesystem_access": False,
        "worker_broker_namespace_access": False,
        "worker_sealed_snapshot_read": True,
        "worker_output_root_write": True,
        "broker_service_sid_is_object_owner": False,
    }
    values.update(overrides)
    return BrokerIdentityProfile(**values)


def test_complete_declarative_profile_is_only_ready_for_review():
    assessment = assess_broker_identity_profile(valid_profile())
    assert assessment.state is ProfileState.READY_FOR_REVIEW
    assert assessment.blockers == ()


def test_default_unresolved_service_sid_type_fails_closed():
    profile = BrokerIdentityProfile(
        service_name="RoomHopWorkspaceBroker",
        service_sid=VALID_SERVICE_SID,
        dacl_profile_version="R04-ACL-V1",
    )
    assessment = assess_broker_identity_profile(profile)
    assert assessment.state is ProfileState.BLOCKED
    assert "broker_service_sid_type_unresolved" in assessment.blockers


@pytest.mark.parametrize(
    "service_sid",
    [
        "",
        "S-1-5-19",
        "S-1-5-18",
        "S-1-5-80-1-2-3-4",
        "S-1-5-80-1-2-3-4-4294967296",
        "S-1-5-80-1-2-3-4-5;D:(A;;FA;;;WD)",
    ],
)
def test_invalid_or_non_unique_service_sid_is_blocked(service_sid):
    assessment = assess_broker_identity_profile(
        valid_profile(service_sid=service_sid)
    )
    assert assessment.state is ProfileState.BLOCKED
    assert "broker_unique_service_sid_missing_or_invalid" in assessment.blockers


def test_wrong_base_account_is_blocked():
    assessment = assess_broker_identity_profile(
        valid_profile(base_account_sid=LOCAL_SYSTEM_SID)
    )
    assert "broker_base_account_must_be_local_service" in assessment.blockers


def test_invalid_service_name_and_dacl_version_are_blocked():
    assessment = assess_broker_identity_profile(
        valid_profile(service_name="bad/name", dacl_profile_version="latest")
    )
    assert "broker_service_name_invalid" in assessment.blockers
    assert "broker_dacl_profile_version_missing_or_invalid" in assessment.blockers


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("w14_direct_filesystem_access", True, "w14_direct_filesystem_access_forbidden"),
        ("worker_broker_namespace_access", True, "worker_broker_namespace_access_forbidden"),
        ("worker_sealed_snapshot_read", False, "worker_snapshot_read_required_by_current_contract"),
        ("worker_output_root_write", False, "worker_output_root_write_required_by_current_contract"),
        ("broker_service_sid_is_object_owner", True, "broker_service_sid_owner_not_approved"),
    ],
)
def test_privilege_boundary_invariants_fail_closed(field, value, expected):
    assessment = assess_broker_identity_profile(valid_profile(**{field: value}))
    assert assessment.state is ProfileState.BLOCKED
    assert expected in assessment.blockers


def test_non_boolean_security_flags_are_blocked():
    assessment = assess_broker_identity_profile(
        valid_profile(w14_direct_filesystem_access=1)
    )
    assert "w14_direct_filesystem_access_must_be_boolean" in assessment.blockers


def test_non_profile_input_is_rejected():
    with pytest.raises(IdentityContractError, match="broker_identity_profile_type_invalid"):
        assess_broker_identity_profile({"service_name": "not-a-dataclass"})


def test_service_sid_type_must_be_an_explicit_enum_value():
    assessment = assess_broker_identity_profile(
        valid_profile(service_sid_type="UNRESTRICTED")
    )
    assert "broker_service_sid_type_invalid" in assessment.blockers


def valid_startup_observation(**overrides):
    from execution_host.r04_broker_identity_contract import (
        BrokerStartupTokenObservation,
        TokenGroupObservation,
        TokenPrivilegeObservation,
        TokenType,
    )

    values = {
        "service_name": "RoomHopWorkspaceBroker",
        "token_user_sid": LOCAL_SERVICE_SID,
        "service_sid": VALID_SERVICE_SID,
        "process_id": 4321,
        "process_creation_time": 987654321,
        "image_file_id": "volume:file-id:broker.exe",
        "session_id": 0,
        "token_type": TokenType.PRIMARY,
        "integrity_sid": "S-1-16-8192",
        "token_groups": (
            TokenGroupObservation(VALID_SERVICE_SID, True, False),
            TokenGroupObservation("S-1-5-32-545", True, False),
        ),
        "restricting_sids": (),
        "privileges": (
            TokenPrivilegeObservation("SeChangeNotifyPrivilege", True),
            TokenPrivilegeObservation("SeImpersonatePrivilege", False),
        ),
    }
    values.update(overrides)
    return BrokerStartupTokenObservation(**values)


def test_complete_synthetic_startup_claims_are_only_ready_for_review():
    from execution_host.r04_broker_identity_contract import (
        StartupIdentityAssessment,
        assess_broker_startup_token_claims,
    )

    result = assess_broker_startup_token_claims(
        valid_profile(), valid_startup_observation()
    )
    assert isinstance(result, StartupIdentityAssessment)
    assert result.state is ProfileState.READY_FOR_REVIEW
    assert result.blockers == ()


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("service_name", "OtherService", "broker_startup_service_name_mismatch"),
        ("token_user_sid", LOCAL_SYSTEM_SID, "broker_startup_token_user_not_local_service"),
        ("service_sid", "S-1-5-80-1-2-3-4-5", "broker_startup_service_sid_mismatch"),
        ("process_id", True, "broker_startup_process_id_invalid"),
        ("process_creation_time", 0, "broker_startup_process_creation_time_invalid"),
        ("image_file_id", "", "broker_startup_image_file_id_invalid"),
        ("session_id", 1, "broker_startup_session_not_service_session"),
        ("token_type", "PRIMARY", "broker_startup_token_not_primary"),
        ("integrity_sid", "S-1-5-18", "broker_startup_integrity_sid_invalid"),
        ("token_groups", None, "broker_startup_token_groups_missing"),
        ("restricting_sids", None, "broker_startup_restricting_sids_missing"),
        ("privileges", None, "broker_startup_privileges_missing"),
    ],
)
def test_startup_identity_claim_mismatch_fails_closed(field, value, expected):
    from execution_host.r04_broker_identity_contract import assess_broker_startup_token_claims

    result = assess_broker_startup_token_claims(
        valid_profile(), valid_startup_observation(**{field: value})
    )
    assert result.state is ProfileState.BLOCKED
    assert expected in result.blockers


def test_service_sid_must_be_present_once_enabled_and_not_deny_only():
    from execution_host.r04_broker_identity_contract import (
        TokenGroupObservation,
        assess_broker_startup_token_claims,
    )

    missing = valid_startup_observation(token_groups=())
    duplicate = valid_startup_observation(
        token_groups=(
            TokenGroupObservation(VALID_SERVICE_SID, True, False),
            TokenGroupObservation(VALID_SERVICE_SID, True, False),
        )
    )
    disabled = valid_startup_observation(
        token_groups=(TokenGroupObservation(VALID_SERVICE_SID, False, False),)
    )
    deny_only = valid_startup_observation(
        token_groups=(TokenGroupObservation(VALID_SERVICE_SID, True, True),)
    )
    assert "broker_startup_service_sid_group_missing_or_duplicate" in (
        assess_broker_startup_token_claims(valid_profile(), missing).blockers
    )
    assert "broker_startup_duplicate_token_group" in (
        assess_broker_startup_token_claims(valid_profile(), duplicate).blockers
    )
    assert "broker_startup_service_sid_group_not_enabled" in (
        assess_broker_startup_token_claims(valid_profile(), disabled).blockers
    )
    assert "broker_startup_service_sid_group_not_enabled" in (
        assess_broker_startup_token_claims(valid_profile(), deny_only).blockers
    )


def test_token_group_and_restricting_sid_shapes_are_validated():
    from execution_host.r04_broker_identity_contract import (
        TokenGroupObservation,
        assess_broker_startup_token_claims,
    )

    malformed_group = valid_startup_observation(
        token_groups=(TokenGroupObservation("not-a-sid", True, False),)
    )
    malformed_restricted = valid_startup_observation(restricting_sids=("bad-sid",))
    duplicate_restricted = valid_startup_observation(
        restricting_sids=("S-1-5-32-545", "S-1-5-32-545")
    )
    assert "broker_startup_token_group_entry_invalid" in (
        assess_broker_startup_token_claims(valid_profile(), malformed_group).blockers
    )
    assert "broker_startup_restricting_sid_invalid" in (
        assess_broker_startup_token_claims(valid_profile(), malformed_restricted).blockers
    )
    assert "broker_startup_duplicate_restricting_sid" in (
        assess_broker_startup_token_claims(valid_profile(), duplicate_restricted).blockers
    )


def test_duplicate_or_malformed_privilege_claims_fail_closed():
    from execution_host.r04_broker_identity_contract import (
        TokenPrivilegeObservation,
        assess_broker_startup_token_claims,
    )

    duplicate = valid_startup_observation(
        privileges=(
            TokenPrivilegeObservation("SeChangeNotifyPrivilege", True),
            TokenPrivilegeObservation("SeChangeNotifyPrivilege", False),
        )
    )
    malformed = valid_startup_observation(privileges=("SeDebugPrivilege",))
    assert "broker_startup_duplicate_privilege" in (
        assess_broker_startup_token_claims(valid_profile(), duplicate).blockers
    )
    assert "broker_startup_privilege_entry_invalid" in (
        assess_broker_startup_token_claims(valid_profile(), malformed).blockers
    )


def test_startup_claim_assessment_cannot_override_unresolved_profile():
    from execution_host.r04_broker_identity_contract import assess_broker_startup_token_claims

    result = assess_broker_startup_token_claims(
        BrokerIdentityProfile(
            service_name="RoomHopWorkspaceBroker",
            service_sid=VALID_SERVICE_SID,
            dacl_profile_version="R04-ACL-V1",
        ),
        valid_startup_observation(),
    )
    assert result.state is ProfileState.BLOCKED
    assert "profile:broker_service_sid_type_unresolved" in result.blockers


def test_non_observation_input_is_rejected():
    from execution_host.r04_broker_identity_contract import (
        IdentityContractError,
        assess_broker_startup_token_claims,
    )

    with pytest.raises(
        IdentityContractError, match="broker_startup_observation_type_invalid"
    ):
        assess_broker_startup_token_claims(valid_profile(), {"token_user_sid": LOCAL_SERVICE_SID})


def valid_scm_binding(**before_overrides):
    from execution_host.r04_broker_identity_contract import (
        ScmProcessBindingObservation,
        ScmProcessSnapshot,
    )

    before = {
        "service_name": "RoomHopWorkspaceBroker",
        "service_state": "RUNNING",
        "process_id": 4321,
        "process_creation_time": 987654321,
        "configuration_fingerprint": "sha256:service-config-generation-1",
        "process_alive": True,
    }
    before.update(before_overrides)
    after = dict(before)
    return ScmProcessBindingObservation(
        before=ScmProcessSnapshot(**before),
        after=ScmProcessSnapshot(**after),
    )


def test_stable_scm_process_claims_are_only_ready_for_review():
    from execution_host.r04_broker_identity_contract import (
        ScmProcessBindingAssessment,
        assess_scm_process_binding_claims,
    )

    result = assess_scm_process_binding_claims(
        valid_profile(), valid_scm_binding(), valid_startup_observation()
    )
    assert isinstance(result, ScmProcessBindingAssessment)
    assert result.state is ProfileState.READY_FOR_REVIEW
    assert result.blockers == ()


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("service_state", "STOPPED", "scm_before_service_not_running"),
        ("process_id", 0, "scm_before_process_id_invalid"),
        ("process_creation_time", 0, "scm_before_process_creation_time_invalid"),
        ("configuration_fingerprint", "", "scm_before_configuration_fingerprint_invalid"),
        ("process_alive", False, "scm_before_process_not_confirmed_alive"),
    ],
)
def test_invalid_initial_scm_process_claims_fail_closed(field, value, expected):
    from execution_host.r04_broker_identity_contract import assess_scm_process_binding_claims

    result = assess_scm_process_binding_claims(
        valid_profile(), valid_scm_binding(**{field: value}), valid_startup_observation()
    )
    assert result.state is ProfileState.BLOCKED
    assert expected in result.blockers


@pytest.mark.parametrize(
    ("after_field", "after_value", "expected"),
    [
        ("process_id", 4322, "scm_process_id_changed_during_observation"),
        ("process_creation_time", 987654322, "scm_process_creation_time_changed_during_observation"),
        ("configuration_fingerprint", "sha256:service-config-generation-2",
         "scm_service_configuration_changed_during_observation"),
        ("service_state", "STOPPED", "scm_after_service_not_running"),
        ("process_alive", False, "scm_after_process_not_confirmed_alive"),
    ],
)
def test_scm_restart_or_configuration_race_fails_closed(after_field, after_value, expected):
    from execution_host.r04_broker_identity_contract import (
        ScmProcessBindingObservation,
        ScmProcessSnapshot,
        assess_scm_process_binding_claims,
    )

    base = {
        "service_name": "RoomHopWorkspaceBroker",
        "service_state": "RUNNING",
        "process_id": 4321,
        "process_creation_time": 987654321,
        "configuration_fingerprint": "sha256:service-config-generation-1",
        "process_alive": True,
    }
    after = dict(base)
    after[after_field] = after_value
    observation = ScmProcessBindingObservation(
        before=ScmProcessSnapshot(**base), after=ScmProcessSnapshot(**after)
    )
    result = assess_scm_process_binding_claims(
        valid_profile(), observation, valid_startup_observation()
    )
    assert result.state is ProfileState.BLOCKED
    assert expected in result.blockers


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("process_id", 9999, "scm_token_process_id_mismatch"),
        ("process_creation_time", 123, "scm_token_process_creation_time_mismatch"),
    ],
)
def test_scm_binding_must_match_startup_token_process_claims(field, value, expected):
    from execution_host.r04_broker_identity_contract import assess_scm_process_binding_claims

    token = valid_startup_observation(**{field: value})
    result = assess_scm_process_binding_claims(
        valid_profile(), valid_scm_binding(), token
    )
    assert result.state is ProfileState.BLOCKED
    assert expected in result.blockers


def test_scm_binding_rejects_invalid_profile_before_comparing_claims():
    from execution_host.r04_broker_identity_contract import (
        BrokerIdentityProfile,
        assess_scm_process_binding_claims,
    )

    invalid_profile = BrokerIdentityProfile(
        service_name="RoomHopWorkspaceBroker",
        service_sid="",
        dacl_profile_version="",
    )
    result = assess_scm_process_binding_claims(
        invalid_profile, valid_scm_binding(), valid_startup_observation()
    )
    assert result.state is ProfileState.BLOCKED
    assert "profile:broker_unique_service_sid_missing_or_invalid" in result.blockers


def test_scm_binding_rejects_startup_token_claims_that_do_not_match_profile():
    from execution_host.r04_broker_identity_contract import assess_scm_process_binding_claims

    token = valid_startup_observation(service_name="DifferentBroker")
    result = assess_scm_process_binding_claims(
        valid_profile(), valid_scm_binding(), token
    )
    assert result.state is ProfileState.BLOCKED
    assert "token:broker_startup_service_name_mismatch" in result.blockers


def test_scm_binding_rejects_non_profile_input():
    from execution_host.r04_broker_identity_contract import (
        IdentityContractError,
        assess_scm_process_binding_claims,
    )

    with pytest.raises(IdentityContractError, match="broker_identity_profile_type_invalid"):
        assess_scm_process_binding_claims(
            None, valid_scm_binding(), valid_startup_observation()
        )


def test_non_scm_binding_input_is_rejected():
    from execution_host.r04_broker_identity_contract import (
        IdentityContractError,
        assess_scm_process_binding_claims,
    )

    with pytest.raises(
        IdentityContractError, match="scm_process_binding_observation_type_invalid"
    ):
        assess_scm_process_binding_claims(
            valid_profile(), {}, valid_startup_observation()
        )


def valid_named_pipe_peer_claim(**overrides):
    from execution_host.r04_broker_identity_contract import NamedPipePeerClaim

    values = {
        "pipe_client_process_id": 7654,
        "pipe_client_session_id": 2,
        "process_id": 7654,
        "process_creation_time": 123456789,
        "process_session_id": 2,
        "process_image_file_id": "volume:file-id:w14.exe",
        "token_user_sid": "S-1-5-21-100-200-300-1001",
        "token_session_id": 2,
        "token_authentication_id": "LUID:0x0000000000123456",
        "pipe_instance_id": "pipe-instance-generation-42",
        "process_token_user_sid": "S-1-5-21-100-200-300-1001",
        "process_token_authentication_id": "LUID:0x0000000000123456",
        "connected": True,
        "impersonation_succeeded": True,
        "impersonation_reverted": True,
        "process_alive": True,
    }
    values.update(overrides)
    return NamedPipePeerClaim(**values)


def test_consistent_named_pipe_peer_claims_are_only_ready_for_review():
    from execution_host.r04_broker_identity_contract import (
        NamedPipePeerAssessment,
        assess_named_pipe_peer_claims,
    )

    result = assess_named_pipe_peer_claims(valid_named_pipe_peer_claim())
    assert isinstance(result, NamedPipePeerAssessment)
    assert result.state is ProfileState.READY_FOR_REVIEW
    assert result.blockers == ()


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("pipe_client_process_id", 9999, "named_pipe_client_pid_process_mismatch"),
        ("process_id", 0, "named_pipe_process_id_invalid"),
        ("process_creation_time", True, "named_pipe_process_creation_time_invalid"),
        ("pipe_client_session_id", 1, "named_pipe_client_session_process_mismatch"),
        ("process_session_id", 3, "named_pipe_client_session_process_mismatch"),
        ("token_session_id", 4, "named_pipe_process_token_session_mismatch"),
        ("connected", False, "named_pipe_connection_not_confirmed"),
        ("impersonation_succeeded", False, "named_pipe_client_impersonation_not_confirmed"),
        ("impersonation_reverted", False, "named_pipe_impersonation_revert_not_confirmed"),
        ("process_image_file_id", "", "named_pipe_process_image_id_invalid"),
        ("token_user_sid", "not-a-sid", "named_pipe_token_user_sid_invalid"),
        ("token_authentication_id", "", "named_pipe_token_authentication_id_invalid"),
        ("pipe_instance_id", "", "named_pipe_pipe_instance_id_invalid"),
    ],
)
def test_named_pipe_peer_mismatch_or_cleanup_failure_fails_closed(field, value, expected):
    from execution_host.r04_broker_identity_contract import assess_named_pipe_peer_claims

    result = assess_named_pipe_peer_claims(
        valid_named_pipe_peer_claim(**{field: value})
    )
    assert result.state is ProfileState.BLOCKED
    assert expected in result.blockers


def test_non_named_pipe_peer_claim_input_is_rejected():
    from execution_host.r04_broker_identity_contract import (
        IdentityContractError,
        assess_named_pipe_peer_claims,
    )

    with pytest.raises(
        IdentityContractError, match="named_pipe_peer_claim_type_invalid"
    ):
        assess_named_pipe_peer_claims({})


def valid_pipe_channel(**overrides):
    from execution_host.r04_broker_identity_contract import PipeChannelState

    values = {
        "connection_generation": 7,
        "channel_nonce": "broker-challenge-generation-7",
        "lease_generation": 3,
        "policy_epoch": 12,
        "pipe_instance_id": "pipe-instance-generation-42",
        "lease_id": "lease-001",
    }
    values.update(overrides)
    return PipeChannelState(**values)


def valid_pipe_request(**overrides):
    from execution_host.r04_broker_identity_contract import PipeRequestClaim

    values = {
        "lease_id": "lease-001",
        "operation": "USE",
        "binding_fingerprint": "sha256:" + "c" * 64,
        "connection_generation": 7,
        "channel_nonce": "broker-challenge-generation-7",
        "lease_generation": 3,
        "policy_epoch": 12,
        "sequence": 1,
        "request_id": "request-001",
        "request_nonce": "nonce-001",
        "canonical_digest": "a" * 64,
    }
    values.update(overrides)
    return PipeRequestClaim(**values)


def test_pipe_channel_accepts_next_sequence_as_non_authoritative_claim():
    from execution_host.r04_broker_identity_contract import assess_pipe_channel_request

    result = assess_pipe_channel_request(valid_pipe_channel(), valid_pipe_request())
    assert result.state is ProfileState.READY_FOR_REVIEW
    assert result.next_channel.last_sequence == 1
    assert result.next_channel.accepted_requests == (("request-001", "nonce-001", "a" * 64),)


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("connection_generation", 6, "pipe_stale_connection_generation"),
        ("channel_nonce", "old-channel", "pipe_channel_nonce_mismatch"),
        ("lease_generation", 2, "pipe_stale_lease_generation"),
        ("policy_epoch", 11, "pipe_stale_policy_epoch"),
        ("sequence", 2, "pipe_sequence_gap_or_replay"),
        ("sequence", 0, "pipe_request_sequence_invalid"),
        ("canonical_digest", "not-a-digest", "pipe_request_canonical_digest_invalid"),
    ],
)
def test_pipe_channel_rejects_stale_or_malformed_request(field, value, expected):
    from execution_host.r04_broker_identity_contract import assess_pipe_channel_request

    result = assess_pipe_channel_request(
        valid_pipe_channel(), valid_pipe_request(**{field: value})
    )
    assert result.state is ProfileState.BLOCKED
    assert expected in result.blockers
    assert result.next_channel is None


def test_closed_pipe_channel_rejects_late_messages():
    from execution_host.r04_broker_identity_contract import (
        assess_pipe_channel_request,
        close_pipe_channel,
    )

    closed = close_pipe_channel(valid_pipe_channel())
    result = assess_pipe_channel_request(closed, valid_pipe_request())
    assert result.state is ProfileState.BLOCKED
    assert "pipe_connection_generation_closed" in result.blockers
    assert closed.channel_nonce == ""


def test_pipe_channel_duplicate_request_id_requires_durable_receipt_reconciliation():
    from execution_host.r04_broker_identity_contract import (
        PipeChannelState,
        assess_pipe_channel_request,
    )

    channel = PipeChannelState(
        lease_id="lease-001",
        connection_generation=7,
        channel_nonce="broker-challenge-generation-7",
        lease_generation=3,
        policy_epoch=12,
        pipe_instance_id="pipe-instance-generation-42",
        last_sequence=1,
        accepted_requests=(("request-001", "nonce-001", "a" * 64),),
    )
    same = valid_pipe_request(sequence=2)
    result = assess_pipe_channel_request(channel, same)
    assert result.state is ProfileState.BLOCKED
    assert "pipe_request_id_replay_same_digest_requires_receipt" in result.blockers

    conflict = valid_pipe_request(sequence=2, canonical_digest="b" * 64)
    result = assess_pipe_channel_request(channel, conflict)
    assert "pipe_request_id_replay_digest_conflict" in result.blockers


def test_pipe_channel_duplicate_nonce_is_rejected():
    from execution_host.r04_broker_identity_contract import (
        PipeChannelState,
        assess_pipe_channel_request,
    )

    channel = PipeChannelState(
        lease_id="lease-001",
        connection_generation=7,
        channel_nonce="broker-challenge-generation-7",
        lease_generation=3,
        policy_epoch=12,
        pipe_instance_id="pipe-instance-generation-42",
        last_sequence=1,
        accepted_requests=(("request-old", "nonce-001", "a" * 64),),
    )
    result = assess_pipe_channel_request(
        channel, valid_pipe_request(sequence=2, request_id="request-new")
    )
    assert result.state is ProfileState.BLOCKED
    assert "pipe_request_nonce_replay" in result.blockers


def test_pipe_channel_transition_is_pure_and_does_not_mutate_prior_state():
    from execution_host.r04_broker_identity_contract import assess_pipe_channel_request

    original = valid_pipe_channel()
    result = assess_pipe_channel_request(original, valid_pipe_request())
    assert original.last_sequence == 0
    assert original.accepted_requests == ()
    assert result.next_channel.last_sequence == 1



def test_pipe_channel_rejects_malformed_history_digest_and_duplicate_history():
    from execution_host.r04_broker_identity_contract import (
        PipeChannelState,
        assess_pipe_channel_request,
    )

    malformed = PipeChannelState(
        lease_id="lease-001",
        connection_generation=7,
        channel_nonce="broker-challenge-generation-7",
        lease_generation=3,
        policy_epoch=12,
        pipe_instance_id="pipe-instance-generation-42",
        accepted_requests=(("old-id", "old-nonce", "not-a-digest"),),
    )
    result = assess_pipe_channel_request(malformed, valid_pipe_request())
    assert result.state is ProfileState.BLOCKED
    assert "pipe_accepted_request_history_invalid" in result.blockers

    duplicate = PipeChannelState(
        lease_id="lease-001",
        connection_generation=7,
        channel_nonce="broker-challenge-generation-7",
        lease_generation=3,
        policy_epoch=12,
        pipe_instance_id="pipe-instance-generation-42",
        accepted_requests=(
            ("old-id", "nonce-a", "a" * 64),
            ("old-id", "nonce-b", "b" * 64),
        ),
    )
    result = assess_pipe_channel_request(duplicate, valid_pipe_request())
    assert result.state is ProfileState.BLOCKED
    assert "pipe_accepted_request_history_duplicate_request_id" in result.blockers


def test_pipe_channel_rejects_oversized_integer_and_history_capacity():
    from execution_host.r04_broker_identity_contract import (
        PipeChannelState,
        assess_pipe_channel_request,
    )

    oversized = valid_pipe_channel(connection_generation=0x100000000)
    result = assess_pipe_channel_request(oversized, valid_pipe_request())
    assert result.state is ProfileState.BLOCKED
    assert "pipe_connection_generation_invalid" in result.blockers

    full = PipeChannelState(
        lease_id="lease-001",
        connection_generation=7,
        channel_nonce="broker-challenge-generation-7",
        lease_generation=3,
        policy_epoch=12,
        pipe_instance_id="pipe-instance-generation-42",
        accepted_requests=tuple(
            (f"id-{i}", f"nonce-{i}", "a" * 64) for i in range(4096)
        ),
    )
    result = assess_pipe_channel_request(full, valid_pipe_request())
    assert result.state is ProfileState.BLOCKED
    assert "pipe_accepted_request_history_capacity_exhausted" in result.blockers


def test_close_pipe_channel_rejects_malformed_numeric_state():
    from execution_host.r04_broker_identity_contract import (
        IdentityContractError,
        close_pipe_channel,
    )

    malformed = valid_pipe_channel(connection_generation=True)
    with pytest.raises(
        IdentityContractError, match="pipe_channel_state_numeric_field_invalid"
    ):
        close_pipe_channel(malformed)



@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        (
            {"accepted_requests": (("id", "nonce", "bad-digest"),)},
            "pipe_channel_state_history_invalid",
        ),
        (
            {"accepted_requests": (("id", "nonce", "a" * 64),), "last_sequence": 0},
            "pipe_channel_state_history_sequence_invalid",
        ),
        (
            {"channel_nonce": ""},
            "pipe_channel_state_nonce_invalid",
        ),
    ],
)
def test_close_pipe_channel_rejects_inconsistent_state(overrides, message):
    from execution_host.r04_broker_identity_contract import (
        IdentityContractError,
        close_pipe_channel,
    )

    with pytest.raises(IdentityContractError, match=message):
        close_pipe_channel(valid_pipe_channel(**overrides))


def test_close_pipe_channel_is_idempotent_for_already_closed_valid_state():
    from execution_host.r04_broker_identity_contract import close_pipe_channel

    closed = close_pipe_channel(valid_pipe_channel())
    assert close_pipe_channel(closed) == closed


def test_restricting_sid_validation_is_bounded_and_never_raises_on_unhashable_claims():
    from execution_host.r04_broker_identity_contract import assess_broker_startup_token_claims

    oversized_subauthority = valid_startup_observation(
        restricting_sids=("S-1-5-4294967296",)
    )
    oversized_authority = valid_startup_observation(
        restricting_sids=("S-1-281474976710656-1",)
    )
    unhashable_claim = valid_startup_observation(
        restricting_sids=(["S-1-5-32-545"],)
    )

    for observation in (oversized_subauthority, oversized_authority, unhashable_claim):
        result = assess_broker_startup_token_claims(valid_profile(), observation)
        assert result.state is ProfileState.BLOCKED
        assert "broker_startup_restricting_sid_invalid" in result.blockers


def test_general_sid_validator_rejects_invalid_revision_and_too_many_subauthorities():
    from execution_host.r04_broker_identity_contract import assess_broker_startup_token_claims

    invalid_revision = valid_startup_observation(
        restricting_sids=("S-2-5-32-545",)
    )
    too_many = valid_startup_observation(
        restricting_sids=("S-1-5-" + "-".join(str(i) for i in range(16)),)
    )

    for observation in (invalid_revision, too_many):
        result = assess_broker_startup_token_claims(valid_profile(), observation)
        assert result.state is ProfileState.BLOCKED
        assert "broker_startup_restricting_sid_invalid" in result.blockers


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("integrity_sid", "S-1-16-4294967296", "broker_startup_integrity_sid_invalid"),
        ("integrity_sid", "S-1-16-8192-1", "broker_startup_integrity_sid_invalid"),
    ],
)
def test_integrity_sid_must_be_a_bounded_mandatory_label_sid(field, value, expected):
    from execution_host.r04_broker_identity_contract import assess_broker_startup_token_claims

    result = assess_broker_startup_token_claims(
        valid_profile(), valid_startup_observation(**{field: value})
    )
    assert result.state is ProfileState.BLOCKED
    assert expected in result.blockers


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("pipe_client_process_id", 0x100000000, "named_pipe_pipe_client_process_id_invalid"),
        ("process_id", 0x100000000, "named_pipe_process_id_invalid"),
        ("process_creation_time", 0x10000000000000000, "named_pipe_process_creation_time_invalid"),
        ("token_session_id", 0x100000000, "named_pipe_token_session_id_invalid"),
    ],
)
def test_named_pipe_peer_numeric_claims_obey_windows_field_bounds(field, value, expected):
    from execution_host.r04_broker_identity_contract import assess_named_pipe_peer_claims

    result = assess_named_pipe_peer_claims(
        valid_named_pipe_peer_claim(**{field: value})
    )
    assert result.state is ProfileState.BLOCKED
    assert expected in result.blockers


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("process_id", 0x100000000, "broker_startup_process_id_invalid"),
        ("process_creation_time", 0x10000000000000000, "broker_startup_process_creation_time_invalid"),
    ],
)
def test_startup_process_identity_claims_obey_windows_field_bounds(field, value, expected):
    from execution_host.r04_broker_identity_contract import assess_broker_startup_token_claims

    result = assess_broker_startup_token_claims(
        valid_profile(), valid_startup_observation(**{field: value})
    )
    assert result.state is ProfileState.BLOCKED
    assert expected in result.blockers


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("process_id", 0x100000000, "scm_before_process_id_invalid"),
        ("process_creation_time", 0x10000000000000000, "scm_before_process_creation_time_invalid"),
    ],
)
def test_scm_process_identity_claims_obey_windows_field_bounds(field, value, expected):
    from execution_host.r04_broker_identity_contract import assess_scm_process_binding_claims

    result = assess_scm_process_binding_claims(
        valid_profile(), valid_scm_binding(**{field: value}), valid_startup_observation()
    )
    assert result.state is ProfileState.BLOCKED
    assert expected in result.blockers


def test_pipe_channel_rejects_history_ahead_of_sequence_watermark():
    from execution_host.r04_broker_identity_contract import (
        PipeChannelState,
        assess_pipe_channel_request,
    )

    inconsistent = PipeChannelState(
        lease_id="lease-001",
        connection_generation=7,
        channel_nonce="broker-challenge-generation-7",
        lease_generation=3,
        policy_epoch=12,
        pipe_instance_id="pipe-instance-generation-42",
        last_sequence=0,
        accepted_requests=(("old-id", "old-nonce", "a" * 64),),
    )
    result = assess_pipe_channel_request(inconsistent, valid_pipe_request())
    assert result.state is ProfileState.BLOCKED
    assert "pipe_accepted_request_history_sequence_invalid" in result.blockers
    assert result.next_channel is None


def test_pipe_channel_rejects_history_short_of_sequence_watermark():
    from execution_host.r04_broker_identity_contract import (
        PipeChannelState,
        assess_pipe_channel_request,
    )

    inconsistent = PipeChannelState(
        lease_id="lease-001",
        connection_generation=7,
        channel_nonce="broker-challenge-generation-7",
        lease_generation=3,
        policy_epoch=12,
        pipe_instance_id="pipe-instance-generation-42",
        last_sequence=2,
        accepted_requests=(("only-one-record", "nonce-one", "a" * 64),),
    )
    result = assess_pipe_channel_request(
        inconsistent, valid_pipe_request(sequence=3, request_id="next-id", request_nonce="next-nonce")
    )
    assert result.state is ProfileState.BLOCKED
    assert "pipe_accepted_request_history_sequence_invalid" in result.blockers
    assert result.next_channel is None


def test_close_pipe_channel_rejects_history_short_of_sequence_watermark():
    from execution_host.r04_broker_identity_contract import (
        IdentityContractError,
        close_pipe_channel,
    )

    inconsistent = valid_pipe_channel(
        last_sequence=2,
        accepted_requests=(("only-one-record", "nonce-one", "a" * 64),),
    )
    with pytest.raises(
        IdentityContractError, match="pipe_channel_state_history_sequence_invalid"
    ):
        close_pipe_channel(inconsistent)

@pytest.mark.parametrize(
    "field",
    ["connection_generation", "lease_generation", "policy_epoch"],
)
def test_close_pipe_channel_requires_positive_generation_fields(field):
    from execution_host.r04_broker_identity_contract import (
        IdentityContractError,
        close_pipe_channel,
    )

    with pytest.raises(
        IdentityContractError, match="pipe_channel_state_numeric_field_invalid"
    ):
        close_pipe_channel(valid_pipe_channel(**{field: 0}))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("process_token_user_sid", "S-1-5-21-100-200-300-1002"),
        ("process_token_authentication_id", "LUID:0x0000000000654321"),
    ],
)
def test_named_pipe_does_not_assume_primary_and_impersonation_tokens_are_equal(field, value):
    from execution_host.r04_broker_identity_contract import assess_named_pipe_peer_claims

    result = assess_named_pipe_peer_claims(valid_named_pipe_peer_claim(**{field: value}))
    assert result.state is ProfileState.READY_FOR_REVIEW
    assert result.blockers == ()


def test_named_pipe_process_token_sid_still_requires_valid_sid():
    from execution_host.r04_broker_identity_contract import assess_named_pipe_peer_claims

    result = assess_named_pipe_peer_claims(
        valid_named_pipe_peer_claim(process_token_user_sid="malformed-sid")
    )
    assert result.state is ProfileState.BLOCKED
    assert "named_pipe_process_token_user_sid_invalid" in result.blockers


def test_named_pipe_peer_process_must_be_alive():
    from execution_host.r04_broker_identity_contract import assess_named_pipe_peer_claims

    result = assess_named_pipe_peer_claims(valid_named_pipe_peer_claim(process_alive=False))
    assert result.state is ProfileState.BLOCKED
    assert "named_pipe_peer_process_not_alive" in result.blockers


def test_pipe_channel_peer_binding_requires_same_pipe_instance():
    from execution_host.r04_broker_identity_contract import (
        assess_pipe_channel_peer_binding,
    )

    matched = assess_pipe_channel_peer_binding(
        valid_pipe_channel(), valid_named_pipe_peer_claim()
    )
    assert matched.state is ProfileState.READY_FOR_REVIEW
    assert matched.blockers == ()

    mismatched = assess_pipe_channel_peer_binding(
        valid_pipe_channel(),
        valid_named_pipe_peer_claim(pipe_instance_id="different-pipe-instance"),
    )
    assert mismatched.state is ProfileState.BLOCKED
    assert "pipe_channel_peer_instance_mismatch" in mismatched.blockers


def test_pipe_channel_peer_binding_rejects_closed_channel_and_dead_peer():
    from execution_host.r04_broker_identity_contract import (
        assess_pipe_channel_peer_binding,
        close_pipe_channel,
    )

    closed = close_pipe_channel(valid_pipe_channel())
    result = assess_pipe_channel_peer_binding(
        closed, valid_named_pipe_peer_claim(process_alive=False)
    )
    assert result.state is ProfileState.BLOCKED
    assert "pipe_connection_generation_closed" in result.blockers
    assert "named_pipe_peer_process_not_alive" in result.blockers


@pytest.mark.parametrize("pipe_instance_id", ["", "   ", "bad\x00instance"])
def test_pipe_channel_rejects_invalid_pipe_instance_identity(pipe_instance_id):
    from execution_host.r04_broker_identity_contract import assess_pipe_channel_request

    result = assess_pipe_channel_request(
        valid_pipe_channel(pipe_instance_id=pipe_instance_id), valid_pipe_request()
    )
    assert result.state is ProfileState.BLOCKED
    assert "pipe_channel_instance_id_invalid" in result.blockers
    assert result.next_channel is None


def test_close_pipe_channel_rejects_invalid_pipe_instance_identity():
    from execution_host.r04_broker_identity_contract import (
        IdentityContractError,
        close_pipe_channel,
    )

    with pytest.raises(
        IdentityContractError, match="pipe_channel_state_instance_id_invalid"
    ):
        close_pipe_channel(valid_pipe_channel(pipe_instance_id=""))


def test_pipe_reconnect_requires_closed_prior_and_fresh_higher_generation():
    from execution_host.r04_broker_identity_contract import (
        assess_pipe_reconnect_claims,
        close_pipe_channel,
    )

    previous = close_pipe_channel(valid_pipe_channel())
    replacement = valid_pipe_channel(
        connection_generation=8,
        channel_nonce="broker-challenge-generation-8",
        pipe_instance_id="pipe-instance-generation-43",
    )
    result = assess_pipe_reconnect_claims(previous, replacement)
    assert result.state is ProfileState.READY_FOR_REVIEW
    assert result.blockers == ()


@pytest.mark.parametrize(
    ("replacement_overrides", "expected"),
    [
        ({"connection_generation": 7}, "pipe_reconnect_generation_not_strictly_newer"),
        ({"channel_nonce": "broker-challenge-generation-7"}, "pipe_reconnect_channel_nonce_reused"),
        ({"pipe_instance_id": "pipe-instance-generation-42"}, "pipe_reconnect_pipe_instance_reused"),
        ({"lease_generation": 4}, "pipe_reconnect_lease_generation_changed"),
        ({"policy_epoch": 13}, "pipe_reconnect_policy_epoch_changed"),
        ({"last_sequence": 1, "accepted_requests": (("old", "old-nonce", "a" * 64),)},
         "pipe_reconnect_replacement_channel_not_fresh"),
    ],
)
def test_pipe_reconnect_rejects_stale_or_reused_generation_state(
    replacement_overrides, expected
):
    from execution_host.r04_broker_identity_contract import (
        assess_pipe_reconnect_claims,
        close_pipe_channel,
    )

    previous = close_pipe_channel(valid_pipe_channel())
    replacement_values = {
        "connection_generation": 8,
        "channel_nonce": "broker-challenge-generation-8",
        "pipe_instance_id": "pipe-instance-generation-43",
    }
    replacement_values.update(replacement_overrides)
    replacement = valid_pipe_channel(**replacement_values)
    result = assess_pipe_reconnect_claims(previous, replacement)
    assert result.state is ProfileState.BLOCKED
    assert expected in result.blockers


def test_pipe_reconnect_rejects_previous_generation_that_is_still_open():
    from execution_host.r04_broker_identity_contract import assess_pipe_reconnect_claims

    result = assess_pipe_reconnect_claims(
        valid_pipe_channel(),
        valid_pipe_channel(
            connection_generation=8,
            channel_nonce="broker-challenge-generation-8",
            pipe_instance_id="pipe-instance-generation-43",
        ),
    )
    assert result.state is ProfileState.BLOCKED
    assert "pipe_reconnect_previous_generation_not_closed" in result.blockers


def test_reconnected_request_matching_committed_receipt_is_replayed_without_dispatch():
    from execution_host.r04_broker_identity_contract import (
        DurableReceiptClaim,
        DurableReceiptStatus,
        assess_reconnected_request_receipt,
    )

    request = valid_pipe_request()
    receipt = DurableReceiptClaim(
        status=DurableReceiptStatus.COMMITTED,
        lease_id=request.lease_id,
        lease_generation=request.lease_generation,
        sequence=request.sequence,
        operation=request.operation,
        binding_fingerprint=request.binding_fingerprint,
        request_id=request.request_id,
        request_nonce=request.request_nonce,
        canonical_digest=request.canonical_digest,
        policy_epoch=request.policy_epoch,
        receipt_id="receipt-0001",
        receipt_digest="b" * 64,
    )
    result = assess_reconnected_request_receipt(request, receipt)
    assert result.state is ProfileState.READY_FOR_REVIEW
    assert result.disposition == "REPLAY_COMMITTED_REQUEST_RECEIPT_NO_REDISPATCH"
    assert result.blockers == ()


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        ("UNKNOWN", "pipe_durable_receipt_unknown_requires_reconciliation"),
        ("NOT_FOUND", "pipe_durable_receipt_not_found_requires_reconciliation"),
        ("IN_PROGRESS", "pipe_durable_receipt_in_progress_requires_reconciliation"),
        ("CONFLICT", "pipe_durable_receipt_conflict_requires_reconciliation"),
    ],
)
def test_reconnected_request_unknown_or_absent_receipt_never_allows_redispatch(
    status, expected
):
    from execution_host.r04_broker_identity_contract import (
        DurableReceiptClaim,
        DurableReceiptStatus,
        assess_reconnected_request_receipt,
    )

    request = valid_pipe_request()
    receipt = DurableReceiptClaim(
        status=DurableReceiptStatus(status),
        lease_id=request.lease_id,
        lease_generation=request.lease_generation,
        sequence=request.sequence,
        operation=request.operation,
        binding_fingerprint=request.binding_fingerprint,
        request_id=request.request_id,
        request_nonce=request.request_nonce,
        canonical_digest=request.canonical_digest,
        policy_epoch=request.policy_epoch,
    )
    result = assess_reconnected_request_receipt(request, receipt)
    assert result.state is ProfileState.BLOCKED
    assert result.disposition == "HOLD_UNKNOWN_NO_REDISPATCH"
    assert expected in result.blockers


def test_reconnected_request_receipt_identity_mismatch_is_blocked():
    from execution_host.r04_broker_identity_contract import (
        DurableReceiptClaim,
        DurableReceiptStatus,
        assess_reconnected_request_receipt,
    )

    request = valid_pipe_request()
    receipt = DurableReceiptClaim(
        status=DurableReceiptStatus.COMMITTED,
        lease_id=request.lease_id,
        lease_generation=request.lease_generation,
        sequence=request.sequence,
        operation=request.operation,
        binding_fingerprint=request.binding_fingerprint,
        request_id=request.request_id,
        request_nonce=request.request_nonce,
        canonical_digest="c" * 64,
        policy_epoch=request.policy_epoch,
        receipt_id="receipt-0001",
        receipt_digest="b" * 64,
    )
    result = assess_reconnected_request_receipt(request, receipt)
    assert result.state is ProfileState.BLOCKED
    assert result.disposition == "HOLD_UNKNOWN_NO_REDISPATCH"
    assert "pipe_durable_receipt_digest_mismatch" in result.blockers


def test_close_pipe_channel_retains_retired_nonce_for_reconnect_fence():
    from execution_host.r04_broker_identity_contract import close_pipe_channel

    original = valid_pipe_channel()
    closed = close_pipe_channel(original)
    assert closed.channel_nonce == ""
    assert closed.retired_channel_nonce == original.channel_nonce
    assert close_pipe_channel(closed) == closed


def test_active_pipe_channel_rejects_retired_nonce():
    from execution_host.r04_broker_identity_contract import assess_pipe_channel_request

    result = assess_pipe_channel_request(
        valid_pipe_channel(retired_channel_nonce="retired-challenge"),
        valid_pipe_request(),
    )
    assert result.state is ProfileState.BLOCKED
    assert "pipe_channel_retired_nonce_present_on_open_channel" in result.blockers


def test_reconnect_nonce_reuse_is_compared_with_retired_prior_nonce():
    from execution_host.r04_broker_identity_contract import (
        assess_pipe_reconnect_claims,
        close_pipe_channel,
    )

    previous = close_pipe_channel(valid_pipe_channel())
    replacement = valid_pipe_channel(
        connection_generation=8,
        channel_nonce=previous.retired_channel_nonce,
        pipe_instance_id="pipe-instance-generation-43",
    )
    result = assess_pipe_reconnect_claims(previous, replacement)
    assert result.state is ProfileState.BLOCKED
    assert "pipe_reconnect_channel_nonce_reused" in result.blockers


def test_pipe_request_is_bound_to_lease_operation_and_binding_fingerprint():
    from execution_host.r04_broker_identity_contract import assess_pipe_channel_request

    bad_lease = assess_pipe_channel_request(
        valid_pipe_channel(), valid_pipe_request(lease_id="other-lease")
    )
    assert bad_lease.state is ProfileState.BLOCKED
    assert "pipe_request_lease_id_mismatch" in bad_lease.blockers

    bad_operation = assess_pipe_channel_request(
        valid_pipe_channel(), valid_pipe_request(operation="RELEASE")
    )
    assert bad_operation.state is ProfileState.BLOCKED
    assert "pipe_request_operation_invalid" in bad_operation.blockers

    bad_fingerprint = assess_pipe_channel_request(
        valid_pipe_channel(), valid_pipe_request(binding_fingerprint="unverified")
    )
    assert bad_fingerprint.state is ProfileState.BLOCKED
    assert "pipe_request_binding_fingerprint_invalid" in bad_fingerprint.blockers


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("lease_id", "other-lease", "pipe_durable_receipt_lease_id_mismatch"),
        ("sequence", 2, "pipe_durable_receipt_sequence_mismatch"),
        ("operation", "FINALIZE_BEGIN", "pipe_durable_receipt_operation_mismatch"),
        ("binding_fingerprint", "sha256:" + "d" * 64,
         "pipe_durable_receipt_binding_fingerprint_mismatch"),
    ],
)
def test_reconnected_receipt_requires_full_lease_request_identity(field, value, expected):
    from execution_host.r04_broker_identity_contract import (
        DurableReceiptClaim,
        DurableReceiptStatus,
        assess_reconnected_request_receipt,
    )

    request = valid_pipe_request()
    values = {
        "status": DurableReceiptStatus.COMMITTED,
        "lease_id": request.lease_id,
        "lease_generation": request.lease_generation,
        "sequence": request.sequence,
        "operation": request.operation,
        "binding_fingerprint": request.binding_fingerprint,
        "request_id": request.request_id,
        "request_nonce": request.request_nonce,
        "canonical_digest": request.canonical_digest,
        "policy_epoch": request.policy_epoch,
        "receipt_id": "receipt-0001",
        "receipt_digest": "b" * 64,
    }
    values[field] = value
    result = assess_reconnected_request_receipt(request, DurableReceiptClaim(**values))
    assert result.state is ProfileState.BLOCKED
    assert expected in result.blockers


def test_pipe_reconnect_cannot_switch_lease_identity():
    from execution_host.r04_broker_identity_contract import (
        assess_pipe_reconnect_claims,
        close_pipe_channel,
    )

    previous = close_pipe_channel(valid_pipe_channel())
    replacement = valid_pipe_channel(
        connection_generation=8,
        channel_nonce="broker-challenge-generation-8",
        pipe_instance_id="pipe-instance-generation-43",
        lease_id="different-lease",
    )
    result = assess_pipe_reconnect_claims(previous, replacement)
    assert result.state is ProfileState.BLOCKED
    assert "pipe_reconnect_lease_id_changed" in result.blockers


def test_pipe_request_unhashable_operation_fails_closed_without_exception():
    from execution_host.r04_broker_identity_contract import assess_pipe_channel_request

    result = assess_pipe_channel_request(
        valid_pipe_channel(), valid_pipe_request(operation=["USE"])
    )
    assert result.state is ProfileState.BLOCKED
    assert "pipe_request_operation_invalid" in result.blockers
