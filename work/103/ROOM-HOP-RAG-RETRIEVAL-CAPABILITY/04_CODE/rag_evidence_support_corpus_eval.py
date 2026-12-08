"""Work 103 — Gate C preparatory experiment (v1, REPORT-ONLY).

Runs the real retrieval pipeline (rag_retrieval RetrievalIndex) at the
corpus fixture operating point, feeds the retrieved spans to the
evidence-support stage (rag_evidence_support.assess_support) with
versioned Fact Specs V3 DRAFT (EVIDENCE_SUPPORT_FACT_SPECS_V3_DRAFT.json), and reports
the five-state decision per query.

It additionally reports two diagnostic signals (still report-only):
- Citation-source alignment (DEBT-ES-08 seed): for answerable rows with
  fixture-declared expected sources, whether the cited source matches.
- Relaxed-threshold retrieval probe (DEBT-ES-06 material): for answerable
  rows whose expected source is NOT retrieved at the operating point, the
  best expected-source score within a top-10 search at min_score=0.0,
  quantifying how far the operating threshold sits from surfacing it.

This harness is a DIAGNOSTIC, not a gate:
- It always exits 0 when the evaluation itself completes (report-only),
  even if every row mismatches its authored ideal decision.
- It exits 1 only on fixture/spec loading or validation errors.
- Fact Specs V3 is a PARTIALLY ADJUDICATED DRAFT: rows without a recorded
  independent disposition remain pending; Q037 source alignment is unresolved.
  Results remain adjudication material, not Gate C approval.

Independence (contract section 4) is preserved end to end: retrieval
scores order candidates only and are never read by the support decision.

Usage:
    python rag_evidence_support_corpus_eval.py [--fixture PATH] [--specs PATH]
        [--json] [--ci-notice]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

CODE_DIR = Path(__file__).resolve().parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from rag_retrieval import Document, RetrievalIndex, index_documents  # noqa: E402
from rag_evidence_support import DECISIONS, assess_support, compile_pattern  # noqa: E402

DEFAULT_FIXTURE_PATH = CODE_DIR.parent / "05_TEST" / "EVAL_SET_CORPUS_V4_V3.json"
DEFAULT_SPECS_PATH = CODE_DIR.parent / "05_TEST" / "EVIDENCE_SUPPORT_FACT_SPECS_V3_DRAFT.json"

# Refusal-to-answer family for the FALSE_ABSTENTION category.
# CONFLICTING_EVIDENCE is deliberately NOT here: the stage found evidence
# and reported a conflict, which is a distinct ideal-mismatch
# (IDEAL_MISMATCH_OTHER), not a refusal to answer.
ABSTAIN_FAMILY = ("EXPLICITLY_UNSPECIFIED", "INSUFFICIENT_EVIDENCE")

CATEGORIES = (
    "MATCH",
    "NO_ANSWER_LEAK",
    "FALSE_ABSTENTION",
    "CONTRADICTION_MISSED",
    "IDEAL_MISMATCH_OTHER",
)

RELAXED_PROBE_TOP_K = 10  # fixed top_k for the relaxed-threshold diagnostic probe


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise ValueError(f"FACT_SPECS invalid: {message}")


def validate_fixture(data: Any) -> None:
    _require(isinstance(data, dict), "fixture top level must be an object")
    for key in ("documents", "chunking", "retrieval", "labeled_queries", "no_answer_queries"):
        _require(key in data, f"fixture missing required key: {key}")
    _require(isinstance(data["documents"], list) and data["documents"],
             "fixture.documents must be a non-empty list")
    for doc in data["documents"]:
        _require(isinstance(doc, dict), "each fixture document must be an object")
        for key in ("source_id", "title", "text"):
            _require(isinstance(doc.get(key), str) and doc[key].strip(),
                     f"fixture document missing non-empty {key}")
    chunking = data["chunking"]
    _require(isinstance(chunking, dict), "fixture.chunking must be an object")
    _require(isinstance(chunking.get("max_chars"), int) and chunking["max_chars"] > 0,
             "fixture.chunking.max_chars must be a positive int")
    _require(isinstance(chunking.get("overlap_chars"), int) and chunking["overlap_chars"] >= 0,
             "fixture.chunking.overlap_chars must be a non-negative int")
    retrieval = data["retrieval"]
    _require(isinstance(retrieval, dict), "fixture.retrieval must be an object")
    _require(isinstance(retrieval.get("top_k"), int) and retrieval["top_k"] >= 1,
             "fixture.retrieval.top_k must be a positive int")
    _require(isinstance(retrieval.get("operating_min_score"), (int, float))
             and 0.0 <= retrieval["operating_min_score"] <= 1.0,
             "fixture.retrieval.operating_min_score must be a number in [0, 1]")
    _require(isinstance(data["labeled_queries"], list), "labeled_queries must be a list")
    _require(isinstance(data["no_answer_queries"], list), "no_answer_queries must be a list")


def build_query_map(fixture: dict) -> dict:
    """Map query_id -> {query, kind, expected} for both groups."""
    queries: dict = {}
    for row in fixture["labeled_queries"]:
        expected = row.get("expected")
        if expected is not None and not (isinstance(expected, list)
                                        and all(isinstance(s, str) and s.strip()
                                                for s in expected)):
            raise ValueError("FACT_SPECS invalid: labeled row "
                             f"{row['query_id']} has a malformed expected list")
        queries[row["query_id"]] = {"query": row["query"], "kind": "ANSWERABLE",
                                   "expected": expected}
    for row in fixture["no_answer_queries"]:
        queries[row["query_id"]] = {"query": row["query"], "kind": "NO_ANSWER",
                                   "expected": None}
    return queries


def validate_fact_specs(specs: Any, fixture: dict) -> None:
    """Strict validation of the fact-specs dataset against the fixture."""
    _require(isinstance(specs, dict), "top level must be an object")
    _require(isinstance(specs.get("dataset_id"), str) and specs["dataset_id"].strip(),
             "dataset_id must be a non-empty string")
    _require(isinstance(specs.get("rows"), list) and specs["rows"],
             "rows must be a non-empty list")
    top_adj = specs.get("adjudication_record")
    _require(isinstance(top_adj, dict), "adjudication_record must be an object")
    top_author = top_adj.get("author")
    _require(isinstance(top_author, str) and top_author.strip(),
             "adjudication_record.author must be a non-empty string")
    top_reviewer = top_adj.get("independent_reviewer")
    _require(top_reviewer is None or (isinstance(top_reviewer, str) and top_reviewer.strip()),
             "adjudication_record.independent_reviewer must be null or a non-empty string")
    _require(top_reviewer is None or top_reviewer != top_author,
             "adjudication_record reviewer must be distinct from author")
    _require(top_adj.get("status") in (
        "AUTHORED_PENDING_INDEPENDENT_ADJUDICATION",
        "PARTIALLY_ADJUDICATED_PENDING_FREEZE",
        "INDEPENDENTLY_ADJUDICATED_PENDING_FREEZE",
        "PARTIAL_INDEPENDENT_DISPOSITION_PENDING_XU_FREEZE_AND_SOURCE_ALIGNMENT",
        "ADJUDICATED",
    ), "adjudication_record.status is missing or invalid")
    queries = build_query_map(fixture)
    seen = set()
    kinds_covered = set()
    for row in specs["rows"]:
        _require(isinstance(row, dict), "each row must be an object")
        query_id = row.get("query_id")
        _require(isinstance(query_id, str) and query_id.strip(),
                 "row.query_id must be a non-empty string")
        _require(query_id in queries, f"unknown query_id not present in fixture: {query_id}")
        _require(query_id not in seen, f"duplicate query_id: {query_id}")
        seen.add(query_id)
        _require(row.get("ideal_decision") in DECISIONS,
                 f"row {query_id}: unknown ideal_decision")
        fact = row.get("fact")
        _require(isinstance(fact, dict), f"row {query_id}: fact must be an object")
        _require(isinstance(fact.get("fact_id"), str) and fact["fact_id"].strip(),
                 f"row {query_id}: fact.fact_id must be a non-empty string")
        _require(isinstance(fact.get("query_scope"), str) and fact["query_scope"].strip(),
                 f"row {query_id}: fact.query_scope must be a non-empty string")
        _require(isinstance(fact.get("query_proposition"), str)
                 and fact["query_proposition"].strip(),
                 f"row {query_id}: fact.query_proposition must be a non-empty string")
        _require(fact.get("query_polarity") in ("POSITIVE", "NEGATED"),
                 f"row {query_id}: fact.query_polarity must be POSITIVE or NEGATED")
        for group in ("support_patterns", "absence_patterns", "negation_patterns", "value_patterns"):
            patterns = fact.get(group) or []
            _require(isinstance(patterns, list), f"row {query_id}: fact.{group} must be a list")
            for pattern in patterns:
                compile_pattern(pattern)  # raises ValueError on malformed pattern
            if group == "support_patterns":
                for pattern in patterns:
                    _require(pattern.get("polarity") == "POSITIVE",
                             f"row {query_id}: support pattern.polarity must be POSITIVE")
            if group == "negation_patterns":
                for pattern in patterns:
                    _require(pattern.get("polarity") == "NEGATED",
                             f"row {query_id}: negation pattern.polarity must be NEGATED")
            if group == "value_patterns":
                for pattern in patterns:
                    compiled = compile_pattern(pattern)
                    _require(compiled.groups >= 1,
                             f"row {query_id}: value pattern.regex must define capture group 1")
                    value_scope = pattern.get("value_scope")
                    _require(isinstance(value_scope, str) and value_scope.strip(),
                             f"row {query_id}: value pattern.value_scope must be a non-empty string")
        adjudication = row.get("adjudication")
        _require(isinstance(adjudication, dict),
                 f"row {query_id}: adjudication must be an object")
        author = adjudication.get("author")
        _require(isinstance(author, str) and author.strip(),
                 f"row {query_id}: adjudication.author must be a non-empty string")
        reviewer = adjudication.get("independent_reviewer")
        _require(reviewer is None or (isinstance(reviewer, str) and reviewer.strip()),
                 f"row {query_id}: independent_reviewer must be null or a non-empty string")
        _require(reviewer is None or reviewer != author,
                 f"row {query_id}: independent reviewer must be distinct from author")
        status = adjudication.get("status")
        _require(status in (
            "AUTHORED_PENDING_INDEPENDENT_ADJUDICATION",
            "INDEPENDENTLY_DISPOSITIONED_BY_KA_PENDING_XU_FREEZE",
            "PENDING_SOURCE_ALIGNMENT_DEBT_ES_08",
            "INDEPENDENTLY_ADJUDICATED",
            "RESOLVED_PENDING_XU_FREEZE",
        ), f"row {query_id}: adjudication.status is missing or invalid")
        _require(adjudication.get("initial_label") in DECISIONS,
                 f"row {query_id}: adjudication.initial_label is missing or invalid")
        _require("resolution" in adjudication,
                 f"row {query_id}: adjudication.resolution key is required")
        resolution = adjudication.get("resolution")
        _require(resolution is None or resolution in DECISIONS,
                 f"row {query_id}: adjudication.resolution must be null or a known decision")
        if status in ("INDEPENDENTLY_ADJUDICATED", "RESOLVED_PENDING_XU_FREEZE",
                      "INDEPENDENTLY_DISPOSITIONED_BY_KA_PENDING_XU_FREEZE"):
            _require(reviewer is not None,
                     f"row {query_id}: reviewer required for independent disposition")
        if status in ("INDEPENDENTLY_ADJUDICATED", "RESOLVED_PENDING_XU_FREEZE",
                      "INDEPENDENTLY_DISPOSITIONED_BY_KA_PENDING_XU_FREEZE"):
            _require(resolution in DECISIONS,
                     f"row {query_id}: resolution required for independent disposition")
        _require(isinstance(row.get("rationale"), str) and row["rationale"].strip(),
                 f"row {query_id}: rationale must be a non-empty string")
        kinds_covered.add(queries[query_id]["kind"])
    _require("ANSWERABLE" in kinds_covered, "coverage gap: no ANSWERABLE row in specs")
    _require("NO_ANSWER" in kinds_covered, "coverage gap: no NO_ANSWER row in specs")


def categorize(fixture_kind: str, ideal: str, actual: str) -> str:
    """Classify one evaluation row (report-only diagnostic taxonomy)."""
    if actual == ideal:
        return "MATCH"
    if fixture_kind == "NO_ANSWER":
        # The strict no-answer leak: an affirmative SUPPORTED answer on a
        # query the adjudicated labels hold to have no answer.
        return "NO_ANSWER_LEAK" if actual == "SUPPORTED" else "IDEAL_MISMATCH_OTHER"
    # ANSWERABLE rows.
    if ideal == "CONTRADICTED":
        return "CONTRADICTION_MISSED"
    if actual in ABSTAIN_FAMILY:
        return "FALSE_ABSTENTION"
    # Remaining mismatches (e.g. SUPPORTED ideal with CONFLICTING_EVIDENCE
    # actual) are distinct evidence-quality failures, not abstentions.
    return "IDEAL_MISMATCH_OTHER"


def run_corpus_eval(fixture: dict, specs: dict) -> dict:
    """Run retrieval + evidence-support for every spec'd query."""
    documents = [
        Document(source_id=doc["source_id"], title=doc["title"], text=doc["text"])
        for doc in fixture["documents"]
    ]
    chunking = fixture["chunking"]
    chunks = index_documents(
        documents,
        max_chars=chunking["max_chars"],
        overlap_chars=chunking["overlap_chars"],
    )
    index = RetrievalIndex(chunks)
    retrieval_config = fixture["retrieval"]
    top_k = retrieval_config["top_k"]
    min_score = retrieval_config["operating_min_score"]
    queries = build_query_map(fixture)

    results = []
    for row in specs["rows"]:
        query_id = row["query_id"]
        meta = queries[query_id]
        found = index.search(meta["query"], top_k=top_k, min_score=min_score)
        candidates = [
            {
                "source_id": r.source_id,
                "chunk_id": r.chunk_id,
                "start_line": r.start_line,
                "end_line": r.end_line,
                "text": r.text,
                "score": r.score,  # interface-compat only; never read by assess_support
            }
            for r in found
        ]
        decision = assess_support(meta["query"], candidates, row["fact"])
        cited_sources = [c["source_id"] for c in decision.citations]
        expected = meta.get("expected")
        citation_aligned = None
        expected_in_top_k = None
        relaxed_probe = None
        if meta["kind"] == "ANSWERABLE" and expected:
            expected_in_top_k = any(c["source_id"] in expected for c in candidates)
            citation_aligned = (any(s in expected for s in cited_sources)
                                if cited_sources else None)
            if not expected_in_top_k:
                # Relaxed probe: how far below the operating threshold does
                # the expected-source span sit? (report-only diagnostic)
                relaxed_hits = index.search(meta["query"],
                                            top_k=RELAXED_PROBE_TOP_K,
                                            min_score=0.0)
                best = max((r.score for r in relaxed_hits
                            if r.source_id in expected), default=None)
                relaxed_probe = {
                    "expected_in_top10_relaxed": best is not None,
                    "expected_best_relaxed_score": best,
                }
        results.append({
            "query_id": query_id,
            "kind": meta["kind"],
            "query": meta["query"],
            "retrieval_count": len(candidates),
            "retrieved": [
                {"source_id": c["source_id"], "chunk_id": c["chunk_id"], "score": c["score"]}
                for c in candidates
            ],
            "decision": decision.decision,
            "reason_code": decision.reason_code,
            "citations": [dict(c) for c in decision.citations],
            "cited_sources": cited_sources,
            "expected_sources": expected,
            "citation_aligned": citation_aligned,
            "expected_in_top_k": expected_in_top_k,
            "relaxed_probe": relaxed_probe,
            "ideal_decision": row["ideal_decision"],
            "category": categorize(meta["kind"], row["ideal_decision"], decision.decision),
        })

    summary = {
        "n_specs": len(results),
        "n_match": sum(1 for r in results if r["category"] == "MATCH"),
        "n_no_answer_leak": sum(1 for r in results if r["category"] == "NO_ANSWER_LEAK"),
        "n_false_abstention": sum(1 for r in results if r["category"] == "FALSE_ABSTENTION"),
        "n_contradiction_missed": sum(1 for r in results if r["category"] == "CONTRADICTION_MISSED"),
        "n_ideal_mismatch_other": sum(1 for r in results if r["category"] == "IDEAL_MISMATCH_OTHER"),
        "n_citation_misaligned": sum(1 for r in results if r["citation_aligned"] is False),
        "n_expected_source_missed": sum(1 for r in results if r["expected_in_top_k"] is False),
    }
    return {"dataset_id": specs.get("dataset_id"), "report_only": True,
            "adjudication_status": "AUTHORED_PENDING_INDEPENDENT_ADJUDICATION",
            "results": results, "summary": summary}


