from __future__ import annotations

import pytest

from execution_host.w10_contract import (
    OPERATIONS,
    W10Adapter,
    W10AdapterBlocked,
    W10ExecutionEnvelope,
    W10UnknownOutcome,
    build_envelope,
    validate_receipt,
)


def validated_grant(**overrides):
    value = {
        "grant_id": "GRANT-" + "a" * 32,
        "work_id": "W70",
        "purpose": "room_hop_execute",
        "policy_revision": "b" * 64,
        "source_sha256": "c" * 64,
        "allowed_operations": ["list_directory", "run_pytest"],
    }
    value.update(overrides)
    return value


def request(operation="list_directory", parameters=None):
    return build_envelope(
        validated_grant(),
        execution_id="exec-01",
        operation=operation,
        parameters=parameters or {"path": "workspace"},
        timeout_seconds=30,
    )


def receipt(envelope, **overrides):
    value = {
        "schema_version": "wp-co05-w10-v1",
        "correlation_id": envelope.correlation_id,
        "idempotency_key": envelope.idempotency_key,
        "request_sha256": envelope.request_sha256,
        "receipt_id": "receipt-01",
        "status": "PASS",
        "result_sha256": "d" * 64,
        "evidence_refs": ["evidence:receipt-01"],
        "process_tree_state": "NOT_APPLICABLE",
    }
    value.update(overrides)
    return value


def test_contract_lists_only_six_operations():
    assert OPERATIONS == {
        "list_directory",
        "read_file",
        "write_file",
        "run_pytest",
        "run_powershell_script",
        "validate_acceptance_manifest",
    }


def test_authorized_flag_alone_never_grants_operation():
    grant = validated_grant(allowed_operations=[], authorized=True)
    with pytest.raises(W10AdapterBlocked, match="operation_not_authorized_by_core"):
        build_envelope(
            grant,
            execution_id="exec-01",
            operation="list_directory",
            parameters={},
            timeout_seconds=30,
        )


def test_unknown_operation_and_scope_are_blocked():
    with pytest.raises(W10AdapterBlocked, match="operation_not_supported"):
        build_envelope(
            validated_grant(allowed_operations=[]),
            execution_id="exec-01",
            operation="run_arbitrary_shell",
            parameters={},
            timeout_seconds=30,
        )
    with pytest.raises(W10AdapterBlocked, match="operation_not_authorized_by_core"):
        build_envelope(
            validated_grant(allowed_operations=["read_file"]),
            execution_id="exec-01",
            operation="write_file",
            parameters={},
            timeout_seconds=30,
        )


def test_envelope_has_no_bearer_token_or_authorized_claim():
    envelope = request().as_dict()
    assert "grant_token" not in envelope
    assert "authorized" not in envelope
    assert "grant_id" not in envelope
    assert envelope["operation"] == "list_directory"


def test_request_hash_changes_with_payload_but_idempotency_key_does_not():
    first = request("list_directory", {"path": "workspace/a"})
    changed = request("list_directory", {"path": "workspace/b"})
    assert first.idempotency_key == changed.idempotency_key
    assert first.request_sha256 != changed.request_sha256


def test_request_hash_binds_policy_source_and_timeout():
    base = request()
    changed_grant = validated_grant(source_sha256="e" * 64)
    changed = build_envelope(
        changed_grant,
        execution_id="exec-01",
        operation="list_directory",
        parameters={"path": "workspace"},
        timeout_seconds=31,
    )
    assert base.idempotency_key == changed.idempotency_key
    assert base.request_sha256 != changed.request_sha256


def test_default_transport_fails_closed_without_send():
    adapter = W10Adapter()
    with pytest.raises(W10AdapterBlocked, match="authenticated_w10_transport_not_integrated"):
        adapter.submit_once(request())


def test_ambiguous_transport_error_is_unknown_and_not_retried():
    class LostReply:
        calls = 0

        def send_once(self, envelope):
            self.calls += 1
            raise TimeoutError("reply lost after possible acceptance")

    transport = LostReply()
    with pytest.raises(W10UnknownOutcome, match="w10_handoff_outcome_unknown"):
        W10Adapter(transport).submit_once(request())
    assert transport.calls == 1


def test_pass_requires_matching_receipt_and_terminal_job_for_process_ops():
    process_request = request("run_pytest", {"workspace": "snapshot"})
    raw = receipt(process_request, process_tree_state="UNKNOWN")
    with pytest.raises(W10UnknownOutcome, match="w10_pass_receipt_unproven"):
        validate_receipt(raw, process_request)


def test_fake_provider_receipt_is_only_a_contract_test_double():
    class FakeProvider:
        def send_once(self, envelope):
            return receipt(envelope)

    result = W10Adapter(FakeProvider()).submit_once(request())
    assert result.status == "PASS"
    assert result.correlation_id == "exec-01"


def test_mismatched_receipt_is_unknown_outcome():
    class MismatchedProvider:
        def send_once(self, envelope):
            return receipt(envelope, request_sha256="e" * 64)

    with pytest.raises(W10UnknownOutcome, match="w10_receipt_binding_mismatch"):
        W10Adapter(MismatchedProvider()).submit_once(request())

