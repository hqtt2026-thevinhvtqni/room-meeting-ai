# Work 103 — Auto E2E Pipeline and Acceptance Boundaries

- Document ID: DOC-065
- Date: 2026-12-08 (UTC+07)
- Owner: Vi — CODER / Build Owner, under Vinh's explicit delegation
- Status: **ACTIVE — Auto E2E run #150 PASS on exact Contract V4 head `4729667` (147 tests); live Runtime MCP integration remains BLOCKED**
- Branch: `work/103-contract-v4-f0106`
- Workflow: `.github/workflows/work103-auto-e2e.yml`

## 1. Purpose

Establish repeatable, commit-bound automation for Work 103 so that each relevant PR/push runs the same offline regression and fixture pipeline, retains machine-readable evidence, and reports known quality/integration blockers without silently converting them to PASS.

The pipeline is an engineering verification mechanism. It is not an acceptance authority and cannot approve its own contract, labels, gates, deployment, or release.

## 2. Automated stages

| Stage | Automated action | Passing condition | Meaning / boundary |
|---|---|---|---|
| S0 — Source identity | Checkout exact GitHub event SHA | Checkout succeeds; run is associated with exact SHA | No evidence may be transferred across commits |
| S1 — Static compile | Compile every `04_CODE/*.py` module | All modules compile | Syntax only; not runtime correctness |
| S2 — Gate B regression | Run all `05_TEST/test_*.py` via unittest discovery | Every test passes | Unit/contract regression only |
| S3 — Decision-set replay | Run `rag_evidence_support.py --json` | Schema valid and every gate-counted decision matches | Gate B evidence only; pending rows stay pending |
| S4 — Fixture pipeline | Run `rag_evidence_support_corpus_eval.py --json` | Fixture/spec validation and pipeline execution complete; report retained | Report-only diagnostic; does not approve ideal labels or Gate C |
| S5 — Retrieval quality | Run `rag_eval.py --json`; retain exit code and report | Must meet frozen metric floors to qualify as a retrieval-quality PASS | Current known baseline remains FAIL (no-answer accuracy 0.300 vs floor 0.800); diagnostic job preserves the failure rather than masking it as a release PASS |
| S6 — Live integration | Explicitly report new Runtime MCP → Core :8000 status | Requires separately approved endpoint, auth, source provenance, and authorized integration test | Currently NOT RUN / BLOCKED; offline fixture tests are not live integration evidence |

## 3. Triggers and retained evidence

- Pull requests affecting Work 103 or this workflow trigger the pipeline.
- Pushes to `work/103-contract-v4-f0106` affecting Work 103 or this workflow trigger it.
- `workflow_dispatch` supports an explicitly initiated rerun.
- Workflow artifacts are retained for 30 days and include the corpus diagnostic and retrieval-quality report.
- The authoritative identity is the workflow's tested `github.sha`; a later commit requires a new run.

## 4. Stop / fail-closed rules

1. Any compile, unit, schema, or decision-set regression failure blocks the offline regression job.
2. A corpus/spec validation error blocks the fixture pipeline; a completed report with mismatches remains diagnostic, not PASS.
3. Retrieval metrics below frozen floors remain FAIL. Do not adjust thresholds, labels, fixtures, or metric floors merely to make CI green.
4. No missing source, citation, reviewer, provenance, or scope may be inferred as valid.
5. No production endpoint, deployment, service restart, or credential is used by this workflow.
6. CI success is not Work acceptance. A green CI run cannot override Gate A/C, corpus freeze, independent review, live integration, or Vinh's final decision.

## 5. Required Auto E2E completion path

- Build Owner: resolve the approved contract findings and implement only traceable changes on the dedicated Work 103 branch.
- Independent reviewer (Ka): review contract semantics and code diff; no self-review by Build Owner.
- QA (Qw): independently reproduce the exact commit's tests and inspect raw CI evidence.
- Coordinator (Xu): adjudicate the F04–F06 mapping and approve/amend the contract and any versioned fact-spec/label corrections.
- Owner (Vinh): final acceptance decision.
- Integration: only after architecture/source ownership and live Core/MCP authority are evidenced; no bypass via local fixture or direct filesystem/database.

## 6. Current disposition

