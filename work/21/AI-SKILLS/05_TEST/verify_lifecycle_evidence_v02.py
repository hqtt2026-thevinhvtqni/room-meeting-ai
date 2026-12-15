"""Offline integrity checks for Work 21 lifecycle evidence bundles.

This module does not grant authority or execute lifecycle actions. It checks
local evidence bytes and consistency between supplied lifecycle records.
"""
from __future__ import annotations
import hashlib
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import unquote, urlparse


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def resolve_evidence_ref(reference: str, evidence_root: Path) -> Path:
    """Resolve file://relative/path safely under evidence_root; reject traversal."""
    parsed = urlparse(reference)
    if parsed.scheme != "file" or parsed.netloc not in ("", "localhost"):
        raise ValueError("unsupported_evidence_reference_scheme")
    raw_path = unquote(parsed.path)
    if not raw_path or raw_path.startswith(("/", "\\")):
        raise ValueError("evidence_reference_must_be_relative")
    root = evidence_root.resolve()
    candidate = (root / raw_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise ValueError("evidence_path_escapes_root") from exc
    if not candidate.is_file():
        raise FileNotFoundError("evidence_file_missing")
    return candidate


def verify_file_evidence(reference: str, expected_digest: str, evidence_root: Path) -> list[str]:
    try:
        path = resolve_evidence_ref(reference, evidence_root)
    except (ValueError, FileNotFoundError) as exc:
        return [str(exc)]
    actual = sha256_file(path)
    return [] if actual == expected_digest else ["evidence_digest_mismatch"]


def verify_record_links(records: Iterable[dict[str, Any]]) -> list[str]:
    """Check record IDs, lifecycle reference types, and digest/pointer linkage."""
    items = list(records)
    by_id: dict[str, dict[str, Any]] = {}
    errors: list[str] = []
    for record in items:
        record_id = record.get("record_id")
        if not isinstance(record_id, str) or not record_id:
            errors.append("record_id_missing")
            continue
        if record_id in by_id:
            errors.append("duplicate_record_id:" + record_id)
        by_id[record_id] = record

    def ref(ref_id: str, expected_type: str, label: str) -> dict[str, Any] | None:
        target = by_id.get(ref_id)
        if target is None:
            errors.append(label + ":reference_not_found")
            return None
        if target.get("record_type") != expected_type:
            errors.append(label + ":reference_type_mismatch")
            return None
        return target

    for record in items:
        kind = record.get("record_type")
        if kind == "evaluation_report":
            candidate = ref(record.get("candidate_ref", ""), "candidate_version", "evaluation.candidate_ref")
            if candidate and candidate.get("artifact_digest") != record.get("candidate_digest"):
                errors.append("evaluation_candidate_digest_mismatch")
        elif kind == "gate_decision":
            candidate = ref(record.get("candidate_ref", ""), "candidate_version", "gate.candidate_ref")
            evaluation = ref(record.get("evaluation_ref", ""), "evaluation_report", "gate.evaluation_ref")
            if evaluation and evaluation.get("candidate_ref") != record.get("candidate_ref"):
                errors.append("gate_evaluation_candidate_mismatch")
            if candidate and evaluation and candidate.get("artifact_digest") != evaluation.get("candidate_digest"):
                errors.append("gate_candidate_evaluation_digest_mismatch")
        elif kind == "promotion_event":
            gate = ref(record.get("gate_decision_ref", ""), "gate_decision", "promotion.gate_decision_ref")
            evaluation = ref(record.get("evaluation_ref", ""), "evaluation_report", "promotion.evaluation_ref")
            if gate and gate.get("decision") != "ACCEPT_FOR_STAGING":
                errors.append("promotion_gate_not_accepted")
            if gate and evaluation and gate.get("evaluation_ref") != record.get("evaluation_ref"):
                errors.append("promotion_gate_evaluation_ref_mismatch")
            if evaluation and evaluation.get("candidate_digest") != record.get("candidate_digest"):
                errors.append("promotion_evaluation_digest_mismatch")
            if evaluation and gate and evaluation.get("candidate_ref") != gate.get("candidate_ref"):
                errors.append("promotion_candidate_reference_mismatch")
        elif kind == "rollback_event":
            known_good = [
                x for x in items
                if x.get("record_type") == "candidate_version"
                and x.get("candidate_version") == record.get("target_version")
                and x.get("artifact_digest") == record.get("target_digest")
            ]
            if not known_good:
                errors.append("rollback_target_not_found_in_supplied_lineage")
    return errors
