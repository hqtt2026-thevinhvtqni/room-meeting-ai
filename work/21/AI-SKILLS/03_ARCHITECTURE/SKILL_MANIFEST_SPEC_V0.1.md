# Skill Manifest Spec — v0.1.0 (Work 21)

Status: DESIGN ONLY / VALIDATOR AUTHORED / EXECUTION VERIFIED IN SANDBOX
Scope: standardize the Skill manifest for ROOM-HOP (research backlog item 1; NOW items Schema, Examples, Verification contract). No runtime loading, no registry write, no lifecycle execution.

## Purpose

A Skill Manifest is a structured, portable description of what a Skill can do, what it needs, how it is verified and how it fails. It makes a Skill reusable across agents and providers and independently checkable, per the Work 21 principles:

- Evidence-first: claims in a manifest must be verifiable by its `verification` checks.
- Skill is not Model: the manifest describes a method, never a model identity.
- Skill does not replace Tool/MCP: tools are referenced, not embedded.
- A Skill never grants authority: `authority.grants_execution` is a schema-level constant `false`.

## Manifest contract

| Field | Required | Meaning |
|---|---|---|
| `schema_version` | yes | Manifest schema version; `0.1.0` for this contract. |
| `skill_id` | yes | Stable kebab-case identifier. |
| `name` / `description` / `version` | yes | Human-readable identity; `version` is semver. |
| `authority` | yes | Must be `{"grants_execution": false, ...}`. |
| `owners` | no | Accountable roles (recommended). |
| `inputs` / `outputs` | yes (outputs ≥ 1) | Declared data interface. |
| `preconditions` | no | Conditions that must hold before the Skill runs. |
| `tools` | no | Referenced tools as `mcp://`, `tool://` or `skill://` refs with purpose. |
| `procedure` | yes (≥ 1 step) | Ordered steps; each may declare `uses` (tool refs) and `produces`. |
| `verification` | yes (≥ 1 check) | Checks with evidence references; the verification contract of the Skill. |
| `failure_handling` | yes (≥ 1 rule) | Condition/response pairs, optional escalation target. |
| `permissions` | no | `network_access`, `filesystem_scope` (`none`/`read`/`read-write`), `secrets_access`. |
| `portability` | yes | Non-empty target list of runtimes/providers. |
| `compatibility` | no | Runtime floor, lifecycle contract schema version, notes. |
| `source_refs` | no | Provenance references. |

## Semantic rules enforced by the validator

Beyond the JSON Schema:

1. `authority.grants_execution` must be `false`.
2. `procedure` step numbers must start at 1 and increase by exactly 1.
3. Every `uses` ref in `procedure` must be declared in `tools`.
4. `verification.checks[].check_id` must be unique.
5. `portability.targets` must be unique (schema) and non-empty.
6. `version` must be semver; `skill_id` must match the kebab-case pattern.

## Validator

`AI-SKILLS/05_TEST/validate_skill_manifest_v01.py` provides:

- `validate_manifest(manifest)`: full JSON Schema (Draft 2020-12) validation via `jsonschema`, plus semantic rules 1–6.
- The standard-library structural mirror provides diagnostic shape checks only; it is NOT equivalent to full JSON Schema validation. If `jsonschema` is unavailable, validation fails closed with `dependency_missing:jsonschema` and cannot return PASS.
- CLI mode: `python validate_skill_manifest_v01.py <manifest.json>`; exit 0 on PASS, 1 on failure, prints error codes.

## Verification status

- Schema validated with `jsonschema` 4.26 (`Draft202012Validator.check_schema`) in a controlled Python 3.12 sandbox.
- Unit tests in `AI-SKILLS/05_TEST/test_skill_manifest_v01.py`: historical author run only; current-head tests, including malformed nested types and missing-validator fail-closed behavior, are NOT RUN.
- Runtime skill loading, registry integration and lifecycle execution: NOT IMPLEMENTED, NOT AUTHORIZED.

## Limits / non-claims

- A valid manifest does not certify that the Skill works; certification requires executed `verification` checks with evidence.
- The manifest does not authenticate owners or authorize any lifecycle action; lifecycle authority remains governed by SKILL_LIFECYCLE_DATA_CONTRACTS_V0.2 and Work 70 Standard v1.2.
- Portability targets are declarations, not verified compatibility claims, until per-target verification runs.
- Backlog items covered: 1 (Skill manifest), 3 (versioning — partially, via semver field), 6 (verification/evidence contract — manifest side). Items 2, 4, 5, 7–15 remain OPEN.
