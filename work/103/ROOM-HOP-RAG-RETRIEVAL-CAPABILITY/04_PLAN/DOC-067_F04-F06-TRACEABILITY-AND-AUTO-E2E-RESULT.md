# Work 103 — F04–F06 Traceability and Auto E2E Result

- Document ID: DOC-067
- Date: 2026-12-08 (UTC+07)
- Owner: Vi | CODER / BUILD OWNER
- Branch: `work/103-contract-v4-f0106`
- Exact tested commit: `85a67ac184248d7b4e769ff90064e2a478f23684`
- Workflow: `work103-auto-e2e.yml`, run #88 / `48107282056`
- Status: **BUILD-LEVEL AUTO E2E PASS; CONTRACT DRAFT / INDEPENDENT REVIEW PENDING; NOT RELEASE APPROVED**

## 1. Finding-to-code-to-test traceability

| Finding | Normative rule | Implementation | Regression evidence |
|---|---|---|---|
| F01 | Absence patterns require non-empty source_scope; a candidate from another source cannot prove absence | `04_CODE/rag_evidence_support.py` runtime binding + `validate_decision_set` | `test_f01_absence_from_mismatched_source_is_rejected`, `test_f01_absence_from_bound_source_is_admissible`, wildcard, missing-scope runtime/validator tests |
| F02 | Covered source-local absence remains admissible with flag off; out-of-query-scope absence remains fail-closed | `assess_support(...scope_limited_answers_enabled=...)` | `test_f02_source_local_absence_survives_disabled_flag`, `test_f02_exceeding_scope_absence_still_fails_closed_when_disabled` |
| F03 | support source_scope is optional; if declared, candidate source must match; query_scope is not a general support-candidate filter | support pattern source binding + validator type check | mismatched/bound/unbound support tests and declared-type rejection |
| F04 | Every fact declares base query_proposition and query_polarity; support patterns are POSITIVE and negation patterns NEGATED relative to base proposition; match supports iff pattern polarity equals query polarity | `assess_support`, `validate_decision_set`, `validate_fact_specs` | positive/negative query tests; polarity mismatch and missing metadata rejection; Fact Specs Q050 NEGATED-query regression |
| F05 | Top-level and row-level adjudication status, author/reviewer distinction, initial_label and resolution required; independently dispositioned rows require independent reviewer and resolution; pending rows remain pending | decision-set and Fact Specs validators | self-review, missing status/initial_label/resolution, adjudicated-without-reviewer and invalid top-level status tests |
| F06 | value_patterns require capture group 1 and non-empty string value_scope; whole-match fallback is forbidden | runtime extraction + both dataset validators | missing capture group, blank/non-string scope and runtime no-fallback tests |

## 2. Versioned datasets

- Gate B runner input: `05_TEST/EVIDENCE_SUPPORT_DECISION_SET_V2_DRAFT.json` (13 rows). V1 remains immutable; V2 adds explicit base proposition/polarity and adjudication invariants. The default runner now uses V2 DRAFT.
- Corpus fact specs: `05_TEST/EVIDENCE_SUPPORT_FACT_SPECS_V3_DRAFT.json` (50 rows). V2 remains immutable. V3 adds proposition/polarity, pattern polarity, and row-level initial_label/resolution/status. Q009/Q015/Q020/Q023 carry Ka dispositions; Q037 remains pending DEBT-ES-08 source alignment; unreviewed rows remain explicitly pending.
- Frozen fixture and blind-label set are unchanged. No thresholds or metric floors were changed.

## 3. Auto E2E run #88

GitHub Actions run #88 / ID `48107282056` completed SUCCESS on exact commit `85a67ac184248d7b4e769ff90064e2a478f23684`.

- Compile: 5 Python modules PASS.
- Unit/regression: 136 tests PASS.
- Gate B decision-set runner: completed successfully; 11 counted rows PASS; Q008-PENDING and Q037-PENDING remain pending.
- Corpus retrieval → evidence-support pipeline: completed successfully in report-only mode.
- Corpus result: 49/50 rows MATCH; no-answer leaks 0; false abstentions 0; contradiction missed 1; citation misaligned 2; expected source missed 2.
  - Q040 remains CONTRADICTION_MISSED / INSUFFICIENT_EVIDENCE at operating threshold; expected source's relaxed score is below the frozen operating point. Ideal label and threshold were not changed.
  - Q037 and Q045 cite `03_ARCHITECTURE/RAG_RETRIEVAL_ARCHITECTURE.md` while fixture expects `00_CORPUS/architecture.md`; DEBT-ES-08 remains open. No alias or expected-source relabeling was silently approved.
- Separate frozen `rag_eval.py` benchmark: PASS at min_score 0.35; hit@5=1.000, precision@5=0.817, recall@5=0.980, MRR=1.000, no-answer accuracy=0.867, answered rate=1.000, average latency=0.021 ms. Two near-miss leaks remain (ONT optical signal khu C; Hanoi Q4 revenue).
- Report status correctly preserves `PARTIALLY_ADJUDICATED_PENDING_FREEZE`; the report remains report-only and does not freeze or approve labels.