- PR #89 remains Draft and unmerged.
- DOC-064 Contract V4 remains DRAFT / pending independent review and approval.
- F01–F03 code/test corrections are present in the PR branch; F04–F06 mapping is unresolved and must not be guessed or self-adjudicated by Vi.
- First attempt #2 (run ID `48097524489`) failed before tests because `setup-python` does not accept `cache: false`; Vi removed that unsupported setting in commit `2e550f0f4179812c54a2d1b5c5fd9adea534c302`.
- Verification run #9 (run ID `48097794416`) completed SUCCESS on exact commit `2e550f0f4179812c54a2d1b5c5fd9adea534c302`: 5 Python modules compiled; 107 unittest tests passed; Gate B decision-set runner passed all 11 gate-counted rows while retaining pending rows `Q008-PENDING` and `Q037-PENDING`; report-only corpus pipeline completed; both evidence artifacts uploaded (IDs `16183088696` and `16182549265`).
- Verification run #21 (run ID `48098586153`) completed SUCCESS on exact commit `4fc734c592e3cbf1fc8a4ac9f2b4fcebf78bb2f2`: 5 Python modules compiled; 113 unittest tests passed, including six Fact Specs V3 draft validation tests; Gate B replay and report-only corpus pipeline completed; offline evidence artifact ID `16183209940` uploaded. The retrieval diagnostic job also completed and retained its report.
- Retrieval-quality job completed as a diagnostic/report collection step; its green job status is NOT a retrieval-quality PASS. The prior independent retrieval gate FAIL (0.300 vs 0.800) remains unchanged. Workflow job logs also show a repository `.gitmodules` cleanup warning after successful steps; no W103 source change was made for that unrelated repository condition.
- Retrieval-quality gate remains FAIL at the previously recorded 0.300 / 0.800 baseline.
- new Runtime MCP → Core :8000 integration remains NOT RUN / BLOCKED.
- Release remains NOT APPROVED. No merge, deploy, or gate promotion is authorized by this document.

— Vi | CODER / BUILD OWNER


## 7. Latest Auto E2E verification — F06 (2026-12-08)

- Exact commit: `ea5f497c59b9d668e85b5aec7b44f2072003ebae`.
- Workflow run #31 / ID `48104130201`: COMPLETED / SUCCESS.
- Compile: 5 Python modules PASS.
- Unit/regression: 117 tests PASS, including four new F06 tests for missing capture group, blank/non-string `value_scope`, and runtime rejection of whole-match fallback.
- Gate B decision-set replay: completed successfully.
- Corpus fixture diagnostic: completed; report retained.
- The separate frozen retrieval benchmark `rag_eval.py` returned `verdict=PASS` at operating `min_score=0.35`: hit@5=1.000, precision@5=0.817, recall@5=0.980, MRR=1.000, no-answer accuracy=0.867, answered rate=1.000, average latency=0.03 ms. Its configured floors are hit@5 0.90, precision@5 0.80, recall@5 0.90, MRR 0.90, no-answer accuracy 0.80, answered rate 0.90.
- No-answer diagnostic still contains two near-miss leaks (ONT optical signal question; Hanoi Q4 revenue question). These are retained as product-quality debt even though the frozen benchmark floors pass.
- Retrieval report artifact ID `16188025578`, digest `4364d1d783aaaf50a28fa44461d589089b4e7fb98e722495ea103b08feef278b`.
- Offline regression artifact ID `16187124810`, digest `ea7a312d8d8daa37e9f9fcd7c1990ce76560add29ebfa0a4b2f0a4ddec49fbff`.
- Important separation: this `rag_eval.py` frozen benchmark PASS does NOT override the previously recorded independent corpus-aligned Gate C FAIL (0.300 vs 0.800), DEBT-ES-08, source/citation alignment, blind corpus freeze, or new Runtime MCP → Core :8000 integration. Those remain blocked/pending.


## 8. F01–F06 verification — Auto E2E run #88

- Exact commit: `85a67ac184248d7b4e769ff90064e2a478f23684`.
- Workflow run #88 / ID `48107282056`: COMPLETED / SUCCESS.
- Compile: 5 modules PASS; unittest suite: 136 PASS.
- Gate B decision set V2 DRAFT: all 11 counted rows PASS; Q008-PENDING and Q037-PENDING remain pending.
- Corpus pipeline with Fact Specs V3 DRAFT: report status `PARTIALLY_ADJUDICATED_PENDING_FREEZE`; 49/50 MATCH; no-answer leaks 0; false abstentions 0; contradiction missed 1 (Q040); citation misaligned 2 (Q037/Q045); expected source missed 2. No labels, expected sources, thresholds or metric floors were changed.
- Frozen retrieval benchmark: PASS at min_score 0.35; hit@5=1.000, precision@5=0.817, recall@5=0.980, MRR=1.000, no-answer accuracy=0.867, answered rate=1.000, latency=0.021 ms. Two near-miss leaks remain.
- Offline artifact ID `16189460561`, digest `fb090aa12a65c00485400f35b5a95cb1b5bf4b8359f7d5a9e2783dffbd7f422b`; retrieval artifact ID `16189475876`, digest `9f9540551bc5f41a054ebc560f121768df2be88c7dd1e8a8d7028f80883a5418`.
- DOC-067 records traceability and row-level limitations. Q040, Q037/Q045 and DEBT-ES-08 remain unresolved; no Gate C or release promotion.


