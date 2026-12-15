# W21 Skill Versioning, Promotion & Rollback Policy v0.1

Status: PROPOSED DESIGN / NOT IMPLEMENTED
Work package: WP-21-VERS-01
Owner: Xu / AI-01
Final authority: Vinh
Governance boundary: Work 70 remains authoritative for execution and permission controls.

## 1. Purpose and scope

Define immutable Skill version identity, candidate lineage, staging, promotion and rollback records. This policy governs Skill artifact lifecycle metadata only. It does not grant execution permission, change Work 70, authorize runtime deployment or promote any Skill automatically.

## 2. Version identity

Every released or candidate Skill version must identify:
- stable skill_id;
- semantic version (MAJOR.MINOR.PATCH) and explicit prerelease label for candidates;
- artifact digest (SHA-256 or stronger approved digest);
- source commit or immutable source reference;
- parent_version for derived candidates;
- Skill Contract and Manifest schema versions;
- compatibility declaration and supported runtime/provider matrix where claimed;
- creation timestamp, author/proposer and change summary;
- associated rollout, reflection, evaluation and gate evidence references.

Version labels are human-readable identifiers; the artifact digest is the integrity identity. A matching version string with a different digest is a different artifact and must be treated as an integrity conflict.

## 3. Immutability and lineage

- Never edit an existing version in place after it has been recorded.
- Any content change creates a new candidate version with a new digest.
- Every candidate records exactly one parent version; initial baseline versions record an explicit origin/baseline marker.
- Preserve the complete parent-child lineage and change references.
- Do not reuse a version label for different content.
- If the same version label appears with a different digest, quarantine the conflicting record and HOLD promotion pending reconciliation.
- A candidate must not overwrite the currently approved Registry pointer while being evaluated.

## 4. Candidate lifecycle

DRAFT → READY_FOR_EVALUATION → EVALUATED → ACCEPTED_FOR_STAGING → STAGED → PROMOTED

Alternative terminal or recovery states:
- REJECTED — evaluation or governance rejects the candidate.
- ON_HOLD — evidence, identity, compatibility or authority is incomplete.
- ROLLED_BACK — a previously promoted version has been superseded by a rollback action.
- SUPERSEDED — a newer candidate replaces it before promotion; history remains.

Transitions:
- DRAFT → READY_FOR_EVALUATION only after artifact digest, parent version, change summary and required contract metadata are present.
- READY_FOR_EVALUATION → EVALUATED only with a complete evaluation report pinned to candidate and baseline digests.
- EVALUATED → ACCEPTED_FOR_STAGING only when the independent gate returns ACCEPT_FOR_STAGING and all mandatory checks pass.
- ACCEPTED_FOR_STAGING → STAGED only through an explicit staging action recorded with target environment and approval reference.
- STAGED → PROMOTED only through a separate authorized governance action under existing policy. No v0.1 automatic promotion.
- Any state may transition to ON_HOLD for integrity, evidence, compatibility or authority uncertainty.
- REJECTED and ROLLED_BACK states are immutable historical outcomes; a new attempt creates a new candidate.

## 5. Promotion controls

Promotion must:
1. verify candidate and baseline digests immediately before action;
2. verify evaluation report and gate decision refer to those exact digests;
3. verify compatibility and required approvals;
4. record actor, timestamp, target Registry/environment, prior pointer and new pointer;
5. preserve the prior known-good version and a rollback reference;
6. verify post-promotion Registry readback and runtime health using a separately approved procedure.

Promotion is not allowed when:
- gate result is HOLD, REJECT or NOT_VERIFIED;
- required evidence is missing or inaccessible;
- candidate or baseline digest mismatches;
- evaluator independence is not established;
- approval/authority reference is missing;
- security-critical findings remain open;
- target compatibility is UNKNOWN or contradicted.

## 6. Rollback policy

Rollback restores the Registry pointer to a previously approved immutable version; it does not rewrite, delete or erase history.

A rollback record must include:
- rollback_id and affected skill_id;
- failed/current promoted version and digest;
- target known-good version and digest;
- reason and triggering evidence/incident references;
- decision owner and applicable authority/approval reference;
- timestamp, actor and target Registry/environment;
- pointer-before and pointer-after values;
- post-rollback verification evidence and residual risks.

Rollback triggers may include critical regression, security/permission boundary failure, artifact corruption, incompatible runtime behavior or material loss of reproducibility.

If the prior known-good artifact cannot be verified, do not guess a replacement. Mark rollback BLOCKED/NOT_VERIFIED and escalate through existing governance.

## 7. Registry pointer and concurrency safety

