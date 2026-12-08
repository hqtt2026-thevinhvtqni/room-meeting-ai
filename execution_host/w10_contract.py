from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Mapping, Protocol


SCHEMA_VERSION = "wp-co05-w10-v1"
OPERATIONS = frozenset(
    {
        "list_directory",
        "read_file",
        "write_file",
        "run_pytest",
        "run_powershell_script",
        "validate_acceptance_manifest",
    }
)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_ID = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")
_PROCESS_OPERATIONS = frozenset({"run_pytest", "run_powershell_script"})


class W10AdapterError(RuntimeError):
    """A W10 request was rejected before a safe result could be accepted."""


class W10AdapterBlocked(W10AdapterError):
    pass


class W10UnknownOutcome(W10AdapterError):
    """A send may have occurred; callers must not automatically resubmit."""


@dataclass(frozen=True)
class W10ExecutionEnvelope:
    """W14-to-W10 contract. It carries no Core bearer token or authorized flag."""

    schema_version: str
    correlation_id: str
    idempotency_key: str
    request_sha256: str
    work_id: str
    execution_id: str
    purpose: str
    policy_revision: str
    source_sha256: str
    operation: str
    parameters: dict[str, Any]
    timeout_seconds: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "correlation_id": self.correlation_id,
            "idempotency_key": self.idempotency_key,
            "request_sha256": self.request_sha256,
            "work_id": self.work_id,
            "execution_id": self.execution_id,
            "purpose": self.purpose,
            "policy_revision": self.policy_revision,
            "source_sha256": self.source_sha256,
            "operation": self.operation,
            "parameters": self.parameters,
            "timeout_seconds": self.timeout_seconds,
        }


