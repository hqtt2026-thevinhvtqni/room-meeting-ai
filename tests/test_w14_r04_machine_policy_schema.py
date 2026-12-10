from __future__ import annotations

import copy
import json

import pytest

from execution_host.r04_machine_policy_schema import (
    MachinePolicySchemaError,
    validate_machine_policy_shape,
)


def _policy():
    sid = lambda n: f"S-1-5-21-100-200-300-{n}"
    return {
        "schema_id": "room-hop.machine-trust-policy",
        "schema_version": 1,
        "policy_id": "synthetic-policy",
        "policy_epoch": 7,
        "issued_at": "2026-12-10T00:00:00Z",
        "not_before": "2026-12-10T00:00:00Z",
        "expires_at": "2027-01-10T00:00:00Z",
        "machine_binding": {"machine_id": "synthetic-machine", "machine_fingerprint": "a" * 64},
        "canonicalization_profile": "utf8-json-no-duplicate-keys-v1",
        "trust": {
            "trust_anchor_ref": "synthetic-anchor", "signer_key_id": "synthetic-key",
            "signature_algorithm": "synthetic-algorithm",
            "key_not_before": "2026-01-01T00:00:00Z", "key_expires_at": "2027-02-01T00:00:00Z",
            "rotation_chain": [], "revocation_source": "synthetic-revocation",
            "max_revocation_age_seconds": 3600,
        },
        "roles": {
            "broker": {"principal_type": "synthetic-service", "sid": sid(1), "service_sid_attributes": ["synthetic-attribute"], "expected_token_type": "primary", "session_constraint": "service-session"},
            "w14": {"principal_type": "synthetic-service", "sid": sid(2), "service_sid_attributes": ["synthetic-attribute"], "expected_token_type": "primary", "session_constraint": "service-session"},
            "worker": {"principal_type": "synthetic-service", "sid": sid(3), "service_sid_attributes": ["synthetic-attribute"], "expected_token_type": "primary", "session_constraint": "any"},
        },
        "token_policy": {
            "allowed_groups": ["synthetic-group"], "restricting_sids": [sid(4)],
            "disabled_privileges": ["synthetic-privilege"], "integrity_level": "synthetic-integrity",
            "logon_session_required": True, "token_minting_method": "synthetic-method", "handle_duplication": False,
        },
        "roots": {
            "runtime_root": "D:\\synthetic\\runtime",
            "broker_namespace_root": "D:\\synthetic\\broker",
            "evidence_root": "D:\\synthetic\\evidence",
            "filesystem": "NTFS", "volume_serial": 1234, "volume_file_id": "a1b2c3d4",
        },
        "acl_profiles": [{
            "profile_id": "synthetic-runtime", "object_class": "directory", "owner_sid": sid(1),
            "protected_dacl": True, "inheritance": False,
            "aces": [{"sid": sid(1), "mask": 1, "flags": 0, "ace_type": "allow"}],
            "broker_positive_rights": ["synthetic-read"], "w14_denied_rights": ["synthetic-write"],
            "worker_denied_rights": ["synthetic-write"], "system_recovery": True,
        }],
        "runtime": {
            "bundle_id": "synthetic-runtime", "bundle_version": "v1",
            "interpreter_path": "D:\\synthetic\\runtime\\python.exe",
            "interpreter_sha256": "b" * 64, "manifest_sha256": "c" * 64,
            "files": [{"path": "python.exe", "size": 10, "sha256": "b" * 64}],
            "dependency_ids": ["synthetic-dependency"],
        },
        "execution": {
            "operation_ids": ["synthetic-operation"], "launch_flags": ["synthetic-flag"],
            "job_object_limits": {"active_process_limit": 1, "memory_bytes": 1048576, "kill_on_job_close": True},
            "timeout_seconds": 60, "environment_allowlist": ["PATH"],
            "output_roots": ["D:\\synthetic\\output"],
        },
        "evidence": {
            "run_manifest_schema": "synthetic-run-manifest", "file_acl_transition": "synthetic-transition",
            "signing_identity": "synthetic-signer", "flush_and_readback": True,
            "retention_days": 30, "recovery_policy": "synthetic-recovery",
        },
        "revocation": {
            "policy_epoch_floor": 1, "signer_revocation_ref": "synthetic-status",
            "max_status_age_seconds": 3600, "unavailable_behavior": "fail-closed",
            "rollback_behavior": "fail-closed",
        },
    }