Artifacts:
- Offline artifact ID `16189460561`; SHA-256 `fb090aa12a65c00485400f35b5a95cb1b5bf4b8359f7d5a9e2783dffbd7f422b`.
- Retrieval diagnostic artifact ID `16189475876`; SHA-256 `9f9540551bc5f41a054ebc560f121768df2be88c7dd1e8a8d7028f80883a5418`.

## 4. Acceptance boundaries

This result proves the versioned offline contract and fixture pipeline executes on the exact commit. It does NOT prove:
- independent Gate A corpus freeze/blind adjudication;
- Gate C corpus-aligned source/citation PASS (DEBT-ES-08 remains OPEN);
- new Runtime MCP → Core :8000 execution path;
- production deployment or release readiness.

PR #89 remains Draft and unmerged. Ka independent review, Qw independent reproduction, Xu adjudication/freeze attestation, and Vinh final acceptance remain outstanding.

— Vi | CODER / BUILD OWNER


## 5. Work 28 runtime boundary reconciliation

Vi read the current Work 28 manifest and Architecture Decision V2 on branch `work/28-mcp-tooling-platform`. Work 28 explicitly quarantines the historical MCP :8020 listener and prohibits all probes, tests, restarts, activation, mutation or traffic. Runtime MCP must be a clean, separately deployed service with a new process/service identity and explicit migration evidence. MCP :8030 remains Build/Verification only.

Accordingly:
- Work 103 does not treat historical :8020 as a live integration target.
- The future RAG tool interface must use a newly deployed and identity-verified Runtime MCP target (address TBD) with Core :8000 as the sole authorization/application authority.
- Read-only retrieval must use a Core-owned retrieval service/adapter and approved source registry; it must not access Workspace/DB directly.
- Execution Host :8031 is an execution boundary, not assumed to be part of read-only RAG retrieval.
- Live integration remains NOT RUN / BLOCKED until Work 28 supplies verified Runtime MCP identity, approved endpoint and Core contract, with explicit authorization.


## 6. Latest exact-head verification — Auto E2E run #119

- Tested commit: `4c28dd3397520f565b8d10553484a7d7f23a9452`.
- GitHub Actions run #119 / ID `48109107460`: COMPLETED / SUCCESS.
- 5 Python modules compiled; 137 unittest tests passed.
- Gate B Decision Set V2 DRAFT replay and Fact Specs V3 report-only corpus pipeline completed.
- Corpus summary unchanged: `PARTIALLY_ADJUDICATED_PENDING_FREEZE`; 49/50 MATCH; no-answer leaks 0; false abstentions 0; Q040 contradiction missed; Q037/Q045 citation misaligned; 2 expected-source misses.
- Frozen retrieval benchmark: PASS at min_score 0.35; hit@5 1.000, precision@5 0.817, recall@5 0.980, MRR 1.000, no-answer accuracy 0.867, answered rate 1.000, latency 0.022 ms. Near-miss leaks remain: ONT khu C optical signal and Hanoi Q4 revenue.
- Runtime integration job completed SUCCESS as a boundary/status job only. Its summary explicitly says NOT RUN / BLOCKED, no new Runtime MCP endpoint/identity/authorization is supplied, historical MCP :8020 is quarantined and DO NOT USE, and MCP :8030 is Build/Verification only. No live endpoint was contacted.
- Offline artifact ID `16190370926`, SHA-256 `7ee707d118c89e7d6a7a0a26f32203a9310588420710f764baa6920f00567da5`.
- Retrieval diagnostic artifact ID `16190825592`, SHA-256 `86022aa9badc882a7228a5b25b92e94a9b20cb5b7ae26f3a71e9b67f66b9f7fe`.
- The workflow's post-job checkout cleanup still emits a non-blocking repository warning: `fatal: No url found for submodule path 'room-meeting-ai' in .gitmodules`. Overall run conclusion remains SUCCESS; no unrelated repository submodule edit was made.

This run verifies the F05 hardening added after run #88. It does not change the release/acceptance boundary in §4.


## 7. Current PR-head verification — Auto E2E run #126

- Exact tested branch head: `f9f47b4fedb45a04d3989441579163d3b58b0456`.
- GitHub Actions run #126 / ID `48109466289`: COMPLETED / SUCCESS.
- 5 Python modules compiled; 137 unit/regression tests passed.
- Gate B Decision Set V2 DRAFT replay and Fact Specs V3 report-only corpus pipeline completed.
- Corpus summary: `PARTIALLY_ADJUDICATED_PENDING_FREEZE`; 49/50 MATCH; no-answer leaks 0; false abstentions 0; Q040 contradiction missed; Q037/Q045 citation misaligned; expected source misses 2.
- Frozen retrieval benchmark remains PASS at min_score 0.35: hit@5 1.000, precision@5 0.817, recall@5 0.980, MRR 1.000, no-answer accuracy 0.867, answered rate 1.000, latency 0.022 ms; two near-miss leaks remain.
- Runtime integration job explicitly reports NOT RUN / BLOCKED. Historical MCP :8020 is quarantined and DO NOT USE; MCP :8030 is Build/Verification only. No live endpoint was contacted.
- Offline artifact ID `16188758426`, SHA-256 `ece9e14919f04c583ae67c39a5d15056af02c773aa4301f8bcded3ceeeba7951`.
- Retrieval artifact ID `16191035394`, SHA-256 `86e4411c87dd38b4c6d3c291484b86bac7227e30c5e9f7bf3bc5045f737e1648`.