def build_envelope(
    validated_grant: Mapping[str, Any],
    *,
    execution_id: str,
    operation: str,
    parameters: Mapping[str, Any],
    timeout_seconds: int,
) -> W10ExecutionEnvelope:
    """Build from W14's online-validated Core response; never consult `authorized`."""
    if not isinstance(validated_grant, Mapping):
        raise W10AdapterBlocked("validated_core_grant_required")
    required = (
        "work_id",
        "grant_id",
        "purpose",
        "policy_revision",
        "source_sha256",
        "allowed_operations",
    )
    if any(not isinstance(validated_grant.get(key), str) or not validated_grant[key].strip()
           for key in required[:-1]):
        raise W10AdapterBlocked("core_grant_scope_incomplete")
    if (
        not isinstance(validated_grant.get("allowed_operations"), list)
        or any(not isinstance(value, str) or value not in OPERATIONS
               for value in validated_grant["allowed_operations"])
    ):
        raise W10AdapterBlocked("core_grant_operation_scope_invalid")
    if not isinstance(operation, str) or operation not in OPERATIONS:
        raise W10AdapterBlocked("operation_not_supported")
    if operation not in validated_grant["allowed_operations"]:
        raise W10AdapterBlocked("operation_not_authorized_by_core")
    if not _ID.fullmatch(execution_id):
        raise W10AdapterBlocked("execution_id_invalid")
    if not _SHA256.fullmatch(validated_grant["policy_revision"]):
        raise W10AdapterBlocked("policy_revision_invalid")
    if not _SHA256.fullmatch(validated_grant["source_sha256"]):
        raise W10AdapterBlocked("source_sha256_invalid")
    if (
        not isinstance(timeout_seconds, int)
        or isinstance(timeout_seconds, bool)
        or not 1 <= timeout_seconds <= 900
    ):
        raise W10AdapterBlocked("timeout_invalid")
    if not isinstance(parameters, Mapping):
        raise W10AdapterBlocked("operation_parameters_invalid")
    try:
        canonical_parameters = json.loads(
            json.dumps(parameters, sort_keys=True, separators=(",", ":"), allow_nan=False)
        )
        payload = json.dumps(
            {
                "work_id": validated_grant["work_id"],
                "execution_id": execution_id,
                "purpose": validated_grant["purpose"],
                "policy_revision": validated_grant["policy_revision"],
                "source_sha256": validated_grant["source_sha256"],
                "operation": operation,
                "parameters": canonical_parameters,
                "timeout_seconds": timeout_seconds,
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, RecursionError):
        raise W10AdapterBlocked("operation_parameters_invalid") from None
    request_sha256 = hashlib.sha256(payload).hexdigest()
    idempotency_key = hashlib.sha256(
        (validated_grant["grant_id"] + "\0" + execution_id).encode("utf-8")
    ).hexdigest()
    return W10ExecutionEnvelope(
        schema_version=SCHEMA_VERSION,
        correlation_id=execution_id,
        idempotency_key=idempotency_key,
        request_sha256=request_sha256,
        work_id=validated_grant["work_id"],
        execution_id=execution_id,
        purpose=validated_grant["purpose"],
        policy_revision=validated_grant["policy_revision"],
        source_sha256=validated_grant["source_sha256"],
        operation=operation,
        parameters=canonical_parameters,
        timeout_seconds=timeout_seconds,
    )


@dataclass(frozen=True)
class W10Receipt:
    schema_version: str
    correlation_id: str
    idempotency_key: str
    request_sha256: str
    receipt_id: str
    status: str
    result_sha256: str | None
    evidence_refs: tuple[str, ...]
    process_tree_state: str


def validate_receipt(
    receipt: Mapping[str, Any], envelope: W10ExecutionEnvelope
) -> W10Receipt:
    """Validate response binding/shape; transport must separately authenticate W10."""
    if not isinstance(receipt, Mapping):
        raise W10UnknownOutcome("w10_receipt_invalid")
    fields = {
        "schema_version", "correlation_id", "idempotency_key", "request_sha256",
        "receipt_id", "status", "result_sha256", "evidence_refs", "process_tree_state",
    }
    if set(receipt) != fields:
        raise W10UnknownOutcome("w10_receipt_schema_mismatch")
    if (
        receipt["schema_version"] != SCHEMA_VERSION
        or receipt["correlation_id"] != envelope.correlation_id
        or receipt["idempotency_key"] != envelope.idempotency_key
        or receipt["request_sha256"] != envelope.request_sha256
        or not isinstance(receipt["receipt_id"], str)
        or not _ID.fullmatch(receipt["receipt_id"])
    ):
        raise W10UnknownOutcome("w10_receipt_binding_mismatch")
    statuses = {"PASS", "FAIL", "BLOCKED", "UNKNOWN_OUTCOME"}
    if not isinstance(receipt["status"], str) or receipt["status"] not in statuses:
        raise W10UnknownOutcome("w10_receipt_status_invalid")
    if not isinstance(receipt["evidence_refs"], list) or any(
        not isinstance(item, str) or not item for item in receipt["evidence_refs"]
    ):
        raise W10UnknownOutcome("w10_receipt_evidence_invalid")
    tree_state = receipt["process_tree_state"]
    expected_tree_state = "TERMINATED" if envelope.operation in _PROCESS_OPERATIONS else "NOT_APPLICABLE"
    if not isinstance(tree_state, str) or tree_state not in {expected_tree_state, "UNKNOWN"}:
        raise W10UnknownOutcome("w10_receipt_process_tree_invalid")
    result_hash = receipt["result_sha256"]
    if result_hash is not None and (not isinstance(result_hash, str) or not _SHA256.fullmatch(result_hash)):
        raise W10UnknownOutcome("w10_receipt_result_digest_invalid")
    if receipt["status"] == "PASS" and (
        result_hash is None or tree_state != expected_tree_state or not receipt["evidence_refs"]
    ):
        raise W10UnknownOutcome("w10_pass_receipt_unproven")
    return W10Receipt(
        schema_version=SCHEMA_VERSION,
        correlation_id=receipt["correlation_id"],
        idempotency_key=receipt["idempotency_key"],
        request_sha256=receipt["request_sha256"],
        receipt_id=receipt["receipt_id"],
        status=receipt["status"],
        result_sha256=result_hash,
        evidence_refs=tuple(receipt["evidence_refs"]),
        process_tree_state=tree_state,
    )


class W10Transport(Protocol):
    """A future implementation must authenticate the connected W10 Windows SID."""

    def send_once(self, envelope: W10ExecutionEnvelope) -> Mapping[str, Any]:
        """One handoff only; no automatic retry is permitted."""
        ...


class UnavailableW10Transport:
    """Default transport while authenticated Named Pipe ingress is absent."""

    def send_once(self, envelope: W10ExecutionEnvelope) -> Mapping[str, Any]:
        raise W10AdapterBlocked("authenticated_w10_transport_not_integrated")


class W10Adapter:
    def __init__(self, transport: W10Transport | None = None) -> None:
        self._transport = transport or UnavailableW10Transport()

    def submit_once(self, envelope: W10ExecutionEnvelope) -> W10Receipt:
        try:
            raw = self._transport.send_once(envelope)
        except W10AdapterBlocked:
            raise
        except Exception:
            # A transport exception cannot prove that W10 did not accept work.
            raise W10UnknownOutcome("w10_handoff_outcome_unknown") from None
        return validate_receipt(raw, envelope)