## 9. Post-run #88 F05 hardening — verification pending

- After run #88, Vi extended the Decision Set validator so `INDEPENDENTLY_DISPOSITIONED_BY_KA_PENDING_XU_FREEZE` rows also require a distinct non-null reviewer and a valid resolution, matching the Fact Specs validator.
- Added regression test `test_f05_ka_disposition_status_requires_reviewer_and_resolution`.
- Latest F05 hardening is verified on exact code commit `4c28dd3397520f565b8d10553484a7d7f23a9452` by Auto E2E run #119 / `48109107460`: 5 modules compiled and 137 tests PASS.
- Run #100 / `48107965757` and run #98 / `48107810685` were cancelled by later pushes; they are not counted as PASS. Run #119 is the current successful verification.


## 10. Latest verification after Runtime MCP boundary correction

- Exact commit: `4c28dd3397520f565b8d10553484a7d7f23a9452`; run #119 / `48109107460` COMPLETED SUCCESS.
- 5 modules compiled; 137 unittest tests PASS; Gate B and corpus fixture pipeline completed.
- Runtime integration summary explicitly confirms NOT RUN / BLOCKED; historical :8020 quarantined/DO NOT USE; no new Runtime MCP endpoint or identity verified; :8030 Build/Verification only.
- Corpus diagnostic: 49/50 MATCH, no-answer leaks 0, false abstentions 0, Q040 contradiction missed, Q037/Q045 citation misalignment.
- Retrieval benchmark: PASS at min_score 0.35, with two near-miss leaks; this is separate from independent Gate C FAIL 0.300/0.800.
- Artifacts and hashes are recorded in DOC-067 / DOC-057.


## 11. Current PR-head verification — run #126

- Exact branch head: `f9f47b4fedb45a04d3989441579163d3b58b0456`; workflow run #126 / `48109466289` COMPLETED SUCCESS.
- 5 modules compiled; 137 tests PASS; Gate B V2 DRAFT runner and Fact Specs V3 report-only pipeline completed.
- Runtime integration job says NOT RUN / BLOCKED; historical :8020 quarantined/DO NOT USE; :8030 Build/Verification only.
- Corpus result remains 49/50 MATCH, Q040 contradiction missed, Q037/Q045 citation alignment pending.
- Frozen retrieval benchmark PASS at min_score 0.35; two near-miss leaks remain.
- Exact artifacts and digests recorded in DOC-067 and DOC-057.


## 12. Workflow trigger-scope verification — run #134

- Workflow trigger paths now cover Work 103 scope/requirements, architecture contracts, implementation code, tests, and the workflow itself.
- Journal, document-register, evidence-register and handoff-report-only updates are excluded from automatic triggers to avoid redundant CI runs.
- Exact workflow commit `032c9217619ceb6784e3177dc5ce9c3076907a55`; run #134 / `48109940930` COMPLETED SUCCESS; 5 modules compiled and 137 tests passed.
- Runtime integration status remains NOT RUN / BLOCKED; historical MCP :8020 quarantined/DO NOT USE.


## 13. Opt-in query-constraint guard experiment — run #146

- Exact commit: `750cfd0de441e773a7055e582e1d707a943b5eaf`; run #146 / `48111081917` COMPLETED SUCCESS.
- 6 modules compiled; 147 tests PASS.
- Baseline `rag_eval.py` remains unchanged when `--constraint-guard` is omitted.
- Opt-in guard experiment at min_score 0.35: hit@5 1.000, precision@5 0.8267, recall@5 0.980, MRR 1.000, no-answer accuracy 1.000, answered rate 1.000, latency 0.034ms, near-miss leaks 0; 3 constraint rejections.
- Baseline at same operating point: precision@5 0.8167, no-answer accuracy 0.8667, latency 0.030ms, near-miss leaks 2. Hit/recall/MRR/answered rate unchanged.
- Guard remains opt-in / report-only pending Ka review, Qw reproduction and Xu approval. It is not default-enabled.
- DOC-068 contains Q040 source/label adjudication request and Q037/Q045 DEBT-ES-08 follow-up.


## 14. Contract V4 evidence refresh — run #150

- Exact commit `4729667e481d89e200863c2d8b21efbcc4d705ff`; run #150 / `48111572574` COMPLETED SUCCESS; 6 modules compiled, 147 tests PASS.
- Baseline and opt-in guard diagnostics were both collected. Guard metrics remain: no-answer accuracy 1.000, 0 near-miss leaks, unchanged hit/recall/MRR; 3 constraint rejections; latency 0.037ms.
- No default activation of the guard; independent review/QA and Xu approval remain pending.
- Runtime integration still NOT RUN / BLOCKED; historical :8020 quarantined/DO NOT USE.