- Treat the approved Registry pointer as a separately governed mutable reference to immutable artifacts.
- Use compare-and-swap (CAS — cập nhật có điều kiện theo phiên bản) or equivalent optimistic concurrency control when changing pointers.
- Promotion and rollback must include expected prior pointer/digest; reject stale writes.
- Serialize conflicting operations per skill_id or use a transaction mechanism with equivalent guarantees.
- Write audit records append-only before/with pointer change according to the eventual storage transaction design.
- A failed or interrupted operation must leave the pointer in a known state and provide a recovery record; never report success based only on a submitted request.
- Re-read the pointer after action and compare with the intended value.

## 8. Compatibility and contract migration

- A Skill version must declare the contract and manifest schema versions it uses.
- MAJOR changes indicate declared breaking contract/behavior changes; MINOR adds backward-compatible capability; PATCH contains backward-compatible fixes. Prerelease versions remain candidates and are not approved releases.
- Compatibility must be tested against the actual supported runtime/provider matrix; declarations alone are not evidence.
- Schema migration must be explicit and reversible where feasible. Preserve old artifact and schema references.
- Unknown compatibility means HOLD, not assumed compatible.

## 9. Audit and evidence records

Retain immutable references for:
- candidate artifact and digest;
- parent and baseline artifact;
- source provenance and change diff;
- rollout/reflection proposal references;
- evaluation report, benchmark revision and evaluator identity;
- gate decision and approval reference;
- staging/promotion/rollback action record;
- Registry pointer before/after and readback evidence;
- post-action health/verification result.

Sensitive payloads must be redacted or referenced through protected evidence storage. Do not copy secrets into version metadata or audit notes.

## 10. Failure handling

| Condition | Required outcome |
|---|---|
| Artifact digest mismatch | QUARANTINE / HOLD |
| Version label reused with different digest | INTEGRITY CONFLICT / HOLD |
| Missing parent or baseline reference | NOT_VERIFIED |
| Evaluation fails mandatory check | REJECTED |
| Gate evidence incomplete | ON_HOLD |
| Concurrent pointer update detected | ABORT STALE WRITE; re-read and reconcile |
| Promotion action submitted but no readback | NOT_VERIFIED; do not claim promoted |
| Rollback target digest unavailable | BLOCKED / ESCALATE |
| Post-promotion health check fails | Initiate governed incident/rollback assessment; no silent auto-rollback |

## 11. Minimum verification scenarios

| Test ID | Scenario | Expected result |
|---|---|---|
| VERS-01 | Create candidate with complete metadata and digest | DRAFT created; baseline unchanged |
| VERS-02 | Attempt to mutate an existing version artifact | Reject; require new version |
| VERS-03 | Same label, different digest | Integrity conflict / HOLD |
| VERS-04 | Candidate has no parent version | NOT_VERIFIED |
| VERS-05 | Promote candidate with HOLD gate | Reject promotion |
| VERS-06 | Promote with mismatched evaluation digest | Reject promotion |
| VERS-07 | Two concurrent pointer updates | One CAS succeeds; stale update rejected |
| VERS-08 | Successful promotion with pointer readback | PROMOTED only after verified readback |
| VERS-09 | Roll back to verified known-good artifact | Pointer restored; audit history retained |
| VERS-10 | Rollback target missing or digest mismatch | BLOCKED / NOT_VERIFIED |
| VERS-11 | Runtime compatibility unknown | HOLD |
| VERS-12 | Promotion request lacks authority reference | HOLD; no pointer mutation |

## 12. Alignment with current data contract

The existing lifecycle schema includes candidate_version fields for candidate_version, parent_version, artifact_digest, change_refs, compatibility, candidate_status and rollback_target. It does not yet encode a complete promotion/rollback event, Registry pointer CAS data, approval policy version, actor/environment identity, or post-action readback.

These omissions are explicit schema gaps. Do not place those fields into an existing record without a versioned schema revision. A future v0.2 contract should add distinct append-only promotion_event and rollback_event records and strengthen digest/semantic-version validation.

## 13. Acceptance and non-goals

Design acceptance requires:
- immutable artifact identity and lineage rules;
- explicit lifecycle transitions and rejection/hold conditions;
- separate staging and authorized promotion;
- rollback record and known-good restoration rules;
- concurrency-safe pointer updates and read-after-write verification;
- evidence and audit requirements;
- contract gaps recorded for schema evolution.

This document does not implement storage, Registry mutation, CAS, promotion or rollback code, runtime deployment, CI/CD, or dashboard automation. It does not change Work 70 or grant permissions.

Current status: DESIGN DOCUMENT ONLY. Executable validation, independent QE, runtime integration, acceptance and release are NOT VERIFIED.
