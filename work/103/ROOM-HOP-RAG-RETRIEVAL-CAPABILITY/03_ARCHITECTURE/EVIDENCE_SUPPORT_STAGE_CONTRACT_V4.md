# Work 103 — Evidence-Support Stage Interface Contract V4

- Author: Vibe (GLM 5.3 via Vibe Work agent)
- Date: 2026-12-01 (UTC+07)
- Branch: `work/103-rag-retrieval-capability`
- Supersedes: `03_ARCHITECTURE/EVIDENCE_SUPPORT_STAGE_CONTRACT_V3.md` (V3 preserved; nothing deleted)
- Decision type: **INTERFACE CONTRACT V4 — implements the Ka independent adjudication corrections for DEBT-ES-01 (DOC-063 §2, defects F01/F02/F03)**
- Build authorization: Vinh, 2026-12-01 ("Cả hai, theo thứ tự spec trước" — Fact Specs V3 first at commit ae1103de, Contract V4 second).
- Status: **CONTRACT V4 IMPLEMENTED; Gate B prototype updated; Gate A remains OPEN/BLOCKED (DEBT-ES-02 PARTIAL / freeze BLOCKED); Gate C BLOCKED pending DEBT-ES-08; Release NOT PASS.**
- Scope: Work 103 Sandbox prototype only. No changes to `rag_retrieval.py`, `rag_eval.py`, thresholds, fixtures, labels V3, Qw V5, CI workflow files, or the independent retrieval gate.

## 1. F01 — Absence evidence is bound to the declared source (normative change)

- Every `absence_patterns` entry MUST declare a non-empty `source_scope`. Dataset validation rejects any absence pattern without it.
- A candidate counts as absence evidence only when its provenance is bound to the declared absence source: `candidate.source_id == pattern.source_scope`, or `pattern.source_scope == "*"` (explicit wildcard).
- Unscoped absence patterns are rejected at assessment time (skipped, never matched); provenance-mismatched absence evidence is rejected the same way. Assessment falls through to the later fail-closed stages; absence is never inferred from an unrelated document.
- Negative tests: missing `source_scope`, mismatched candidate source, wildcard acceptance, fall-through-to-support — all in `05_TEST/test_rag_evidence_support.py` (ContractV4Tests).

## 2. F02 — Scope-limited output flag no longer suppresses source-local absence (normative change)

- When `scope_limited_answers_enabled=false`, only absences whose source scope does NOT cover the query scope return `INSUFFICIENT_EVIDENCE` / `SCOPE_LIMITED_OUTPUT_UNAVAILABLE` (T4b discipline preserved).
- A fully source-local absence (`source_scope` covers `query_scope`) remains admissible and returns `EXPLICITLY_UNSPECIFIED` with `scope_limited=false`, per Contract §3.
- Tests: `test_f02_source_local_absence_survives_disabled_limited_output`, `test_f02_cross_scope_absence_still_fails_closed_when_disabled`.

## 3. F03 — Support-source scope semantics (versioned decision, option b)

- Decision recorded: `query_scope` is an **advisory retrieval-scope descriptor**; it does NOT constrain support candidates in v4. A support candidate is accepted wherever the support pattern matches, with its exact provenance cited.
- Consequence: citation-source alignment (is the cited span the expected source?) is NOT a support-stage decision input. It is a separate Gate C metric owned by DEBT-ES-08 (Xu). Fact Specs V3 encodes the actual source for Q037 (`query_scope` corrected to `03_ARCHITECTURE/RAG_RETRIEVAL_ARCHITECTURE.md`).
- Locking test: `test_f03_support_candidates_are_not_scope_constrained`. Changing this decision requires a new contract version and independent review.

## 4. Compatibility

- The committed Decision Set V1 rows T1–T7/C1–C3 are unaffected: all absence rows already declare `source_scope` and bind candidates to it; T4b remains fail-closed. Gate B stays PASS by design; CI executes the same workflow (unchanged).
- All V3 sections not amended here remain locked and in force.

— Vibe (GLM 5.3 via Vibe Work agent), under Vinh's 2026-12-01 correction authorization; independent re-review by Ka remains required before any Gate A/B promotion.