def _raw(doc):
    return json.dumps(doc, separators=(",", ":"), sort_keys=True).encode()


def test_accepts_synthetic_shape_without_claiming_trust():
    result = validate_machine_policy_shape(_raw(_policy()))
    assert result.policy_id == "synthetic-policy"
    assert result.policy_epoch == 7
    assert len(result.raw_sha256) == 64


@pytest.mark.parametrize("mutation", [
    lambda d: d.pop("trust"),
    lambda d: d.update(extra_authority="caller"),
    lambda d: d.update(schema_version=2),
    lambda d: d.update(policy_epoch=True),
    lambda d: d.update(expires_at="2026-12-01T00:00:00Z"),
    lambda d: d["roots"].update(runtime_root="\\\\server\\share"),
    lambda d: d["runtime"].update(interpreter_path="D:\\runtime\\..\\python.exe"),
    lambda d: d["roles"]["worker"].update(sid=d["roles"]["w14"]["sid"]),
    lambda d: d["execution"]["job_object_limits"].update(kill_on_job_close=False),
    lambda d: d["revocation"].update(unavailable_behavior="accept-stale"),
    lambda d: d["revocation"].update(policy_epoch_floor=8),
    lambda d: d["trust"].update(key_expires_at="2026-12-09T00:00:00Z"),
    lambda d: d["trust"].update(rotation_chain=["key-a", "KEY-A"]),
    lambda d: d["runtime"]["files"][0].update(sha256="e" * 64),
    lambda d: d["runtime"]["files"][0].update(path="pýthon.exe"),
    lambda d: d["roles"]["broker"].update(sid="S-2-5-18"),
    lambda d: d["roles"]["broker"].update(sid="S-1-5"),
    lambda d: d["roles"]["broker"].update(sid="S-1-5-4294967296"),
    lambda d: d["roles"]["broker"].update(sid="S-1-5-" + "9" * 5000),
    lambda d: d["roots"].update(runtime_root=r"D:\sýnthétic\runtime"),
    lambda d: d["roots"].update(runtime_root=r"D:\synthetic\CON .txt"),
    lambda d: d["runtime"]["files"].append(copy.deepcopy(d["runtime"]["files"][0])),
])
def test_rejects_invalid_or_ambiguous_policy_shape(mutation):
    doc = _policy()
    mutation(doc)
    with pytest.raises(MachinePolicySchemaError):
        validate_machine_policy_shape(_raw(doc))


def test_rejects_duplicate_json_keys_before_materialization():
    raw = _raw(_policy()).decode()
    raw = raw.replace('"policy_epoch":7', '"policy_epoch":7,"policy_epoch":8')
    with pytest.raises(MachinePolicySchemaError, match="policy_duplicate_json_key"):
        validate_machine_policy_shape(raw.encode())


def test_rejects_non_utc_or_naive_timestamps():
    doc = _policy()
    doc["issued_at"] = "2026-12-10T00:00:00"
    with pytest.raises(MachinePolicySchemaError, match="policy_issued_at_invalid"):
        validate_machine_policy_shape(_raw(doc))


def test_rejects_bool_for_numeric_fields():
    doc = _policy()
    doc["roots"]["volume_serial"] = True
    with pytest.raises(MachinePolicySchemaError, match="policy_volume_serial_invalid"):
        validate_machine_policy_shape(_raw(doc))


def test_rejects_casefold_duplicate_acl_profile_ids():
    doc = _policy()
    doc["acl_profiles"].append(copy.deepcopy(doc["acl_profiles"][0]))
    doc["acl_profiles"][1]["profile_id"] = "SYNTHETIC-RUNTIME"
    with pytest.raises(MachinePolicySchemaError, match="policy_acl_profile_duplicate"):
        validate_machine_policy_shape(_raw(doc))


