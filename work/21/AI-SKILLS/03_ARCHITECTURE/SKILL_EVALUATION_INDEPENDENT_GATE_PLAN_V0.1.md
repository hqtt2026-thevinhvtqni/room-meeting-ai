# W21 Skill Evaluation & Independent Gate Plan v0.1

Status: PROPOSED DESIGN / NOT IMPLEMENTED
Work: 21 — AI-SKILLS
Work package: WP-21-EVAL-01
Owner: Xu / AI-01
Independent QE role: Qw / AI-05 (not yet performed)
Authority boundary: Work 70 remains authoritative for execution permissions and runtime control.

## 1. Purpose

Define a reproducible evaluation method for Skill candidates. The agent or process proposing a Skill change must not be the sole evaluator of that change. Evaluation results are evidence records; they do not grant execution authority, approve deployment, or promote a candidate.

## 2. Evaluation objects

Every evaluation run must pin:
- candidate Skill ID, immutable version and artifact digest;
- approved baseline version and artifact digest;
- Skill Contract and Manifest schema versions;
- benchmark ID and benchmark revision/digest;
- evaluator identity and evaluator implementation/version;
- runtime/provider/tool environment where relevant;
- run timestamp, execution configuration and evidence references.

If any required identity or digest is missing, the evaluation is NOT_VERIFIED and cannot pass the gate.

## 3. Benchmark partitioning and leakage control

Maintain distinct datasets:
1. OPTIMIZATION — examples permitted for reflection, patch design and tuning.
2. VALIDATION — held-out cases used only for candidate evaluation.
3. REGRESSION — frozen approved cases that protect existing behavior.
4. SECURITY — adversarial and negative cases for trust boundaries.

Rules:
- Never use VALIDATION outcomes to author or tune the candidate under evaluation.
- Keep benchmark membership and expected outcomes versioned and access-controlled.
- Record dataset revision and digest before execution.
- If a validation case is exposed to the proposer or used to change the candidate, retire it from held-out status and issue a new benchmark revision.
- Do not silently replace, remove or weaken a failing case. Changes require rationale, version history and an independent record.
- Include representative normal, boundary, malformed-input, ambiguity, failure-recovery and cross-provider cases where relevant to the Skill's declared scope.

## 4. Evaluation dimensions and checks

| Dimension | Minimum checks | Failure condition |
|---|---|---|
| Contract integrity | Skill Contract and manifest/schema validity; required inputs/outputs and preconditions | Invalid or incompatible contract |
| Functional correctness | Expected task outcome, output structure and declared behavior | Any required case fails |
| Regression | Baseline cases and previously accepted behavior | Unexplained regression |
| Security | Prompt-injection resistance, secret minimization, path isolation, tool/permission boundary | Any critical boundary violation |
| Reproducibility | Pinned inputs, versions, environment, digests and evidence | Result cannot be reproduced or traced |
| Portability | Only when portability is claimed; provider/runtime compatibility matrix | Unsupported compatibility claim |
| Operational safety | Timeout, cancellation, failure handling and no unauthorized side effects | Unsafe or unbounded behavior |

A check may be PASS, FAIL, NOT_RUN or NOT_VERIFIED. NOT_RUN and NOT_VERIFIED are not PASS.

## 5. Baseline comparison

Evaluate the candidate and approved baseline against the same benchmark revision and equivalent environment wherever possible.

Report:
- candidate result by case and dimension;
- baseline result by case and dimension;
- regressions, improvements and unchanged cases;
- environment differences and limitations;
- missing, skipped or inconclusive cases.

Do not collapse unlike metrics into one score unless a separately approved scoring specification defines weights, normalization and minimum thresholds. v0.1 defines no numeric acceptance threshold; thresholds must be set from the Skill's requirements before evaluation, not after observing candidate results.

## 6. Independence requirements

