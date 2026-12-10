"""Non-authoritative R-04 Broker identity profile contract.

Pure data validation only. This module does not inspect Windows tokens, query
SCM, authenticate named-pipe peers, calculate service SIDs, create accounts or
services, modify ACLs, or authorize execution. A READY_FOR_REVIEW assessment
is not runtime evidence and never opens a gate.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
import re


LOCAL_SERVICE_SID = "S-1-5-19"
LOCAL_SYSTEM_SID = "S-1-5-18"


class IdentityContractError(ValueError):
    """Malformed Broker identity profile input."""


class ServiceSidType(str, Enum):
    UNRESOLVED = "UNRESOLVED"
    UNRESTRICTED = "UNRESTRICTED"
    RESTRICTED = "RESTRICTED"


class ProfileState(str, Enum):
    BLOCKED = "BLOCKED"
    READY_FOR_REVIEW = "READY_FOR_REVIEW"


@dataclass(frozen=True)
class BrokerIdentityProfile:
    """Declarative target profile; fields are claims, not OS observations."""

    service_name: str
    base_account_sid: str = LOCAL_SERVICE_SID
    service_sid: str = ""
    service_sid_type: ServiceSidType = ServiceSidType.UNRESOLVED
    object_owner_sid: str = LOCAL_SYSTEM_SID
    dacl_profile_version: str = ""
    w14_direct_filesystem_access: bool = False
    worker_broker_namespace_access: bool = False
    worker_sealed_snapshot_read: bool = True
    worker_output_root_write: bool = True
    broker_service_sid_is_object_owner: bool = False


@dataclass(frozen=True)
class ProfileAssessment:
    state: ProfileState
    blockers: tuple[str, ...]


_SERVICE_NAME = re.compile(r"[A-Za-z0-9_.-]{1,256}\Z")
_SERVICE_SID = re.compile(r"S-1-5-80-(?:[0-9]{1,10}-){4}[0-9]{1,10}\Z")
_PROFILE_VERSION = re.compile(r"R04-ACL-[A-Z0-9][A-Z0-9._-]{0,63}\Z")
_MAX_DWORD = 0xFFFFFFFF
_MAX_FILETIME = (1 << 64) - 1
_MAX_IMAGE_FILE_ID = 512


def _valid_service_sid(value: str) -> bool:
    if not isinstance(value, str) or _SERVICE_SID.fullmatch(value) is None:
        return False
    parts = value.split("-")[4:]
    return len(parts) == 5 and all(0 <= int(part) <= _MAX_DWORD for part in parts)


def assess_broker_identity_profile(
    profile: BrokerIdentityProfile,
) -> ProfileAssessment:
    """Classify profile completeness without performing OS authentication."""
    if not isinstance(profile, BrokerIdentityProfile):
        raise IdentityContractError("broker_identity_profile_type_invalid")

    blockers: list[str] = []
    if (not isinstance(profile.service_name, str)
            or _SERVICE_NAME.fullmatch(profile.service_name) is None):
        blockers.append("broker_service_name_invalid")
    if profile.base_account_sid != LOCAL_SERVICE_SID:
        blockers.append("broker_base_account_must_be_local_service")
    if not _valid_service_sid(profile.service_sid):
        blockers.append("broker_unique_service_sid_missing_or_invalid")
    elif profile.service_sid in (LOCAL_SERVICE_SID, LOCAL_SYSTEM_SID):
        blockers.append("broker_service_sid_not_unique")
    if not isinstance(profile.service_sid_type, ServiceSidType):
        blockers.append("broker_service_sid_type_invalid")
    elif profile.service_sid_type is ServiceSidType.UNRESOLVED:
        blockers.append("broker_service_sid_type_unresolved")
    if profile.object_owner_sid != LOCAL_SYSTEM_SID:
        blockers.append("broker_object_owner_profile_not_approved")
    if (not isinstance(profile.dacl_profile_version, str)
            or _PROFILE_VERSION.fullmatch(profile.dacl_profile_version) is None):
        blockers.append("broker_dacl_profile_version_missing_or_invalid")

    for field_name in (
        "w14_direct_filesystem_access",
        "worker_broker_namespace_access",
        "worker_sealed_snapshot_read",
        "worker_output_root_write",
        "broker_service_sid_is_object_owner",
    ):
        if type(getattr(profile, field_name)) is not bool:
            blockers.append(f"{field_name}_must_be_boolean")

    if profile.w14_direct_filesystem_access is not False:
        blockers.append("w14_direct_filesystem_access_forbidden")
    if profile.worker_broker_namespace_access is not False:
        blockers.append("worker_broker_namespace_access_forbidden")
    if profile.worker_sealed_snapshot_read is not True:
        blockers.append("worker_snapshot_read_required_by_current_contract")
    if profile.worker_output_root_write is not True:
        blockers.append("worker_output_root_write_required_by_current_contract")
    if profile.broker_service_sid_is_object_owner is not False:
        blockers.append("broker_service_sid_owner_not_approved")

    return ProfileAssessment(
        state=ProfileState.BLOCKED if blockers else ProfileState.READY_FOR_REVIEW,
        blockers=tuple(blockers),
    )


class TokenType(str, Enum):
    PRIMARY = "PRIMARY"
    IMPERSONATION = "IMPERSONATION"


@dataclass(frozen=True)
class TokenGroupObservation:
    """Untrusted claim for one TOKEN_GROUPS entry."""

    sid: str
    enabled: bool
    deny_only: bool


@dataclass(frozen=True)
class TokenPrivilegeObservation:
    """Untrusted claim copied from a future OS token query."""

    name: str
    enabled: bool


@dataclass(frozen=True)
class BrokerStartupTokenObservation:
    """Synthetic token/process observation; never OS-authenticated by this module."""

    service_name: str
    token_user_sid: str
    service_sid: str
    process_id: int
    process_creation_time: int
    image_file_id: str
    session_id: int
    token_type: TokenType
    integrity_sid: str
    token_groups: tuple[TokenGroupObservation, ...] | None
    restricting_sids: tuple[str, ...] | None
    privileges: tuple[TokenPrivilegeObservation, ...] | None


@dataclass(frozen=True)
class StartupIdentityAssessment:
    state: ProfileState
    blockers: tuple[str, ...]


_INTEGRITY_SID = re.compile(r"S-1-16-[0-9]{1,10}\Z")
_GENERAL_SID = re.compile(r"S-([0-9]+)-([0-9]+)((?:-[0-9]+){1,15})\Z")
_MAX_SID_AUTHORITY = (1 << 48) - 1


def _valid_general_sid(value: object) -> bool:
    """Validate numeric Windows SID fields and bounds without throwing."""
    if not isinstance(value, str):
        return False
    match = _GENERAL_SID.fullmatch(value)
    if match is None:
        return False
    revision, authority, subauthorities = match.groups()
    try:
        if int(revision) != 1 or int(authority) > _MAX_SID_AUTHORITY:
            return False
        parts = subauthorities[1:].split("-")
        return 1 <= len(parts) <= 15 and all(
            0 <= int(part) <= _MAX_DWORD for part in parts
        )
    except (TypeError, ValueError):
        return False


def assess_broker_startup_token_claims(
    profile: BrokerIdentityProfile,
    observation: BrokerStartupTokenObservation,
) -> StartupIdentityAssessment:
    """Compare synthetic claims to the selected profile; never authenticates them."""
    if not isinstance(observation, BrokerStartupTokenObservation):
        raise IdentityContractError("broker_startup_observation_type_invalid")

    blockers: list[str] = []
    profile_assessment = assess_broker_identity_profile(profile)
    if profile_assessment.state is ProfileState.BLOCKED:
        blockers.extend(f"profile:{item}" for item in profile_assessment.blockers)

    if observation.service_name != profile.service_name:
        blockers.append("broker_startup_service_name_mismatch")
    if observation.token_user_sid != LOCAL_SERVICE_SID:
        blockers.append("broker_startup_token_user_not_local_service")
    if observation.service_sid != profile.service_sid:
        blockers.append("broker_startup_service_sid_mismatch")
    if (type(observation.process_id) is not int
            or not 1 <= observation.process_id <= _MAX_DWORD):
        blockers.append("broker_startup_process_id_invalid")
    if (type(observation.process_creation_time) is not int
            or not 1 <= observation.process_creation_time <= _MAX_FILETIME):
        blockers.append("broker_startup_process_creation_time_invalid")
    if (not isinstance(observation.image_file_id, str)
            or not observation.image_file_id.strip()
            or len(observation.image_file_id) > _MAX_IMAGE_FILE_ID
            or any(ord(char) < 32 or ord(char) == 127
                   for char in observation.image_file_id)):
        blockers.append("broker_startup_image_file_id_invalid")
    if (type(observation.session_id) is not int
            or not 0 <= observation.session_id <= _MAX_DWORD
            or observation.session_id != 0):
        blockers.append("broker_startup_session_not_service_session")
    if observation.token_type is not TokenType.PRIMARY:
        blockers.append("broker_startup_token_not_primary")
    if (not isinstance(observation.integrity_sid, str)
            or _INTEGRITY_SID.fullmatch(observation.integrity_sid) is None
            or not _valid_general_sid(observation.integrity_sid)):
        blockers.append("broker_startup_integrity_sid_invalid")

    if observation.token_groups is None:
        blockers.append("broker_startup_token_groups_missing")
    elif not isinstance(observation.token_groups, tuple):
        blockers.append("broker_startup_token_groups_shape_invalid")
    else:
        group_sids: list[str] = []
        service_groups: list[TokenGroupObservation] = []
        for item in observation.token_groups:
            if (not isinstance(item, TokenGroupObservation)
                    or not _valid_general_sid(item.sid)
                    or type(item.enabled) is not bool
                    or type(item.deny_only) is not bool):
                blockers.append("broker_startup_token_group_entry_invalid")
                continue
            group_sids.append(item.sid)
            if item.sid == profile.service_sid:
                service_groups.append(item)
        if len(group_sids) != len(set(group_sids)):
            blockers.append("broker_startup_duplicate_token_group")
        if len(service_groups) != 1:
            blockers.append("broker_startup_service_sid_group_missing_or_duplicate")
        elif not service_groups[0].enabled or service_groups[0].deny_only:
            blockers.append("broker_startup_service_sid_group_not_enabled")

    if observation.restricting_sids is None:
        blockers.append("broker_startup_restricting_sids_missing")
    elif not isinstance(observation.restricting_sids, tuple):
        blockers.append("broker_startup_restricting_sids_shape_invalid")
    else:
        valid_restricting_sids: list[str] = []
        for sid in observation.restricting_sids:
            if not _valid_general_sid(sid):
                blockers.append("broker_startup_restricting_sid_invalid")
                continue
            valid_restricting_sids.append(sid)
        if len(valid_restricting_sids) != len(set(valid_restricting_sids)):
            blockers.append("broker_startup_duplicate_restricting_sid")

    if observation.privileges is None:
        blockers.append("broker_startup_privileges_missing")
    elif not isinstance(observation.privileges, tuple):
        blockers.append("broker_startup_privileges_shape_invalid")
    else:
        names: list[str] = []
        for item in observation.privileges:
            if (not isinstance(item, TokenPrivilegeObservation)
                    or not isinstance(item.name, str)
                    or not item.name.strip()
                    or type(item.enabled) is not bool):
                blockers.append("broker_startup_privilege_entry_invalid")
                continue
            names.append(item.name)
        if len(names) != len(set(names)):
            blockers.append("broker_startup_duplicate_privilege")

    return StartupIdentityAssessment(
        state=ProfileState.BLOCKED if blockers else ProfileState.READY_FOR_REVIEW,
        blockers=tuple(blockers),
    )


@dataclass(frozen=True)
class ScmProcessSnapshot:
    """Untrusted SCM/process snapshot claim captured at one observation point."""

    service_name: str
    service_state: str
    process_id: int
    process_creation_time: int
    configuration_fingerprint: str
    process_alive: bool


@dataclass(frozen=True)
class ScmProcessBindingObservation:
    """Synthetic before/after SCM snapshots; no OS provenance is implied."""

    before: ScmProcessSnapshot
    after: ScmProcessSnapshot


@dataclass(frozen=True)
class ScmProcessBindingAssessment:
    state: ProfileState
    blockers: tuple[str, ...]


def assess_scm_process_binding_claims(
    profile: BrokerIdentityProfile,
    observation: ScmProcessBindingObservation,
    token_observation: BrokerStartupTokenObservation,
) -> ScmProcessBindingAssessment:
    """Check claimed SCM/process continuity and token PID/time consistency.

    This function cannot query SCM, pin a process HANDLE, prevent PID reuse,
    inspect process liveness, or authenticate a token. READY_FOR_REVIEW means
    only that caller-supplied snapshots are internally consistent.
    """
    if not isinstance(profile, BrokerIdentityProfile):
        raise IdentityContractError("broker_identity_profile_type_invalid")
    if not isinstance(observation, ScmProcessBindingObservation):
        raise IdentityContractError("scm_process_binding_observation_type_invalid")
    if not isinstance(observation.before, ScmProcessSnapshot) or not isinstance(
        observation.after, ScmProcessSnapshot
    ):
        raise IdentityContractError("scm_process_snapshot_type_invalid")
    if not isinstance(token_observation, BrokerStartupTokenObservation):
        raise IdentityContractError("broker_startup_observation_type_invalid")

    blockers: list[str] = []
    profile_assessment = assess_broker_identity_profile(profile)
    blockers.extend(f"profile:{item}" for item in profile_assessment.blockers)
    token_assessment = assess_broker_startup_token_claims(profile, token_observation)
    blockers.extend(f"token:{item}" for item in token_assessment.blockers)
    before = observation.before
    after = observation.after
    for label, snapshot in (("before", before), ("after", after)):
        if snapshot.service_name != profile.service_name:
            blockers.append(f"scm_{label}_service_name_mismatch")
        if snapshot.service_state != "RUNNING":
            blockers.append(f"scm_{label}_service_not_running")
        if (type(snapshot.process_id) is not int
                or not 1 <= snapshot.process_id <= _MAX_DWORD):
            blockers.append(f"scm_{label}_process_id_invalid")
        if (type(snapshot.process_creation_time) is not int
                or not 1 <= snapshot.process_creation_time <= _MAX_FILETIME):
            blockers.append(f"scm_{label}_process_creation_time_invalid")
        if (not isinstance(snapshot.configuration_fingerprint, str)
                or not snapshot.configuration_fingerprint.strip()
                or len(snapshot.configuration_fingerprint) > 512
                or any(ord(char) < 32 or ord(char) == 127
                       for char in snapshot.configuration_fingerprint)):
            blockers.append(f"scm_{label}_configuration_fingerprint_invalid")
        if type(snapshot.process_alive) is not bool or snapshot.process_alive is not True:
            blockers.append(f"scm_{label}_process_not_confirmed_alive")

    if before.process_id != after.process_id:
        blockers.append("scm_process_id_changed_during_observation")
    if before.process_creation_time != after.process_creation_time:
        blockers.append("scm_process_creation_time_changed_during_observation")
    if before.configuration_fingerprint != after.configuration_fingerprint:
        blockers.append("scm_service_configuration_changed_during_observation")
    if token_observation.process_id != after.process_id:
        blockers.append("scm_token_process_id_mismatch")
    if token_observation.process_creation_time != after.process_creation_time:
        blockers.append("scm_token_process_creation_time_mismatch")

    return ScmProcessBindingAssessment(
        state=ProfileState.BLOCKED if blockers else ProfileState.READY_FOR_REVIEW,
        blockers=tuple(blockers),
    )


@dataclass(frozen=True)
class NamedPipePeerClaim:
    """Synthetic peer/process/token/impersonation claims from a future pipe adapter."""

    pipe_client_process_id: int
    pipe_client_session_id: int
    process_id: int
    process_creation_time: int
    process_session_id: int
    process_image_file_id: str
    token_user_sid: str
    token_session_id: int
    token_authentication_id: str
    pipe_instance_id: str
    connected: bool
    impersonation_succeeded: bool
    impersonation_reverted: bool
    process_token_user_sid: str
    process_token_authentication_id: str
    process_alive: bool


@dataclass(frozen=True)
class NamedPipePeerAssessment:
    state: ProfileState
    blockers: tuple[str, ...]


def assess_named_pipe_peer_claims(
    observation: NamedPipePeerClaim,
) -> NamedPipePeerAssessment:
    """Check consistency of synthetic pipe PID/session/process/token claims only.

    This function does not call GetNamedPipeClientProcessId,
    GetNamedPipeClientSessionId, OpenProcess, GetTokenInformation,
    ImpersonateNamedPipeClient, or RevertToSelf. It cannot authenticate a peer.
    """
    if not isinstance(observation, NamedPipePeerClaim):
        raise IdentityContractError("named_pipe_peer_claim_type_invalid")

    blockers: list[str] = []
    numeric_fields = (
        ("pipe_client_process_id", observation.pipe_client_process_id, 1, _MAX_DWORD),
        ("process_id", observation.process_id, 1, _MAX_DWORD),
        ("process_creation_time", observation.process_creation_time, 1, (1 << 64) - 1),
        ("pipe_client_session_id", observation.pipe_client_session_id, 0, _MAX_DWORD),
        ("process_session_id", observation.process_session_id, 0, _MAX_DWORD),
        ("token_session_id", observation.token_session_id, 0, _MAX_DWORD),
    )
    for name, value, minimum, maximum in numeric_fields:
        if type(value) is not int or not minimum <= value <= maximum:
            blockers.append(f"named_pipe_{name}_invalid")

    if (type(observation.connected) is not bool or observation.connected is not True):
        blockers.append("named_pipe_connection_not_confirmed")
    if (type(observation.process_alive) is not bool or observation.process_alive is not True):
        blockers.append("named_pipe_peer_process_not_alive")
    if (type(observation.impersonation_succeeded) is not bool
            or observation.impersonation_succeeded is not True):
        blockers.append("named_pipe_client_impersonation_not_confirmed")
    if (type(observation.impersonation_reverted) is not bool
            or observation.impersonation_reverted is not True):
        blockers.append("named_pipe_impersonation_revert_not_confirmed")

    if observation.pipe_client_process_id != observation.process_id:
        blockers.append("named_pipe_client_pid_process_mismatch")
    if observation.pipe_client_session_id != observation.process_session_id:
        blockers.append("named_pipe_client_session_process_mismatch")
    if observation.process_session_id != observation.token_session_id:
        blockers.append("named_pipe_process_token_session_mismatch")

    if (not isinstance(observation.process_image_file_id, str)
            or not observation.process_image_file_id.strip()
            or len(observation.process_image_file_id) > _MAX_IMAGE_FILE_ID
            or any(ord(char) < 32 or ord(char) == 127
                   for char in observation.process_image_file_id)):
        blockers.append("named_pipe_process_image_id_invalid")
    if not _valid_general_sid(observation.token_user_sid):
        blockers.append("named_pipe_token_user_sid_invalid")
    if not _valid_general_sid(observation.process_token_user_sid):
        blockers.append("named_pipe_process_token_user_sid_invalid")
    for name, value in (
        ("token_authentication_id", observation.token_authentication_id),
        ("process_token_authentication_id", observation.process_token_authentication_id),
        ("pipe_instance_id", observation.pipe_instance_id),
    ):
        if (not isinstance(value, str) or not value.strip() or len(value) > 256
                or any(ord(char) < 32 or ord(char) == 127 for char in value)):
            blockers.append(f"named_pipe_{name}_invalid")
    # Equality between the process primary token and impersonation token is a
    # W14 role/session policy decision, not a universal Windows invariant.
    # Validate both claims independently; Xu must approve any cross-token relation.

    return NamedPipePeerAssessment(
        state=ProfileState.BLOCKED if blockers else ProfileState.READY_FOR_REVIEW,
        blockers=tuple(blockers),
    )


@dataclass(frozen=True)
class PipeChannelState:
    """Synthetic Broker-issued channel state; never an OS-authenticated session."""
    connection_generation: int
    channel_nonce: str
    lease_generation: int
    pipe_instance_id: str
    policy_epoch: int
    lease_id: str = ""
    last_sequence: int = 0
    is_open: bool = True
    accepted_requests: tuple[tuple[str, str, str], ...] = ()
    retired_channel_nonce: str = ""


@dataclass(frozen=True)
class PipePeerBindingAssessment:
    state: ProfileState
    blockers: tuple[str, ...]


def assess_pipe_channel_peer_binding(
    channel: PipeChannelState,
    peer: NamedPipePeerClaim,
) -> PipePeerBindingAssessment:
    """Cross-check synthetic channel and peer claims; no OS authentication occurs."""
    if not isinstance(channel, PipeChannelState):
        raise IdentityContractError("pipe_channel_state_type_invalid")
    if not isinstance(peer, NamedPipePeerClaim):
        raise IdentityContractError("named_pipe_peer_claim_type_invalid")

    blockers: list[str] = []
    if (not isinstance(channel.lease_id, str) or not channel.lease_id.strip()
            or len(channel.lease_id) > 256
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in channel.lease_id)):
        blockers.append("pipe_channel_lease_id_invalid")
    if type(channel.is_open) is not bool or channel.is_open is not True:
        blockers.append("pipe_connection_generation_closed")
    if (type(channel.connection_generation) is not int
            or not 1 <= channel.connection_generation <= _MAX_DWORD):
        blockers.append("pipe_connection_generation_invalid")
    if (not isinstance(channel.pipe_instance_id, str)
            or not channel.pipe_instance_id.strip()
            or len(channel.pipe_instance_id) > 256
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in channel.pipe_instance_id)):
        blockers.append("pipe_channel_instance_id_invalid")
    if channel.retired_channel_nonce != "":
        blockers.append("pipe_channel_retired_nonce_present_on_open_channel")
    peer_assessment = assess_named_pipe_peer_claims(peer)
    blockers.extend(peer_assessment.blockers)
    if (isinstance(channel.pipe_instance_id, str)
            and isinstance(peer.pipe_instance_id, str)
            and channel.pipe_instance_id.strip()
            and peer.pipe_instance_id.strip()
            and channel.pipe_instance_id != peer.pipe_instance_id):
        blockers.append("pipe_channel_peer_instance_mismatch")
    return PipePeerBindingAssessment(
        state=ProfileState.BLOCKED if blockers else ProfileState.READY_FOR_REVIEW,
        blockers=tuple(dict.fromkeys(blockers)),
    )


@dataclass(frozen=True)
class PipeRequestClaim:
    """Untrusted request fields presented for consistency checking."""
    lease_id: str
    operation: str
    binding_fingerprint: str
    connection_generation: int
    channel_nonce: str
    lease_generation: int
    policy_epoch: int
    sequence: int
    request_id: str
    request_nonce: str
    canonical_digest: str


@dataclass(frozen=True)
class PipeLifecycleAssessment:
    state: ProfileState
    blockers: tuple[str, ...]
    next_channel: PipeChannelState | None = None


def assess_pipe_channel_request(
    channel: PipeChannelState,
    request: PipeRequestClaim,
) -> PipeLifecycleAssessment:
    """Pure replay/lifecycle check; it does not authenticate a pipe or commit a receipt.

    Duplicate request IDs are blocked pending authoritative durable-receipt
    reconciliation. This function never treats an in-memory duplicate as proof
    that a prior side effect succeeded or is safe to replay.
    """
    if not isinstance(channel, PipeChannelState):
        raise IdentityContractError("pipe_channel_state_type_invalid")
    if not isinstance(request, PipeRequestClaim):
        raise IdentityContractError("pipe_request_claim_type_invalid")

    blockers: list[str] = []
    if (not isinstance(channel.lease_id, str) or not channel.lease_id.strip()
            or len(channel.lease_id) > 256
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in channel.lease_id)):
        blockers.append("pipe_channel_lease_id_invalid")
    if (not isinstance(request.lease_id, str) or not request.lease_id.strip()
            or len(request.lease_id) > 256
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in request.lease_id)):
        blockers.append("pipe_request_lease_id_invalid")
    if request.lease_id != channel.lease_id:
        blockers.append("pipe_request_lease_id_mismatch")
    if (not isinstance(request.operation, str)
            or request.operation not in {"ACQUIRE", "USE", "FINALIZE_BEGIN", "FINALIZE_COMMIT", "REVOKE"}):
        blockers.append("pipe_request_operation_invalid")
    if (not isinstance(request.binding_fingerprint, str)
            or re.fullmatch(r"sha256:[0-9a-f]{64}", request.binding_fingerprint) is None):
        blockers.append("pipe_request_binding_fingerprint_invalid")
    integer_fields = (
        ("connection_generation", channel.connection_generation, 1),
        ("lease_generation", channel.lease_generation, 1),
        ("policy_epoch", channel.policy_epoch, 1),
        ("last_sequence", channel.last_sequence, 0),
        ("request_connection_generation", request.connection_generation, 1),
        ("request_lease_generation", request.lease_generation, 1),
        ("request_policy_epoch", request.policy_epoch, 1),
        ("request_sequence", request.sequence, 1),
    )
    for name, value, minimum in integer_fields:
        if type(value) is not int or not minimum <= value <= _MAX_DWORD:
            blockers.append(f"pipe_{name}_invalid")
    if type(channel.last_sequence) is int and channel.last_sequence >= _MAX_DWORD:
        blockers.append("pipe_last_sequence_exhausted")

    if type(channel.is_open) is not bool or channel.is_open is not True:
        blockers.append("pipe_connection_generation_closed")
    if (not isinstance(channel.pipe_instance_id, str)
            or not channel.pipe_instance_id.strip()
            or len(channel.pipe_instance_id) > 256
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in channel.pipe_instance_id)):
        blockers.append("pipe_channel_instance_id_invalid")
    if channel.retired_channel_nonce != "":
        blockers.append("pipe_channel_retired_nonce_present_on_open_channel")
    for name, value in (
        ("channel_nonce", channel.channel_nonce),
        ("request_channel_nonce", request.channel_nonce),
        ("request_id", request.request_id),
        ("request_nonce", request.request_nonce),
    ):
        if (not isinstance(value, str) or not value.strip() or len(value) > 256
                or any(ord(char) < 32 or ord(char) == 127 for char in value)):
            blockers.append(f"pipe_{name}_invalid")

    if (not isinstance(request.canonical_digest, str)
            or re.fullmatch(r"[0-9a-f]{64}", request.canonical_digest) is None):
        blockers.append("pipe_request_canonical_digest_invalid")

    if request.connection_generation != channel.connection_generation:
        blockers.append("pipe_stale_connection_generation")
    if request.channel_nonce != channel.channel_nonce:
        blockers.append("pipe_channel_nonce_mismatch")
    if request.lease_generation != channel.lease_generation:
        blockers.append("pipe_stale_lease_generation")
    if request.policy_epoch != channel.policy_epoch:
        blockers.append("pipe_stale_policy_epoch")
    if type(request.sequence) is int and type(channel.last_sequence) is int:
        if request.sequence != channel.last_sequence + 1:
            blockers.append("pipe_sequence_gap_or_replay")

    prior = channel.accepted_requests
    history_valid = isinstance(prior, tuple) and len(prior) <= 4096
    if not history_valid:
        blockers.append("pipe_accepted_request_history_invalid")
        prior = ()
    validated_history: list[tuple[str, str, str]] = []
    if history_valid:
        for item in prior:
            if (not isinstance(item, tuple) or len(item) != 3
                    or any(not isinstance(part, str) for part in item)):
                blockers.append("pipe_accepted_request_history_invalid")
                break
            prior_id, prior_nonce, prior_digest = item
            if (not prior_id.strip() or len(prior_id) > 256
                    or not prior_nonce.strip() or len(prior_nonce) > 256
                    or any(ord(ch) < 32 or ord(ch) == 127
                           for ch in prior_id + prior_nonce)
                    or re.fullmatch(r"[0-9a-f]{64}", prior_digest) is None):
                blockers.append("pipe_accepted_request_history_invalid")
                break
            validated_history.append(item)
    if (not any(item == "pipe_accepted_request_history_invalid" for item in blockers)
            and type(channel.last_sequence) is int
            and len(validated_history) != channel.last_sequence):
        blockers.append("pipe_accepted_request_history_sequence_invalid")

    if not any(item == "pipe_accepted_request_history_invalid" for item in blockers):
        prior_ids = [item[0] for item in validated_history]
        prior_nonces = [item[1] for item in validated_history]
        if len(prior_ids) != len(set(prior_ids)):
            blockers.append("pipe_accepted_request_history_duplicate_request_id")
        if len(prior_nonces) != len(set(prior_nonces)):
            blockers.append("pipe_accepted_request_history_duplicate_nonce")
        for prior_id, prior_nonce, prior_digest in validated_history:
            if prior_id == request.request_id:
                blockers.append(
                    "pipe_request_id_replay_same_digest_requires_receipt"
                    if prior_digest == request.canonical_digest
                    else "pipe_request_id_replay_digest_conflict"
                )
            if prior_nonce == request.request_nonce:
                blockers.append("pipe_request_nonce_replay")
        if len(validated_history) >= 4096:
            blockers.append("pipe_accepted_request_history_capacity_exhausted")

    if blockers:
        return PipeLifecycleAssessment(
            state=ProfileState.BLOCKED, blockers=tuple(dict.fromkeys(blockers))
        )

    next_channel = replace(
        channel,
        last_sequence=request.sequence,
        accepted_requests=channel.accepted_requests + ((
            request.request_id, request.request_nonce, request.canonical_digest
        ),),
    )
    return PipeLifecycleAssessment(
        state=ProfileState.READY_FOR_REVIEW, blockers=(), next_channel=next_channel
    )



@dataclass(frozen=True)
class PipeReconnectAssessment:
    state: ProfileState
    blockers: tuple[str, ...]


def assess_pipe_reconnect_claims(
    previous: PipeChannelState,
    replacement: PipeChannelState,
) -> PipeReconnectAssessment:
    """Check synthetic reconnect fencing; does not mint Broker authority."""
    if not isinstance(previous, PipeChannelState):
        raise IdentityContractError("pipe_reconnect_previous_channel_type_invalid")
    if not isinstance(replacement, PipeChannelState):
        raise IdentityContractError("pipe_reconnect_replacement_channel_type_invalid")

    blockers: list[str] = []
    try:
        close_pipe_channel(previous)
    except IdentityContractError:
        blockers.append("pipe_reconnect_previous_channel_malformed")
    try:
        close_pipe_channel(replacement)
    except IdentityContractError:
        blockers.append("pipe_reconnect_replacement_channel_malformed")

    if previous.is_open is not False:
        blockers.append("pipe_reconnect_previous_generation_not_closed")
    if replacement.is_open is not True:
        blockers.append("pipe_reconnect_replacement_generation_not_open")

    for label, value in (
        ("previous_connection_generation", previous.connection_generation),
        ("replacement_connection_generation", replacement.connection_generation),
        ("previous_lease_generation", previous.lease_generation),
        ("replacement_lease_generation", replacement.lease_generation),
        ("previous_policy_epoch", previous.policy_epoch),
        ("replacement_policy_epoch", replacement.policy_epoch),
    ):
        if type(value) is not int or not 1 <= value <= _MAX_DWORD:
            blockers.append(f"pipe_reconnect_{label}_invalid")

    if (type(previous.connection_generation) is int
            and type(replacement.connection_generation) is int
            and replacement.connection_generation <= previous.connection_generation):
        blockers.append("pipe_reconnect_generation_not_strictly_newer")
    if (not isinstance(previous.retired_channel_nonce, str)
            or not previous.retired_channel_nonce.strip()
            or len(previous.retired_channel_nonce) > 256
            or any(ord(ch) < 32 or ord(ch) == 127
                   for ch in previous.retired_channel_nonce)):
        blockers.append("pipe_reconnect_previous_nonce_not_retained")
    elif previous.retired_channel_nonce == replacement.channel_nonce:
        blockers.append("pipe_reconnect_channel_nonce_reused")
    if replacement.retired_channel_nonce != "":
        blockers.append("pipe_reconnect_replacement_has_retired_nonce")
    if previous.pipe_instance_id == replacement.pipe_instance_id:
        blockers.append("pipe_reconnect_pipe_instance_reused")
    if previous.lease_id != replacement.lease_id:
        blockers.append("pipe_reconnect_lease_id_changed")
    if previous.lease_generation != replacement.lease_generation:
        blockers.append("pipe_reconnect_lease_generation_changed")
    if previous.policy_epoch != replacement.policy_epoch:
        blockers.append("pipe_reconnect_policy_epoch_changed")
    if replacement.last_sequence != 0 or replacement.accepted_requests != ():
        blockers.append("pipe_reconnect_replacement_channel_not_fresh")

    return PipeReconnectAssessment(
        state=ProfileState.BLOCKED if blockers else ProfileState.READY_FOR_REVIEW,
        blockers=tuple(dict.fromkeys(blockers)),
    )


class DurableReceiptStatus(str, Enum):
    COMMITTED = "COMMITTED"
    IN_PROGRESS = "IN_PROGRESS"
    UNKNOWN = "UNKNOWN"
    NOT_FOUND = "NOT_FOUND"
    CONFLICT = "CONFLICT"


@dataclass(frozen=True)
class DurableReceiptClaim:
    """Untrusted projection of an authoritative durable receipt lookup."""
    status: DurableReceiptStatus
    lease_id: str
    lease_generation: int
    sequence: int
    operation: str
    binding_fingerprint: str
    request_id: str
    request_nonce: str
    canonical_digest: str
    policy_epoch: int
    receipt_id: str = ""
    receipt_digest: str = ""


@dataclass(frozen=True)
class DurableReceiptAssessment:
    state: ProfileState
    blockers: tuple[str, ...]
    disposition: str


def assess_reconnected_request_receipt(
    request: PipeRequestClaim,
    receipt: DurableReceiptClaim,
) -> DurableReceiptAssessment:
    """Never dispatch from a reconnect based on absent or uncertain receipt data.

    A matching COMMITTED claim permits replay of the lease-lifecycle request
    receipt for review only; it is not worker/side-effect outcome evidence and
    never authorizes redispatch. NOT_FOUND is deliberately not treated as proof
    that a side effect never started.
    """
    if not isinstance(request, PipeRequestClaim):
        raise IdentityContractError("pipe_receipt_request_type_invalid")
    if not isinstance(receipt, DurableReceiptClaim):
        raise IdentityContractError("pipe_durable_receipt_claim_type_invalid")

    blockers: list[str] = []
    if (not isinstance(receipt.lease_id, str) or not receipt.lease_id.strip()
            or len(receipt.lease_id) > 256
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in receipt.lease_id)):
        blockers.append("pipe_durable_receipt_lease_id_invalid")
    if (not isinstance(receipt.operation, str)
            or receipt.operation not in {"ACQUIRE", "USE", "FINALIZE_BEGIN", "FINALIZE_COMMIT", "REVOKE"}):
        blockers.append("pipe_durable_receipt_operation_invalid")
    if (not isinstance(receipt.binding_fingerprint, str)
            or re.fullmatch(r"sha256:[0-9a-f]{64}", receipt.binding_fingerprint) is None):
        blockers.append("pipe_durable_receipt_binding_fingerprint_invalid")
    if (type(receipt.sequence) is not int
            or not 1 <= receipt.sequence <= _MAX_DWORD):
        blockers.append("pipe_durable_receipt_sequence_invalid")
    if not isinstance(receipt.status, DurableReceiptStatus):
        blockers.append("pipe_durable_receipt_status_invalid")
    for name, value in (
        ("request_id", receipt.request_id),
        ("request_nonce", receipt.request_nonce),
    ):
        if (not isinstance(value, str) or not value.strip() or len(value) > 256
                or any(ord(ch) < 32 or ord(ch) == 127 for ch in value)):
            blockers.append(f"pipe_durable_receipt_{name}_invalid")
    for name, value in (
        ("canonical_digest", receipt.canonical_digest),
        ("receipt_digest", receipt.receipt_digest),
    ):
        if value and (not isinstance(value, str)
                      or re.fullmatch(r"[0-9a-f]{64}", value) is None):
            blockers.append(f"pipe_durable_receipt_{name}_invalid")
    if (type(receipt.lease_generation) is not int
            or not 1 <= receipt.lease_generation <= _MAX_DWORD):
        blockers.append("pipe_durable_receipt_lease_generation_invalid")
    if (type(receipt.policy_epoch) is not int
            or not 1 <= receipt.policy_epoch <= _MAX_DWORD):
        blockers.append("pipe_durable_receipt_policy_epoch_invalid")

    if receipt.lease_id != request.lease_id:
        blockers.append("pipe_durable_receipt_lease_id_mismatch")
    if receipt.sequence != request.sequence:
        blockers.append("pipe_durable_receipt_sequence_mismatch")
    if receipt.operation != request.operation:
        blockers.append("pipe_durable_receipt_operation_mismatch")
    if receipt.binding_fingerprint != request.binding_fingerprint:
        blockers.append("pipe_durable_receipt_binding_fingerprint_mismatch")
    if receipt.request_id != request.request_id:
        blockers.append("pipe_durable_receipt_request_id_mismatch")
    if receipt.request_nonce != request.request_nonce:
        blockers.append("pipe_durable_receipt_request_nonce_mismatch")
    if receipt.canonical_digest != request.canonical_digest:
        blockers.append("pipe_durable_receipt_digest_mismatch")
    if receipt.lease_generation != request.lease_generation:
        blockers.append("pipe_durable_receipt_lease_generation_mismatch")
    if receipt.policy_epoch != request.policy_epoch:
        blockers.append("pipe_durable_receipt_policy_epoch_mismatch")

    if receipt.status is DurableReceiptStatus.COMMITTED:
        if (not isinstance(receipt.receipt_id, str) or not receipt.receipt_id.strip()
                or len(receipt.receipt_id) > 256
                or any(ord(ch) < 32 or ord(ch) == 127 for ch in receipt.receipt_id)):
            blockers.append("pipe_durable_receipt_id_missing_or_invalid")
        if re.fullmatch(r"[0-9a-f]{64}", receipt.receipt_digest) is None:
            blockers.append("pipe_durable_receipt_receipt_digest_missing_or_invalid")
        if not blockers:
            return DurableReceiptAssessment(
                state=ProfileState.READY_FOR_REVIEW,
                blockers=(),
                disposition="REPLAY_COMMITTED_REQUEST_RECEIPT_NO_REDISPATCH",
            )

    if receipt.status is not DurableReceiptStatus.COMMITTED and not blockers:
        blockers.append(f"pipe_durable_receipt_{receipt.status.value.lower()}_requires_reconciliation")

    return DurableReceiptAssessment(
        state=ProfileState.BLOCKED,
        blockers=tuple(dict.fromkeys(blockers)),
        disposition="HOLD_UNKNOWN_NO_REDISPATCH",
    )


def close_pipe_channel(channel: PipeChannelState) -> PipeChannelState:
    """Invalidate a channel generation without changing durable lease state."""
    if not isinstance(channel, PipeChannelState):
        raise IdentityContractError("pipe_channel_state_type_invalid")
    positive_generation_fields = (
        channel.connection_generation, channel.lease_generation, channel.policy_epoch,
    )
    if any(type(value) is not int or not 1 <= value <= _MAX_DWORD
           for value in positive_generation_fields):
        raise IdentityContractError("pipe_channel_state_numeric_field_invalid")
    if (not isinstance(channel.lease_id, str) or not channel.lease_id.strip()
            or len(channel.lease_id) > 256
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in channel.lease_id)):
        raise IdentityContractError("pipe_channel_state_lease_id_invalid")
    if (type(channel.last_sequence) is not int
            or not 0 <= channel.last_sequence <= _MAX_DWORD):
        raise IdentityContractError("pipe_channel_state_numeric_field_invalid")
    if type(channel.is_open) is not bool:
        raise IdentityContractError("pipe_channel_state_open_flag_invalid")
    if (not isinstance(channel.pipe_instance_id, str)
            or not channel.pipe_instance_id.strip()
            or len(channel.pipe_instance_id) > 256
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in channel.pipe_instance_id)):
        raise IdentityContractError("pipe_channel_state_instance_id_invalid")
    if (not isinstance(channel.channel_nonce, str)
            or len(channel.channel_nonce) > 256
            or any(ord(char) < 32 or ord(char) == 127
                   for char in channel.channel_nonce)
            or (channel.is_open and not channel.channel_nonce.strip())
            or (not channel.is_open and channel.channel_nonce != "")):
        raise IdentityContractError("pipe_channel_state_nonce_invalid")
    if (not isinstance(channel.retired_channel_nonce, str)
            or len(channel.retired_channel_nonce) > 256
            or any(ord(char) < 32 or ord(char) == 127
                   for char in channel.retired_channel_nonce)
            or (channel.is_open and channel.retired_channel_nonce != "")
            or (not channel.is_open and not channel.retired_channel_nonce.strip())):
        raise IdentityContractError("pipe_channel_state_retired_nonce_invalid")
    history = channel.accepted_requests
    if not isinstance(history, tuple) or len(history) > 4096:
        raise IdentityContractError("pipe_channel_state_history_invalid")
    seen_ids: set[str] = set()
    seen_nonces: set[str] = set()
    for item in history:
        if (not isinstance(item, tuple) or len(item) != 3
                or any(not isinstance(part, str) for part in item)):
            raise IdentityContractError("pipe_channel_state_history_invalid")
        request_id, request_nonce, digest = item
        if (not request_id.strip() or len(request_id) > 256
                or not request_nonce.strip() or len(request_nonce) > 256
                or any(ord(char) < 32 or ord(char) == 127
                       for char in request_id + request_nonce)
                or re.fullmatch(r"[0-9a-f]{64}", digest) is None
                or request_id in seen_ids or request_nonce in seen_nonces):
            raise IdentityContractError("pipe_channel_state_history_invalid")
        seen_ids.add(request_id)
        seen_nonces.add(request_nonce)
    if len(history) != channel.last_sequence:
        raise IdentityContractError("pipe_channel_state_history_sequence_invalid")
    return replace(
        channel,
        is_open=False,
        retired_channel_nonce=(
            channel.channel_nonce if channel.is_open else channel.retired_channel_nonce
        ),
        channel_nonce="",
    )
