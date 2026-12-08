"""Deterministic query-constraint guard (experimental, opt-in).

This guard prevents lexical overlap from overriding explicit entity, location,
region, and measure/period constraints. It is deliberately opt-in: baseline
BM25-lite retrieval is unchanged unless the evaluator/runtime caller enables it.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Iterable


REGION_RE = re.compile(r"\bkhu\s+([a-z])\b", re.IGNORECASE)
BRANCH_RE = re.compile(
    r"\bchi\s+nhánh\s+(.+?)(?=\s+(?:trong|vào|tại|quý|năm|có|là|đạt)\b|[?.!,;:]|$)",
    re.IGNORECASE,
)
QUARTER_RE = re.compile(r"\bquý\s*([1-4])\b", re.IGNORECASE)


def _normalise(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def extract_query_constraints(query: str) -> dict:
    """Extract only explicit high-confidence constraints; never infer entities."""
    normal = _normalise(query)
    constraints: dict[str, str] = {}
    region = REGION_RE.search(normal)
    if region:
        constraints["region"] = f"khu {region.group(1).casefold()}"
    branch = BRANCH_RE.search(normal)
    if branch:
        location = branch.group(1).strip(" .,:;?!")
        if location:
            constraints["branch_location"] = location
    quarter = QUARTER_RE.search(normal)
    if quarter and "doanh thu" in normal:
        constraints["measure_period"] = f"doanh thu|quý {quarter.group(1)}"
    return constraints


def filter_results(query: str, results: Iterable) -> tuple[list, list[dict]]:
    """Filter ranked results that violate explicit query constraints.

    Returns (kept_results, rejected_diagnostics). With no extracted constraints,
    preserves the original result sequence exactly.
    """
    constraints = extract_query_constraints(query)
    ranked = list(results)
    if not constraints:
        return ranked, []

    kept = []
    rejected: list[dict] = []
    for result in ranked:
        text = _normalise(getattr(result, "text", ""))
        reasons: list[str] = []
        region = constraints.get("region")
        if region and region not in text:
            reasons.append("REGION_MISMATCH")
        branch_location = constraints.get("branch_location")
        if branch_location and branch_location not in text:
            reasons.append("BRANCH_LOCATION_MISMATCH")
        measure_period = constraints.get("measure_period")
        if measure_period:
            measure, period = measure_period.split("|", 1)
            sentences = re.split(r"[.!?\n]+", text)
            if not any(measure in sentence and period in sentence for sentence in sentences):
                reasons.append("MEASURE_PERIOD_NOT_COLOCATED")
        if reasons:
            rejected.append({
                "source_id": getattr(result, "source_id", None),
                "chunk_id": getattr(result, "chunk_id", None),
                "score": getattr(result, "score", None),
                "reasons": reasons,
            })
        else:
            kept.append(result)
    return kept, rejected