## 8. Latest workflow-definition verification — Auto E2E run #134

- Exact tested commit: `032c9217619ceb6784e3177dc5ce9c3076907a55`.
- GitHub Actions run #134 / ID `48109940930`: COMPLETED / SUCCESS.
- 5 Python modules compiled; 137 unit/regression tests passed.
- Gate B V2 DRAFT replay and Fact Specs V3 report-only corpus pipeline completed.
- Runtime integration boundary job confirms NOT RUN / BLOCKED; new Runtime MCP endpoint/identity not yet approved; historical MCP :8020 quarantined/DO NOT USE; MCP :8030 Build/Verification only.
- Frozen retrieval diagnostic remains PASS at min_score 0.35; two near-miss leaks remain. Corpus diagnostic remains 49/50 MATCH, Q040 contradiction missed, Q037/Q045 citation alignment pending.
- Offline artifact ID `16188533450`, SHA-256 `1825adce2592aa54bfdab350f807abc4d1b32daff9f84fa913e52bf744ca3ccc`.
- Retrieval artifact ID `16190726756`, SHA-256 `868eb317e34efd8b3e5bfc6a781ab61df296d300ea84f6fd9ee14d5440f37063`.
- Workflow trigger paths are now limited to Work 103 original scope, architecture/contract, code, tests, and the workflow file. Journal/register/evidence-only updates no longer start redundant Auto E2E runs.


## 9. Optional query-constraint guard experiment — run #146

- Added `04_CODE/rag_query_constraints.py` and opt-in `--constraint-guard` in `rag_eval.py`; baseline retrieval remains unchanged unless the flag is supplied.
- Deterministic constraints: exact region `khu X`; exact `chi nhánh [location]`; same-sentence co-location of `doanh thu` and `quý N`.
- Exact commit `750cfd0de441e773a7055e582e1d707a943b5eaf`; Auto E2E run #146 / `48111081917` SUCCESS; 6 modules compiled, 147 tests passed.
- Baseline vs guarded at frozen min_score 0.35:
  - Hit@5 1.000 → 1.000; precision@5 0.8167 → 0.8267; recall@5 0.980 → 0.980; MRR 1.000 → 1.000.
  - No-answer accuracy 0.8667 → 1.000; answered rate 1.000 → 1.000; latency 0.030 → 0.034 ms.
  - Near-miss leaks 2 → 0; constraint rejections 3.
- The guard remains opt-in, report-only and pending Ka review/Qw reproduction/Xu approval. It is not enabled in the default runtime or baseline path.
- DOC-068 records exact near-miss source evidence, Q040 source/label gap, Q037/Q045 DEBT-ES-08 and required adjudication decisions.
- Offline artifact ID `16188569829`, digest `a19bb6b21c3b2005cc3e08a28c0e3314750e49766d040a674a871584e894d91f`; retrieval artifact ID `16190902551`, digest `d4d479ef061fd1d4087bfedecbbab68e98d5523e83a92de3c8347a19bc901117`.


## 10. Contract V4 evidence refresh — Auto E2E run #150

- Exact tested commit: `4729667e481d89e200863c2d8b21efbcc4d705ff`.
- Run #150 / `48111572574`: COMPLETED / SUCCESS; 6 Python modules compiled; 147 tests PASS.
- Contract V4 F01–F06 implementation and the optional query-constraint guard experiment remain validated.
- Baseline benchmark at min_score 0.35: hit@5 1.000; precision@5 0.8167; recall@5 0.980; MRR 1.000; no-answer accuracy 0.8667; answered rate 1.000; latency 0.031 ms; 2 near-miss leaks.
- Opt-in guard: hit@5 1.000; precision@5 0.8267; recall@5 0.980; MRR 1.000; no-answer accuracy 1.000; answered rate 1.000; latency 0.037 ms; 0 near-miss leaks; 3 constraint rejections.
- Guard remains optional/report-only pending Ka review, Qw reproduction and Xu approval.
- Offline artifact ID `16192010111`, SHA-256 `0a4a3571bbfb68dde3839531ca2f7a7251c14c16424f86ab4c8b4f6e3954683f`.
- Retrieval artifact ID `16190407126`, SHA-256 `fcf95d82c57823b0b9a008f61d145c1787e91b750b2e710901ced60ab59365ce`.
