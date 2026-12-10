from __future__ import annotations

"""Strict, non-authoritative validator for the R-04 machine-policy envelope.

This module validates syntax and shape only. It does not authenticate bytes,
load trust anchors, verify signatures, establish machine identity, mint tokens,
open protected roots, create capabilities, or authorize execution.
"""

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any


class MachinePolicySchemaError(ValueError):
    """The supplied policy document is malformed or outside schema v1."""


_SCHEMA_ID = "room-hop.machine-trust-policy"
_SCHEMA_VERSION = 1
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_SID = re.compile(r"S-[0-9]+-[0-9]+(?:-[0-9]+){1,15}\Z")
_HEX_ID = re.compile(r"[0-9a-fA-F]{8,128}\Z")
_DRIVE_ROOT = re.compile(r"^[A-Za-z]:\\")
_ALLOWED_CANON = {"utf8-json-no-duplicate-keys-v1"}
_ALLOWED_FILESYSTEMS = {"NTFS"}
_ALLOWED_TOKEN_TYPES = {"primary", "impersonation"}
_ALLOWED_SESSION_TYPES = {"service-session", "interactive-session", "any"}
_ALLOWED_REVOCATION_FAILURE = {"fail-closed"}
_TOP = {
    "schema_id", "schema_version", "policy_id", "policy_epoch",
    "issued_at", "not_before", "expires_at", "machine_binding",
    "canonicalization_profile", "trust", "roles", "token_policy",
    "roots", "acl_profiles", "runtime", "execution", "evidence",
    "revocation",
}


@dataclass(frozen=True)
class MachinePolicyShape:
    """A parsed shape; deliberately carries no trust or authority semantics."""

    policy_id: str
    policy_epoch: int
    raw_sha256: str


def _pairs_no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise MachinePolicySchemaError("policy_duplicate_json_key")
        result[key] = value
    return result


