# Work 103 — Evidence-Support Stage Interface Contract V4 (DRAFT)

- Document ID: DOC-064
- Author: Vibe (GLM 5.3 via Vibe Work agent), under Vinh's Git-only build authorization (Work 103)
- Date: 2026-12-08 (UTC+07:00)
- Status: **DRAFT — PENDING INDEPENDENT REVIEW AND APPROVAL. Vibe does not self-approve contracts, does not open Gate A/C, does not merge.**
- Basis:
  - Contract V3 (frozen): `03_ARCHITECTURE/EVIDENCE_SUPPORT_STAGE_CONTRACT_V3.md`, git blob `4c19b678e9ff37062081c0420c9de96f2852adfd`, SHA-256 (UTF-8, per DOC-063) `d0397e435bd166fc64a400eb838ad12b30f6694f468faff66d8b8bcaae14f826`
  - DOC-063 — Ka independent adjudication DEBT-ES-01/02/07 (findings F01, F02, F03; Fact Specs V2 row findings)
  - DOC-062 §2 — T2 comparison discipline (Q004/Q008 documented absence; Q044 contract probe; Q037/Q045 duplicate-content citation; Q040 retrieval miss; Q015/Q023 negative-form)
  - Frozen source: `04_CODE/rag_evidence_support.py` (Gate B prototype) and `05_TEST/` suites at branch head before this draft
- Scope of this draft: corrects Contract V3 sections 2 and 3 only. V3 is preserved unchanged; nothing is deleted. Upon approval, V4 supersedes V3 §2/§3; every other V3 section remains in force.

## 1. F01 — Absence evidence must be bound to the candidate's actual source (normative)

Defect (DOC-063 §2 F01): V3 §3 defined absence by source scope, but the stage checked `pattern.source_scope` against `fact.query_scope` without verifying that the matching candidate's `source_id` is that source; the validator did not require a non-empty `source_scope`.

V4 rules (locked upon approval):

1. Every `absence_patterns` entry MUST declare a non-empty string `source_scope`. Dataset validation rejects violations.
2. A candidate span is admissible absence evidence for a pattern iff `scope_covers(pattern.source_scope, candidate.source_id)` (equal, or `source_scope == "*"`) AND the span text matches the pattern regex.
3. A span from any other source NEVER proves absence in the declared source, even if the regex matches. Such spans are skipped, not cited, and not reported as absence.
4. An absence pattern without a valid `source_scope` is inadmissible at runtime (the stage fails closed to `NO_ADEQUATE_SUPPORT` for that pattern) and invalid at dataset level.

## 2. F02 — Scope-limited flag must not disable covered source-local absence (normative)

Defect (DOC-063 §2 F02): with `scope_limited_answers_enabled=false`, V3 code returned `INSUFFICIENT_EVIDENCE` for every matched absence pattern, including fully source-local absences that V3 §3 explicitly permits.

V4 rules (locked upon approval):

1. Compute `limited = not scope_covers(pattern.source_scope, fact.query_scope)` for each admissible absence match (F01 binding applies first).
2. If `limited` is true: the flag decides — enabled → `EXPLICITLY_UNSPECIFIED`, `scope_limited=true`, reason `ABSENCE_SCOPE_EXCEEDS_QUERY`; disabled → `INSUFFICIENT_EVIDENCE`, reason `SCOPE_LIMITED_OUTPUT_UNAVAILABLE` (T4b fail-closed preserved).
3. If `limited` is false (covered, source-local absence): return `EXPLICITLY_UNSPECIFIED`, `scope_limited=false`, reason `ABSENCE_SCOPE_COVERED`, regardless of the flag. T1 behaviour unchanged.

## 3. F03 — Support-source scope semantics: versioned decision (normative)

Defect (DOC-063 §2 F03): V3 support patterns declare no source scope and `query_scope` does not constrain support candidates (observable in Fact Specs V2/Q037). DOC-063 requires an explicit rule.

**V4 decision: `query_scope` does NOT filter support candidates.** Rationale: `query_scope` names the information need's scope (a source id such as `00_CORPUS/architecture.md`, or a corpus-level scope such as `corpus`); enforcing it as a candidate filter would require implicit scope hierarchies (e.g. treating `corpus` as "any source"), which V3 §3 forbids, and would break declared semantics of existing gate-counted rows without adjudication. Instead:

1. `support_patterns` MAY declare an optional non-empty `source_scope`. When declared, a support candidate is admissible iff `scope_covers(pattern.source_scope, candidate.source_id)`; candidates from other sources are skipped (same binding rule as absence, F01 rule 2).
2. When not declared, support matching behaviour is unchanged from V3 (no candidate filter). This is the documented semantics of `query_scope`: it is metadata of the information need, not a runtime filter.
3. Expected-source/citation alignment for corpus-aligned evaluation (the Q037/Q045 duplicate-content cases) is a Gate C concern under DEBT-ES-08: Gate C MUST require `expected_source == cited source` (or an explicitly adjudicated alias mapping) before any corpus-aligned PASS. This draft does not open Gate C.
4. Negation patterns are unchanged by F01–F03. Value-pattern extraction is amended separately by F06 in §6C.