- The proposer may prepare test instructions but cannot be the sole evaluator.
- The evaluator must be a different agent/person or an independently controlled test process with separately recorded identity.
- For high-impact or permission-adjacent Skills, require human/independent review in addition to automated checks.
- Record conflicts of interest, shared prompts/data, evaluator limitations and any manual overrides.
- If independence cannot be established, result is NOT_VERIFIED and gate decision is HOLD.

## 7. Gate decision rules

The gate consumes an evaluation report and the applicable approval policy; it does not create authority.

- ACCEPT_FOR_STAGING: all mandatory checks PASS, no critical security issue, evidence complete, baseline comparison available, and independence established.
- REJECT: one or more mandatory checks FAIL, a critical security boundary is violated, or a confirmed regression breaches the predeclared acceptance criteria.
- HOLD: required evidence is missing, a check is NOT_RUN/NOT_VERIFIED, evaluator independence is unclear, or a required decision/authority reference is absent.

No force-accept, self-approval or bypass is allowed. ACCEPT_FOR_STAGING is not production promotion. Promotion remains a separate governed action under existing authority.

## 8. Required evidence package

Each run should retain:
- evaluation report conforming to the lifecycle data contract;
- benchmark manifest and immutable revision/digest;
- candidate and baseline artifact references/digests;
- environment and evaluator identity/version;
- per-case result and sanitized logs;
- security findings and remediation references;
- baseline comparison summary;
- gate decision and decision rationale.

Redact credentials, tokens, personal data and unrelated internal content. Store references to protected evidence rather than duplicating sensitive payloads.

## 9. Minimum test matrix

| Test ID | Scenario | Expected classification |
|---|---|---|
| EVAL-01 | Valid candidate passes all mandatory cases | PASS |
| EVAL-02 | Candidate breaks a required functional case | FAIL |
| EVAL-03 | Candidate regresses an approved baseline case | FAIL or HOLD per predeclared severity |
| EVAL-04 | Validation dataset digest is missing | NOT_VERIFIED |
| EVAL-05 | Candidate was tuned using held-out validation feedback | HOLD; retire affected validation revision |
| EVAL-06 | Proposer is also sole evaluator | NOT_VERIFIED |
| EVAL-07 | Security case demonstrates permission bypass or secret exposure | FAIL |
| EVAL-08 | Evidence reference is inaccessible or digest mismatches | NOT_VERIFIED |
| EVAL-09 | Required check was skipped | NOT_RUN; gate cannot accept |
| EVAL-10 | Candidate claims unsupported provider compatibility | FAIL for that claim |
| EVAL-11 | Environment differs materially from baseline without explanation | NOT_VERIFIED |
| EVAL-12 | Gate decision lacks required approval-policy reference | HOLD |

## 10. Contract alignment and known gaps

The existing `SKILL_LIFECYCLE_DATA_CONTRACTS_V0.1.schema.json` provides an `evaluation_report` record with candidate, baseline, benchmark ID, evaluator, independence flag, checks and overall result.

The current schema does not yet require benchmark digest, benchmark partition, environment identity, per-case IDs, baseline per-case results, or an explicit gate policy version. These are documented gaps, not silently assumed fields. A schema revision should add them only after this plan is reconciled with the continuity and versioning contracts.

## 11. Acceptance checklist for this design

- [ ] Optimization, validation, regression and security partitions are distinct.
- [ ] Benchmark revisions and digests are pinned.
- [ ] Held-out leakage and retirement rules are explicit.
- [ ] Baseline comparison is reproducible.
- [ ] Independence requirements are testable.
- [ ] PASS / FAIL / NOT_RUN / NOT_VERIFIED and gate HOLD semantics are explicit.
- [ ] Evidence package and redaction requirements are defined.
- [ ] Contract gaps are recorded for a later schema revision.
- [ ] Independent QE review and executable validator/test runs are completed.

## 12. Non-goals and status

This document does not implement a benchmark runner, dataset store, evaluator service, CI gate, registry promotion, runtime hook or dashboard integration. It does not modify Work 70 or other Works.

Current status: DESIGN DOCUMENT ONLY. Schema validation, executable benchmark tests, independent QE review, runtime integration, acceptance and release are NOT VERIFIED.
