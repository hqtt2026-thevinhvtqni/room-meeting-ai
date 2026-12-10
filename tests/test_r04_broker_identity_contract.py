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
