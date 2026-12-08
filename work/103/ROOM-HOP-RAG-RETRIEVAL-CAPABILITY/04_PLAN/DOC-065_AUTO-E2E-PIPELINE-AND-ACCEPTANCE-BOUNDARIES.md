# Work 103 — Auto E2E Pipeline and Acceptance Boundaries

- Document ID: DOC-065
- Date: 2026-12-08 (UTC+07)
- Owner: Vi — CODER / Build Owner, under Vinh's explicit delegation
- Status: **ACTIVE — CI pipeline created; first workflow run queued; live integration remains BLOCKED**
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
| S6 — Live integration | Explicitly report live MCP :8020 → Core :8000 status | Requires separately approved endpoint, auth, source provenance, and authorized integration test | Currently NOT RUN / BLOCKED; offline fixture tests are not live integration evidence |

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
- First workflow run #2, GitHub Actions run ID `48097524489`, was observed queued/in progress at the time of this document. No conclusion is asserted here.
- Retrieval-quality gate remains FAIL at the previously recorded 0.300 / 0.800 baseline.
- Live MCP :8020 → Core :8000 integration remains NOT RUN / BLOCKED.
- Release remains NOT APPROVED. No merge, deploy, or gate promotion is authorized by this document.

— Vi | CODER / BUILD OWNER