## 4. T2 comparison scenarios — disposition recorded (no dataset change)

Per DOC-062 §2 and the T2 discipline ("absence of retrieval is never evidence of absence"), the stage-side consumption rules for the eight comparison queries:

| Query | Consumption rule under V4 |
|---|---|
| Q004 | `EXPLICITLY_UNSPECIFIED` only when the network.md chunk containing the explicit RX-threshold absence statement is actually retrieved (F01 binding enforces the source) |
| Q008 | Same rule on sales.md; never inferred from other sales chunks; T4a/T4b govern the scope-limited variants |
| Q015 | Negative-form row — belongs in `negation_patterns` (DOC-063 §4); dataset correction deferred to a versioned Fact Specs V3, NOT edited in V2 |
| Q023 | Negative-form row (stack-trace exposure) — same treatment as Q015 |
| Q037 | Support text lives in `03_ARCHITECTURE/RAG_RETRIEVAL_ARCHITECTURE.md`, not the named fixture — resolved by F03 rule 3 (Gate C / DEBT-ES-08) and a versioned dataset correction |
| Q040 | Retrieval-side miss (rank-1 span rejected by threshold; DEBT-ES-06). The stage correctly returns `INSUFFICIENT_EVIDENCE` when no candidate survives retrieval; no stage-side change |
| Q044 | Contract probe: the corpus does not explicitly state that a default minimum score is unspecified → `INSUFFICIENT_EVIDENCE`; asserting `EXPLICITLY_UNSPECIFIED` requires an explicit absence statement in a retrieved bound chunk |
| Q045 | Duplicate-content citation family with Q037 — Gate C / DEBT-ES-08 alignment; no stage-side change |

Vibe does not mutate `EVIDENCE_SUPPORT_DECISION_SET_V1.json` or `EVIDENCE_SUPPORT_FACT_SPECS_V2.json` in this draft. Versioned dataset corrections (Fact Specs V3, row-level B5 records) remain with the independent adjudication flow (Ka) and Xu's corpus/freeze attestation.

## 5. Findings mapping — authoritative task-pack alignment

The authoritative Work Package V4 repair task pack in the Work 103 Sandbox explicitly defines all six findings. Sandbox is used only as instruction/reference; implementation artifacts remain Git-only.

- F01 — mandatory non-empty absence `source_scope`; runtime fail-closed.
- F02 — bind absence candidate `source_id` to declared `source_scope`.
- F03 — correct scope-limited feature-flag semantics; preserve covered source-local absence.
- F04 — explicit base `query_proposition` and `query_polarity`; every support/negation pattern carries its base-proposition polarity. Q015/Q020/Q023 remain positive-query / negative-source contradictions; Q050 is a negative query supported by a negative source.
- F05 — validate top-level and row-level adjudication status, author/reviewer distinction, initial label and resolution. Pending rows remain explicitly pending; no reviewer is fabricated.
- F06 — value patterns require capture group 1 and a non-empty typed `value_scope`; no whole-match fallback.

Q037/Q045 expected-source/citation alignment remains a separate Gate C concern under DEBT-ES-08; it is not F05. Q009/Q015/Q020/Q023 independent row dispositions are recorded in Fact Specs V3 DRAFT from Ka DOC-063 §4. The task-pack alignment guides implementation but does not itself constitute independent review, Xu freeze approval, or Vinh acceptance.

## 6. Implementation and test evidence (build-level, not approval)

- `04_CODE/rag_evidence_support.py` implements F01–F06 draft rules: source binding, scope flag semantics, explicit proposition/polarity, adjudication validation, and value-pattern extraction.
- `05_TEST/test_rag_evidence_support.py` covers F01–F06, including explicit positive/negative proposition polarity, self-review rejection, adjudication status/field completeness, and F06 capture/value-scope validation. `EVIDENCE_SUPPORT_DECISION_SET_V2_DRAFT.json` is the new versioned runner input; V1 remains immutable. `EVIDENCE_SUPPORT_FACT_SPECS_V3_DRAFT.json` carries proposition polarity and row-level adjudication fields; Fact Specs V2 remains immutable.
- Auto E2E run #146 / `48111081917` on exact commit `750cfd0de441e773a7055e582e1d707a943b5eaf`: 6 Python modules compiled; 147 tests PASS; Gate B V2 DRAFT runner and Fact Specs V3 report-only corpus pipeline completed. Optional query-constraint guard experiment (not default-enabled) improved no-answer accuracy 0.8667→1.000 and reduced near-miss leaks 2→0 without changing hit@5/recall/MRR or threshold. DOC-067/DOC-068 and DOC-057 hold raw artifact digests. Qw independent reproduction and Ka review remain pending.