def _notice(message: str) -> None:
    # GitHub Actions workflow command: surfaces as a check annotation,
    # readable via the checks API without log-download permissions.
    print(f"::notice::{message}")


def print_report(report: dict, as_json: bool, ci_notice: bool) -> None:
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("query_id kind       ideal                  actual                 reason                 category")
        for r in report["results"]:
            print(f"{r['query_id']:<8} {r['kind']:<10} {r['ideal_decision']:<22} "
                  f"{r['decision']:<22} {r['reason_code']:<22} {r['category']}")
        print()
        s = report["summary"]
        print(f"specs={s['n_specs']} match={s['n_match']} "
              f"no_answer_leak={s['n_no_answer_leak']} "
              f"false_abstention={s['n_false_abstention']} "
              f"contradiction_missed={s['n_contradiction_missed']} "
              f"mismatch_other={s['n_ideal_mismatch_other']} "
              f"citation_misaligned={s['n_citation_misaligned']} "
              f"expected_source_missed={s['n_expected_source_missed']}")
        print("REPORT-ONLY diagnostic (Gate C preparatory); exit status unaffected.")
    if ci_notice:
        s = report["summary"]
        _notice(f"work103 evidence-support corpus eval: "
                f"specs={s['n_specs']} match={s['n_match']} "
                f"no_answer_leak={s['n_no_answer_leak']} "
                f"false_abstention={s['n_false_abstention']} "
                f"contradiction_missed={s['n_contradiction_missed']} "
                f"mismatch_other={s['n_ideal_mismatch_other']} "
                f"citation_misaligned={s['n_citation_misaligned']} "
                f"expected_source_missed={s['n_expected_source_missed']} "
                f"status={report['adjudication_status']}")
        # GitHub caps check-run annotations (~10 notices), so only the
        # diagnostically interesting rows are annotated; MATCH rows are
        # visible in the step log and the full report remains available
        # via --json.
        for r in report["results"]:
            if r["category"] == "MATCH" and r["citation_aligned"] is not False:
                continue
            top = (f"{r['retrieved'][0]['source_id']}@{r['retrieved'][0]['score']}"
                   if r["retrieved"] else "none")
            probe = r.get("relaxed_probe")
            probe_txt = (f" relaxed_best={probe['expected_best_relaxed_score']}"
                         if probe and probe["expected_best_relaxed_score"] is not None else "")
            _notice(f"qid={r['query_id']} kind={r['kind']} ideal={r['ideal_decision']} "
                    f"actual={r['decision']} reason={r['reason_code']} "
                    f"category={r['category']} cited={','.join(r['cited_sources']) or 'none'} "
                    f"expected={','.join(r['expected_sources'] or []) or 'none'} "
                    f"aligned={r['citation_aligned']} top1={top}{probe_txt}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE_PATH)
    parser.add_argument("--specs", type=Path, default=DEFAULT_SPECS_PATH)
    parser.add_argument("--json", action="store_true", help="print JSON report only")
    parser.add_argument("--ci-notice", action="store_true",
                        help="emit GitHub Actions ::notice:: annotations per row")
    args = parser.parse_args()

    try:
        with args.fixture.open(encoding="utf-8") as handle:
            fixture = json.load(handle)
        validate_fixture(fixture)
        with args.specs.open(encoding="utf-8") as handle:
            specs = json.load(handle)
        validate_fact_specs(specs, fixture)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"VALIDATION ERROR: {exc}", file=sys.stderr)
        return 1

    report = run_corpus_eval(fixture, specs)
    print_report(report, as_json=args.json, ci_notice=args.ci_notice)
    return 0  # report-only: never fail CI on evaluation outcomes


if __name__ == "__main__":
    raise SystemExit(main())
