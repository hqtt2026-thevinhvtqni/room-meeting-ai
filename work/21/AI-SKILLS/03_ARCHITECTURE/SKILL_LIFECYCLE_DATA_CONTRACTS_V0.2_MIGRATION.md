# W21 Lifecycle Data Contract v0.2 — Migration & Verification Notes

Status: PROPOSED SCHEMA / STATIC REVIEW ONLY
Work package: WP-21-CONTRACT-02
Supersedes: none
Previous schema: SKILL_LIFECYCLE_DATA_CONTRACTS_V0.1.schema.json (preserved unchanged)
New schema: SKILL_LIFECYCLE_DATA_CONTRACTS_V0.2.schema.json
Authority boundary: Work 70 remains authoritative; lifecycle records do not grant permissions.

## 1. Why v0.2 is a new version

Do not edit or silently reinterpret v0.1 records. v0.2 is a separate schema with schema_version 0.2.0. Existing v0.1 records remain valid only against the v0.1 schema. Migration must be explicit, produce a new record ID, retain the source record reference, and never rewrite historical evidence.

## 2. Contract inventory

v0.2 defines eight record types:
- rollout_record
- reflection_proposal
- candidate_version
- evaluation_report
- gate_decision
- continuity_record
- promotion_event (new)
- rollback_event (new)

Promotion and rollback are append-only event records. They do not mutate the candidate artifact or erase previous lifecycle events.

## 3. Main changes from v0.1

### Candidate version
- Require semantic version syntax, parent version, source reference and artifact digest.
- Require SHA-256 digest in canonical form: sha256:<64 lowercase hexadecimal characters>.
- Record Contract and Manifest schema versions.
- Expand candidate states to include EVALUATED, ACCEPTED_FOR_STAGING, ON_HOLD and SUPERSEDED.

### Evaluation report
- Pin candidate and baseline artifact digests.
- Pin benchmark ID, revision, digest and partition labels.
- Record evaluator identity/version, proposer identity and independence basis/limitations.
- Record runtime/provider/toolchain environment.
- Capture per-case candidate and baseline results.
- Pin gate policy version.
- Preserve PASS, FAIL, NOT_RUN and NOT_VERIFIED distinctions.

### Gate decision
- Require an approval policy reference. It is a reference to governance, not a bearer token or permission grant.
- ACCEPT_FOR_STAGING remains distinct from production promotion.

### Promotion event
- Require candidate digest, prior and new Registry pointers, environment, actor, approval-policy reference, evaluation and gate references.
- Require verified readback matching the new pointer.
- Record post-action health evidence when available.

### Rollback event
- Require from/to versions and digests, reason, actor, approval-policy reference, environment, pointer before/after and verified readback.
- Preserve triggering evidence references and append-only audit history.

## 4. Schema construction safeguards

- Uses JSON Schema Draft 2020-12.
- Uses unevaluatedProperties:false outside each allOf composition so shared common fields are not accidentally rejected by a child schema's additionalProperties scope.
- Nested objects use additionalProperties:false where closed structures are intended.
- The top-level oneOf permits exactly one lifecycle record type.
- Unknown digest format, schema version or record type must fail validation.
- Date-time format assertions depend on the validator's format support; validators must enable format checking.

## 5. Migration rules

1. Keep v0.1 file and all historical records unchanged.
2. New records must explicitly declare schema_version 0.2.0.
3. Do not auto-convert v0.1 candidate/evaluation/gate records; missing new evidence remains missing.
4. If a v0.1 record is migrated, create a new record with source_refs pointing to the original and mark unavailable fields NOT_VERIFIED in the migration evidence; never fabricate digests, environment or independence.
5. Promotion/rollback events are created only when the governed action actually occurs and readback is verified.
6. Do not write a promotion/rollback event merely to demonstrate the schema.
7. No schema version change grants runtime permission or bypasses Work 70.

## 6. Static test matrix (schema-level)

| ID | Test input | Expected |
|---|---|---|
| CT-01 | Valid rollout record with v0.2.0 | VALID |
| CT-02 | Record with schema_version 0.1.0 validated against v0.2 | INVALID |
| CT-03 | Unknown record_type | INVALID |
| CT-04 | Candidate artifact_digest malformed | INVALID |
| CT-05 | Candidate semantic version malformed | INVALID |
| CT-06 | Evaluation missing benchmark_digest | INVALID |
| CT-07 | Evaluation has proposer=evaluator and independence=true | Structurally valid; semantic validator must reject/flag inconsistency |
| CT-08 | Evaluation case uses OPTIMIZATION partition as held-out result | INVALID |
| CT-09 | Gate decision missing approval_policy_ref | INVALID |
| CT-10 | Promotion readback verified=false | INVALID |
| CT-11 | Promotion observed_pointer differs from new_pointer | Structurally valid; semantic validator must reject/flag mismatch |
| CT-12 | Rollback from/to digest malformed | INVALID |
| CT-13 | Additional undeclared top-level field | INVALID |
| CT-14 | Promotion/rollback event without actual action evidence | Do not create event; evidence policy violation |

## 7. Validation boundary

This delivery includes schema JSON syntax parsing and static structural review only. It does not claim execution by a Draft 2020-12 JSON Schema validator, passing positive/negative fixture tests, semantic cross-field validation, runtime integration, independent QE, acceptance or release.

Semantic checks still needed in a future validator include:
- proposer/evaluator identity consistency;
- candidate and baseline digest match to referenced immutable artifacts;
- benchmark partition membership and held-out leakage;
- candidate/baseline case ID alignment;
- observed Registry pointer equals intended pointer;
- promotion gate decision and evaluation refs match the exact candidate digest;
- rollback target belongs to an approved known-good lineage;
- timestamps and actor/approval evidence are authentic.

Current status: DESIGN + STATIC JSON PARSE ONLY. Executable schema validation and all semantic tests remain NOT VERIFIED.