## 6A. F04 — Query proposition and polarity must be explicit (normative DRAFT)

Every fact used by the evidence-support stage MUST declare:
1. `query_proposition`: a non-empty string describing the affirmative/base proposition being evaluated.
2. `query_polarity`: exactly `POSITIVE` or `NEGATED`, describing whether the query asks for the base proposition or its negation.

Every `support_patterns` entry MUST declare `polarity: POSITIVE`; every `negation_patterns` entry MUST declare `polarity: NEGATED`. Pattern polarity is relative to the base proposition, not inferred from the query wording or regex match.

For a matched evidence pattern:
- If pattern polarity equals query polarity, the evidence supports the query proposition and the decision is `SUPPORTED`.
- If pattern polarity differs from query polarity, the evidence contradicts the query proposition and the decision is `CONTRADICTED`.
- Missing/invalid proposition, query polarity, or pattern polarity is a validation error; runtime must fail closed rather than infer polarity from topical text.

Examples:
- Positive query: “MCP can access storage directly”; source says “MCP does not access storage directly” → `CONTRADICTED`.
- Negative query: “MCP cannot access storage directly”; source says “MCP does not access storage directly” → `SUPPORTED`.
- Q050 asks whether policy prohibits storing/returning admin passwords; its base proposition is “RAG may store or return administrator passwords” with query polarity `NEGATED`. The source prohibition is therefore supporting evidence, not a contradiction.

Absence and value-pattern handling remain governed by their separate clauses. This clause does not permit semantic labels to be inferred from lexical retrieval score.

## 6B. F05 — Adjudication records must be complete and non-self-reviewed (normative DRAFT)

The decision-set and Fact Specs validators MUST validate both the top-level adjudication record and every row-level adjudication record.

Top-level:
1. `adjudication_record.author` MUST be a non-empty string.
2. `adjudication_record.status` MUST be a recognized status; arbitrary strings such as `PASS` are invalid.
3. `independent_reviewer` may be null only while the dataset is explicitly pending or partially adjudicated. If non-null, it MUST be a non-empty identity distinct from the author.
4. A fully adjudicated top-level status requires an independent reviewer. A partial/pending status must not be presented as final approval.

Per row:
1. `author`, `status`, `initial_label`, and the `resolution` key MUST be present; `initial_label` and non-null `resolution` MUST be valid decision enums.
2. If an independent reviewer is supplied, the identity MUST be non-empty and distinct from the row author.
3. A row marked independently adjudicated/dispositioned MUST have a non-null independent reviewer and a valid non-null resolution.
4. A pending row may have null reviewer and null resolution, but MUST carry an explicit pending status. Such a row remains pending and cannot be represented as independently approved.
5. Missing fields, invalid status, self-review, or an adjudicated row without reviewer/resolution MUST be rejected.

This permits the current Work 103 datasets to remain explicitly pending where no independent review has occurred; it does not fabricate a reviewer, freeze labels, or open Gate A/C.

## 6C. F06 — Value-pattern extraction must be explicit and typed (normative DRAFT)

Finding basis: the independent repair task pack records that the prior implementation falls back to the entire regex match when a value pattern has no capture group, and does not fully validate `value_scope`. Whole-match fallback can turn labels or surrounding prose into values and produce false conflicts.

V4 draft correction:
1. Every `value_patterns` entry MUST define capture group 1. A pattern without at least one capturing group is invalid at dataset-validation time and raises a fail-closed validation error at runtime.
2. Every `value_patterns` entry MUST define a non-empty string `value_scope`; implicit `default`, null, blank, numeric, or other untyped values are invalid.
3. Value extraction MUST use capture group 1 only. The engine MUST NOT fall back to `match.group(0)`.
4. If capture group 1 does not participate or contains only whitespace in a particular match, that match contributes no extracted value; it is never replaced with the full match.
5. Regression tests cover missing capture group, missing/blank/non-string `value_scope`, and runtime rejection of whole-match fallback.

This section is a DRAFT correction for independent review. It does not approve Contract V4 or any gate.

## 7. Unchanged (non-goals)

No changes to the baseline BM25-lite implementation in `rag_retrieval.py`, frozen fixtures, blind-label sets/Qw V5, thresholds, metric floors, corpus freeze, or the independent corpus-aligned Gate C result (FAIL 0.300 vs 0.800 preserved unchanged). `rag_eval.py` adds only an opt-in `--constraint-guard` experiment; without the flag, baseline behavior is unchanged. Added versioned Decision Set V2 DRAFT and Fact Specs V3 DRAFT; V1/V2 historical datasets remain unchanged. CI automation was added and verified. No Gate A/B/C/D status change, no live E2E claim, no release claim, no merge.

— Original draft: Vibe (GLM 5.3 via Vibe Work agent). F04–F06 amendments and Auto E2E traceability: Vi | CODER. DRAFT for independent review by Ka and adjudication/freeze by Xu; Vinh holds final approval.
