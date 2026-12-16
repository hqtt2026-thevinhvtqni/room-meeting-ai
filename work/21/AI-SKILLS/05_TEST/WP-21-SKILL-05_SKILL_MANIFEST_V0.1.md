# WP-21-SKILL-05 — Skill Manifest v0.1

Status: IMPLEMENTED AS OFFLINE VALIDATOR / VALIDATION RUN IN SANDBOX
Scope: standardize the Skill manifest schema, ship one bundled example and a validator with tests. No runtime calls, no registry writes.

## Checks implemented
- JSON Schema (Draft 2020-12) validation of the manifest, `additionalProperties: false`.
- Schema-level constant: `authority.grants_execution` must be `false`.
- Semver `version` and kebab-case `skill_id` patterns.
- Required sections per Work 21 principles: inputs, outputs (≥ 1), preconditions, tools, procedure (≥ 1 step), verification (≥ 1 check), failure_handling (≥ 1 rule), portability (≥ 1 target).
- Semantic guardrails: sequential procedure steps from 1; every `uses` ref declared in `tools`; unique `check_id`.
- Diagnostic standard-library structural checks remain available, but they are not treated as full schema validation. If `jsonschema` is unavailable, `validate_manifest` fails closed with `dependency_missing:jsonschema`; it never reports PASS on structural checks alone.

## Run
From this directory, with the required `jsonschema` dependency installed for full Draft 2020-12 validation (see `requirements-validation.txt`):

    python -m unittest -v test_skill_manifest_v01.py

CLI mode against any manifest file:

    python validate_skill_manifest_v01.py ../03_ARCHITECTURE/SKILL_MANIFEST_EXAMPLE_V0.1.json

## Verification status
- Historical author run used `jsonschema` 4.26; it does not verify current-head changes.
- Current-head regression tests for malformed nested types and missing-validator fail-closed behavior are AUTHORED / NOT RUN.

## Limits / non-claims
- A valid manifest certifies structure only, never that the Skill works; certification requires executed `verification` checks with evidence.
- This utility checks only the manifest supplied to it; it does not load skills, resolve tool refs, or verify portability targets.
- It cannot authenticate owners, grant lifecycle authority, or replace SKILL_LIFECYCLE_DATA_CONTRACTS_V0.2 governance.
- Runtime skill loading, registry integration and per-target portability verification remain NOT IMPLEMENTED.