def _object(value: Any, keys: set[str], code: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        raise MachinePolicySchemaError(code)
    return value


def _text(value: Any, code: str, *, pattern: re.Pattern[str] | None = None) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise MachinePolicySchemaError(code)
    if any(ord(ch) < 32 for ch in value):
        raise MachinePolicySchemaError(code)
    if pattern is not None and not pattern.fullmatch(value):
        raise MachinePolicySchemaError(code)
    return value


def _enum(value: Any, allowed: set[str], code: str) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise MachinePolicySchemaError(code)
    return value


def _integer(value: Any, code: str, *, minimum: int = 0, maximum: int = 2**64 - 1) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise MachinePolicySchemaError(code)
    return value


def _timestamp(value: Any, code: str) -> datetime:
    text = _text(value, code)
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise MachinePolicySchemaError(code) from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None or not text.endswith("Z"):
        raise MachinePolicySchemaError(code)
    return parsed


def _sid(value: Any, code: str) -> str:
    text = _text(value, code, pattern=_SID)
    # A Windows SID has a bounded binary representation; cap text before int()
    # conversion to avoid oversized numeric components and parser exceptions.
    if len(text) > 185:
        raise MachinePolicySchemaError(code)
    parts = text.split("-")
    numbers = [int(part) for part in parts[1:]]
    # Windows SID layout: revision byte, 48-bit identifier authority,
    # and one to fifteen 32-bit sub-authorities. Require canonical decimals.
    if (
        numbers[0] != 1
        or str(numbers[0]) != parts[1]
        or numbers[1] > (2**48 - 1)
        or str(numbers[1]) != parts[2]
        or any(number > (2**32 - 1) or str(number) != part
               for number, part in zip(numbers[2:], parts[3:]))
    ):
        raise MachinePolicySchemaError(code)
    return text


def _absolute_local_path(value: Any, code: str) -> str:
    path = _text(value, code)
    # Schema v1 restricts filesystem names to ASCII; Python casefold is not
    # equivalent to Windows/NTFS ordinal path comparison.
    if not path.isascii():
        raise MachinePolicySchemaError(code)
    if not _DRIVE_ROOT.match(path) or path.startswith("\\\\") or ":" in path[2:]:
        raise MachinePolicySchemaError(code)
    if "/" in path or any(part in {"", ".", ".."} for part in path[3:].split("\\")):
        raise MachinePolicySchemaError(code)
    reserved = {"CON", "PRN", "AUX", "NUL"}
    reserved.update(f"{p}{n}" for p in ("COM", "LPT") for n in range(1, 10))
    parts = path[3:].split("\\\\")
    # Match parse_broker_root_path() exactly: conservative ASCII components.
    component = re.compile(r"[A-Za-z0-9][A-Za-z0-9._ -]{0,127}\\Z")
    if any(
        not component.fullmatch(part)
        or part.endswith((".", " "))
        or part.split(".", 1)[0].rstrip(" .").upper() in reserved
        for part in parts
    ):
        raise MachinePolicySchemaError(code)
    return path


def _path_key(path: str) -> str:
    return path.replace("/", "\\").rstrip("\\").casefold()


def _paths_overlap(left: str, right: str) -> bool:
    a = _path_key(left)
    b = _path_key(right)
    return a == b or a.startswith(b + "\\") or b.startswith(a + "\\")


def _path_is_within(path: str, root: str) -> bool:
    candidate = _path_key(path)
    parent = _path_key(root)
    return candidate.startswith(parent + "\\")


def _unique_ids(values: Any, code: str) -> list[str]:
    if not isinstance(values, list) or not values:
        raise MachinePolicySchemaError(code)
    result = [_text(item, code, pattern=_ID) for item in values]
    folded = [item.casefold() for item in result]
    if len(folded) != len(set(folded)):
        raise MachinePolicySchemaError(code)
    return result


def validate_machine_policy_shape(raw: bytes) -> MachinePolicyShape:
    """Validate strict JSON/schema shape; never describe the result as trusted."""
    if not isinstance(raw, bytes) or not raw:
        raise MachinePolicySchemaError("policy_bytes_missing")
    try:
        doc = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs_no_duplicates)
    except MachinePolicySchemaError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise MachinePolicySchemaError("policy_json_invalid") from exc

    doc = _object(doc, _TOP, "policy_top_level_schema_invalid")
    if doc["schema_id"] != _SCHEMA_ID or isinstance(doc["schema_version"], bool) or not isinstance(doc["schema_version"], int) or doc["schema_version"] != _SCHEMA_VERSION:
        raise MachinePolicySchemaError("policy_schema_unsupported")
    policy_id = _text(doc["policy_id"], "policy_id_invalid", pattern=_ID)
    epoch = _integer(doc["policy_epoch"], "policy_epoch_invalid", minimum=1)
    issued = _timestamp(doc["issued_at"], "policy_issued_at_invalid")
    not_before = _timestamp(doc["not_before"], "policy_not_before_invalid")
    expires = _timestamp(doc["expires_at"], "policy_expires_at_invalid")
    if not issued <= not_before < expires:
        raise MachinePolicySchemaError("policy_validity_window_invalid")

    machine = _object(doc["machine_binding"], {"machine_id", "machine_fingerprint"}, "policy_machine_binding_invalid")
    _text(machine["machine_id"], "policy_machine_id_invalid", pattern=_ID)
    _text(machine["machine_fingerprint"], "policy_machine_fingerprint_invalid", pattern=_SHA256)
    _enum(doc["canonicalization_profile"], _ALLOWED_CANON, "policy_canonicalization_unsupported")

    trust = _object(doc["trust"], {"trust_anchor_ref", "signer_key_id", "signature_algorithm", "key_not_before", "key_expires_at", "rotation_chain", "revocation_source", "max_revocation_age_seconds"}, "policy_trust_schema_invalid")
    for key in ("trust_anchor_ref", "signer_key_id", "signature_algorithm", "revocation_source"):
        _text(trust[key], f"policy_{key}_invalid", pattern=_ID)
    key_start = _timestamp(trust["key_not_before"], "policy_key_not_before_invalid")
    key_end = _timestamp(trust["key_expires_at"], "policy_key_expires_at_invalid")
    if key_start >= key_end:
        raise MachinePolicySchemaError("policy_key_validity_invalid")
    if not key_start <= issued < expires <= key_end:
        raise MachinePolicySchemaError("policy_signer_validity_window_invalid")
    rotation_chain = trust["rotation_chain"]
    if (
        not isinstance(rotation_chain, list)
        or len(rotation_chain) > 16
        or any(not isinstance(x, str) or not _ID.fullmatch(x) for x in rotation_chain)
        or len({x.casefold() for x in rotation_chain}) != len(rotation_chain)
    ):
        raise MachinePolicySchemaError("policy_rotation_chain_invalid")
    _integer(trust["max_revocation_age_seconds"], "policy_revocation_age_invalid", minimum=1, maximum=31_536_000)

    roles = _object(doc["roles"], {"broker", "w14", "worker"}, "policy_roles_schema_invalid")
    for role_name in ("broker", "w14", "worker"):
        role = _object(roles[role_name], {"principal_type", "sid", "service_sid_attributes", "expected_token_type", "session_constraint"}, f"policy_{role_name}_schema_invalid")
        _text(role["principal_type"], f"policy_{role_name}_principal_type_invalid", pattern=_ID)
        _sid(role["sid"], f"policy_{role_name}_sid_invalid")
        _unique_ids(role["service_sid_attributes"], f"policy_{role_name}_service_sid_attributes_invalid")
        _enum(role["expected_token_type"], _ALLOWED_TOKEN_TYPES, f"policy_{role_name}_token_type_invalid")
        _enum(role["session_constraint"], _ALLOWED_SESSION_TYPES, f"policy_{role_name}_session_constraint_invalid")
    if len({roles[name]["sid"] for name in ("broker", "w14", "worker")}) != 3:
        raise MachinePolicySchemaError("policy_role_sid_collision")

    token = _object(doc["token_policy"], {"allowed_groups", "restricting_sids", "disabled_privileges", "integrity_level", "logon_session_required", "token_minting_method", "handle_duplication"}, "policy_token_schema_invalid")
    _unique_ids(token["allowed_groups"], "policy_allowed_groups_invalid")
    if not isinstance(token["restricting_sids"], list) or not token["restricting_sids"]:
        raise MachinePolicySchemaError("policy_restricting_sids_invalid")
    sids = [_sid(x, "policy_restricting_sid_invalid") for x in token["restricting_sids"]]
    if len(sids) != len(set(sids)):
        raise MachinePolicySchemaError("policy_restricting_sid_duplicate")
    _unique_ids(token["disabled_privileges"], "policy_disabled_privileges_invalid")
    _text(token["integrity_level"], "policy_integrity_level_invalid", pattern=_ID)
    if not isinstance(token["logon_session_required"], bool) or not isinstance(token["handle_duplication"], bool):
        raise MachinePolicySchemaError("policy_token_boolean_invalid")
    _text(token["token_minting_method"], "policy_token_minting_method_invalid", pattern=_ID)

    roots = _object(doc["roots"], {"runtime_root", "broker_namespace_root", "evidence_root", "filesystem", "volume_serial", "volume_file_id"}, "policy_roots_schema_invalid")
    for key in ("runtime_root", "broker_namespace_root", "evidence_root"):
        _absolute_local_path(roots[key], f"policy_{key}_invalid")
    _enum(roots["filesystem"], _ALLOWED_FILESYSTEMS, "policy_filesystem_unsupported")
    _integer(roots["volume_serial"], "policy_volume_serial_invalid")
    _text(roots["volume_file_id"], "policy_volume_file_id_invalid", pattern=_HEX_ID)
    protected_roots = [roots["runtime_root"], roots["broker_namespace_root"], roots["evidence_root"]]
    for index, left in enumerate(protected_roots):
        for right in protected_roots[index + 1:]:
            if _paths_overlap(left, right):
                raise MachinePolicySchemaError("policy_protected_roots_overlap")

    profiles = doc["acl_profiles"]
    if not isinstance(profiles, list) or not profiles:
        raise MachinePolicySchemaError("policy_acl_profiles_invalid")
    profile_ids: set[str] = set()
    for profile in profiles:
        profile = _object(profile, {"profile_id", "object_class", "owner_sid", "protected_dacl", "aces", "inheritance", "broker_positive_rights", "w14_denied_rights", "worker_denied_rights", "system_recovery"}, "policy_acl_profile_schema_invalid")
        pid = _text(profile["profile_id"], "policy_acl_profile_id_invalid", pattern=_ID).casefold()
        if pid in profile_ids:
            raise MachinePolicySchemaError("policy_acl_profile_duplicate")
        profile_ids.add(pid)
        _text(profile["object_class"], "policy_acl_object_class_invalid", pattern=_ID)
        _sid(profile["owner_sid"], "policy_acl_owner_sid_invalid")
        if not isinstance(profile["protected_dacl"], bool) or not isinstance(profile["system_recovery"], bool):
            raise MachinePolicySchemaError("policy_acl_boolean_invalid")
        if not isinstance(profile["inheritance"], bool):
            raise MachinePolicySchemaError("policy_acl_inheritance_invalid")
        aces = profile["aces"]
        if not isinstance(aces, list) or not aces:
            raise MachinePolicySchemaError("policy_acl_aces_invalid")
        seen_aces: set[tuple[str, int, int, str]] = set()
        for ace in aces:
            ace = _object(ace, {"sid", "mask", "flags", "ace_type"}, "policy_acl_ace_schema_invalid")
            sid = _sid(ace["sid"], "policy_acl_ace_sid_invalid")
            mask = _integer(ace["mask"], "policy_acl_ace_mask_invalid", minimum=1, maximum=2**32 - 1)
            flags = _integer(ace["flags"], "policy_acl_ace_flags_invalid", maximum=2**32 - 1)
            _text(ace["ace_type"], "policy_acl_ace_type_invalid", pattern=_ID)
            marker = (sid, mask, flags, ace["ace_type"])
            if marker in seen_aces:
                raise MachinePolicySchemaError("policy_acl_ace_duplicate")
            seen_aces.add(marker)
        for key in ("broker_positive_rights", "w14_denied_rights", "worker_denied_rights"):
            _unique_ids(profile[key], f"policy_{key}_invalid")

    runtime = _object(doc["runtime"], {"bundle_id", "bundle_version", "interpreter_path", "interpreter_sha256", "manifest_sha256", "files", "dependency_ids"}, "policy_runtime_schema_invalid")
    for key in ("bundle_id", "bundle_version", "dependency_ids"):
        if key == "dependency_ids":
            _unique_ids(runtime[key], "policy_runtime_dependencies_invalid")
        else:
            _text(runtime[key], f"policy_{key}_invalid", pattern=_ID)
    _absolute_local_path(runtime["interpreter_path"], "policy_interpreter_path_invalid")
    if not _path_is_within(runtime["interpreter_path"], roots["runtime_root"]):
        raise MachinePolicySchemaError("policy_interpreter_outside_runtime_root")
    for key in ("interpreter_sha256", "manifest_sha256"):
        _text(runtime[key], f"policy_{key}_invalid", pattern=_SHA256)
    if not isinstance(runtime["files"], list) or not runtime["files"]:
        raise MachinePolicySchemaError("policy_runtime_files_invalid")
    runtime_paths: set[str] = set()
    item_by_path: dict[str, str] = {}
    for item in runtime["files"]:
        item = _object(item, {"path", "size", "sha256"}, "policy_runtime_file_schema_invalid")
        path = _text(item["path"], "policy_runtime_file_path_invalid")
        if not path.isascii():
            raise MachinePolicySchemaError("policy_runtime_file_path_ambiguous")
        normalized_path = path.replace("\\", "/")
        parts = normalized_path.split("/")
        reserved = {"CON", "PRN", "AUX", "NUL"}
        reserved.update(f"{prefix}{number}" for prefix in ("COM", "LPT") for number in range(1, 10))
        if normalized_path.startswith("/") or ":" in path or any(part in {"", ".", ".."} for part in parts):
            raise MachinePolicySchemaError("policy_runtime_file_path_ambiguous")
        if any(part.endswith((".", " ")) or part.split(".", 1)[0].upper() in reserved for part in parts):
            raise MachinePolicySchemaError("policy_runtime_file_path_ambiguous")
        if normalized_path.casefold() in runtime_paths:
            raise MachinePolicySchemaError("policy_runtime_file_duplicate")
        runtime_paths.add(normalized_path.casefold())
        _integer(item["size"], "policy_runtime_file_size_invalid")
        file_sha256 = _text(item["sha256"], "policy_runtime_file_sha256_invalid", pattern=_SHA256)
        item_by_path[normalized_path.casefold()] = file_sha256

    interpreter_relative = runtime["interpreter_path"][len(roots["runtime_root"]) + 1:]
    interpreter_key = interpreter_relative.replace("\\", "/").casefold()
    if item_by_path.get(interpreter_key) != runtime["interpreter_sha256"]:
        raise MachinePolicySchemaError("policy_interpreter_inventory_binding_invalid")

    execution = _object(doc["execution"], {"operation_ids", "launch_flags", "job_object_limits", "timeout_seconds", "environment_allowlist", "output_roots"}, "policy_execution_schema_invalid")
    _unique_ids(execution["operation_ids"], "policy_operation_ids_invalid")
    _unique_ids(execution["launch_flags"], "policy_launch_flags_invalid")
    _unique_ids(execution["environment_allowlist"], "policy_environment_allowlist_invalid")
    _integer(execution["timeout_seconds"], "policy_timeout_invalid", minimum=1, maximum=86_400)
    limits = _object(execution["job_object_limits"], {"active_process_limit", "memory_bytes", "kill_on_job_close"}, "policy_job_limits_invalid")
    _integer(limits["active_process_limit"], "policy_job_process_limit_invalid", minimum=1, maximum=65_535)
    _integer(limits["memory_bytes"], "policy_job_memory_invalid", minimum=1)
    if not isinstance(limits["kill_on_job_close"], bool) or limits["kill_on_job_close"] is not True:
        raise MachinePolicySchemaError("policy_job_kill_on_close_required")
    if not isinstance(execution["output_roots"], list) or not execution["output_roots"]:
        raise MachinePolicySchemaError("policy_output_roots_invalid")
    output_roots: list[str] = []
    for root in execution["output_roots"]:
        _absolute_local_path(root, "policy_output_root_invalid")
        if any(_paths_overlap(root, protected) for protected in protected_roots):
            raise MachinePolicySchemaError("policy_output_root_overlaps_protected_root")
        if any(_paths_overlap(root, prior) for prior in output_roots):
            raise MachinePolicySchemaError("policy_output_roots_overlap")
        output_roots.append(root)

    evidence = _object(doc["evidence"], {"run_manifest_schema", "file_acl_transition", "signing_identity", "flush_and_readback", "retention_days", "recovery_policy"}, "policy_evidence_schema_invalid")
    for key in ("run_manifest_schema", "file_acl_transition", "signing_identity", "recovery_policy"):
        _text(evidence[key], f"policy_{key}_invalid", pattern=_ID)
    if not isinstance(evidence["flush_and_readback"], bool) or evidence["flush_and_readback"] is not True:
        raise MachinePolicySchemaError("policy_evidence_flush_readback_required")
    _integer(evidence["retention_days"], "policy_evidence_retention_invalid", minimum=1, maximum=36_500)

    revocation = _object(doc["revocation"], {"policy_epoch_floor", "signer_revocation_ref", "max_status_age_seconds", "unavailable_behavior", "rollback_behavior"}, "policy_revocation_schema_invalid")
    epoch_floor = _integer(revocation["policy_epoch_floor"], "policy_epoch_floor_invalid", minimum=1)
    if epoch_floor > epoch:
        raise MachinePolicySchemaError("policy_epoch_below_rollback_floor")
    _text(revocation["signer_revocation_ref"], "policy_signer_revocation_ref_invalid", pattern=_ID)
    _integer(revocation["max_status_age_seconds"], "policy_revocation_status_age_invalid", minimum=1, maximum=31_536_000)
    _enum(revocation["unavailable_behavior"], _ALLOWED_REVOCATION_FAILURE, "policy_revocation_behavior_invalid")
    _enum(revocation["rollback_behavior"], {"fail-closed"}, "policy_revocation_behavior_invalid")

    return MachinePolicyShape(policy_id=policy_id, policy_epoch=epoch, raw_sha256=hashlib.sha256(raw).hexdigest())