def test_rejects_invalid_utf8_and_malformed_json():
    for raw in (b"\xff", b"{"):
        with pytest.raises(MachinePolicySchemaError):
            validate_machine_policy_shape(raw)



def test_rejects_protected_root_overlap_case_insensitively():
    doc = _policy()
    doc["roots"]["evidence_root"] = "d:\\SYNTHETIC\\RUNTIME\\evidence"
    with pytest.raises(MachinePolicySchemaError, match="policy_protected_roots_overlap"):
        validate_machine_policy_shape(_raw(doc))


def test_rejects_output_root_nested_under_runtime_root():
    doc = _policy()
    doc["execution"]["output_roots"] = ["D:\\synthetic\\runtime\\cache"]
    with pytest.raises(MachinePolicySchemaError, match="policy_output_root_overlaps_protected_root"):
        validate_machine_policy_shape(_raw(doc))


def test_rejects_output_roots_that_overlap_each_other():
    doc = _policy()
    doc["execution"]["output_roots"] = [
        "D:\\synthetic\\output",
        "d:\\SYNTHETIC\\OUTPUT\\temp",
    ]
    with pytest.raises(MachinePolicySchemaError, match="policy_output_roots_overlap"):
        validate_machine_policy_shape(_raw(doc))


def test_rejects_interpreter_outside_authenticated_runtime_root():
    doc = _policy()
    doc["runtime"]["interpreter_path"] = "D:\\synthetic\\other\\python.exe"
    with pytest.raises(MachinePolicySchemaError, match="policy_interpreter_outside_runtime_root"):
        validate_machine_policy_shape(_raw(doc))


def test_rejects_noncanonical_or_out_of_range_sids():
    doc = _policy()
    doc["roles"]["broker"]["sid"] = "S-1-05-21-100-200-300-1"
    with pytest.raises(MachinePolicySchemaError, match="policy_broker_sid_invalid"):
        validate_machine_policy_shape(_raw(doc))


@pytest.mark.parametrize("bad_component", [
    "bad*name", "bad?name", 'bad"name', "bad<name", "bad>name", "bad|name",
    "CON.txt", "con .txt", "trailing.", "trailing ", ".hidden",
    " space-leading", "a" * 129,
])
def test_rejects_native_walker_invalid_root_and_interpreter_components(bad_component):
    from execution_host.r04_machine_policy_schema import _absolute_local_path

    with pytest.raises(MachinePolicySchemaError):
        _absolute_local_path(f"D:\\synthetic\\{bad_component}", "path_invalid")


def test_schema_accepted_policy_paths_are_accepted_by_native_walker_parser():
    from execution_host.windows_ancestor_walker import parse_broker_root_path

    doc = _policy()
    validate_machine_policy_shape(_raw(doc))
    for path in (
        doc["roots"]["runtime_root"],
        doc["roots"]["broker_namespace_root"],
        doc["roots"]["evidence_root"],
        doc["runtime"]["interpreter_path"],
        *doc["execution"]["output_roots"],
    ):
        parse_broker_root_path(path)


@pytest.mark.parametrize("path_field", ["runtime_root", "broker_namespace_root", "evidence_root"])
def test_rejects_schema_native_grammar_mismatch_for_protected_roots(path_field):
    doc = _policy()
    doc["roots"][path_field] = r"D:\synthetic\bad?component"
    with pytest.raises(MachinePolicySchemaError, match=f"policy_{path_field}_invalid"):
        validate_machine_policy_shape(_raw(doc))


def test_rejects_schema_native_grammar_mismatch_for_output_root():
    doc = _policy()
    doc["execution"]["output_roots"] = [r"D:\synthetic\bad|component"]
    with pytest.raises(MachinePolicySchemaError, match="policy_output_root_invalid"):
        validate_machine_policy_shape(_raw(doc))
