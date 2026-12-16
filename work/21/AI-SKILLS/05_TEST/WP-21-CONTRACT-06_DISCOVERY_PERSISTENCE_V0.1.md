# WP-21-CONTRACT-06 — Skill Discovery & Rollout Record Persistence

Status: IMPLEMENTED OFFLINE / FOLLOW-UP HARDENING AUTHORED / CURRENT HEAD NOT RE-TESTED / WIRING STILL NOT AUTHORIZED
Authorized by: `BIEN_BAN_W21.md` → `W21-20261215-DECISION-DELEGATED-BUILD` (Vinh delegates continued build to Vibe; Ka/Qw review gate stays OPEN; Phase 3 stays locked).
Module: `AI-SKILLS/05_BUILD/runtime/skill_discovery_persistence_v01.py` (stdlib only; `jsonschema` required for contract validation)
Tests: `AI-SKILLS/05_TEST/test_skill_discovery_persistence_v01.py` (current suite includes an additional malformed-record fail-closed test; current head NOT RUN)
Historical author execution log: `AI-SKILLS/06_EVIDENCE/WP-21-CONTRACT-06_DISCOVERY_PERSISTENCE_TESTS_LOG_20261215.md` (80/80 tests OK across the earlier full suite, exit 0; predates 2026-12-16 follow-up hardening and does not verify current head)

## Mechanisms

1. **Skill Discovery** — `discover_skills(skills_root)`
   - Backlog item 2 (Skill discovery), manifest-side: indexes every `*/skill-manifest.json` + `SKILL.md` package under a root.
   - Broken packages are reported (`{skill_dir, code}`), never fatal; directories without a manifest are not packages.
   - Groups valid packages by `skill_id`; every package in a collision group is excluded with `duplicate_skill_id` (fail-closed, independent of directory ordering). A regression test creates two valid packages with the same ID.

2. **Rollout record persistence** — `save_rollout_record` / `load_rollout_records`
   - One JSON file per record (`<record_id>.json`), append-only store: overwrite refused (`record_exists`).
   - Accepts only draft rollout records (`record_type == "rollout"`, `schema_version == "0.2.0"`), `record_id` pattern `rec-*` — path-safe.
   - This is local evidence storage, NOT a registry write and NOT a lifecycle action.

3. **Contract bridge** — `validate_rollout_records(records_dir)`
   - Validates every persisted draft against `SKILL_LIFECYCLE_DATA_CONTRACTS_V0.2.schema.json` (Draft 2020-12 via jsonschema).
   - Cross-record duplicate `record_id` detection across the store.
   - Non-object JSON records fail closed with `record_shape_invalid`; path-resolution escapes and record read failures are surfaced as controlled errors rather than uncaught exceptions.
   - Per-record error report; valid record → empty list.

## End-to-end guarantee (tested)

`execute_work_record_filing` → `save_rollout_record(outcome.rollout_record)` → `validate_rollout_records` = empty error list. A runtime execution now produces a persisted, contract-valid lifecycle record draft without any registry or wiring.

## Review note (gate OPEN)

These mechanisms are author-tested only; current-head changes add duplicate `skill_id` collision rejection and a two-package regression test. They add review surface K9 (persistence append-only store, path-safe record ids, duplicate Skill identity rejection) and Q7 (re-run E2E persistence test) to the open Ka/Qw checklists in `REVIEW_HANDOFF_WP-21-CONTRACT-05.md`. Statuses remain NOT VERIFIED until current-head execution and review.

## Limits / non-claims

- The store has no concurrency lock: it is designed for single-writer evidence folders; multi-writer persistence is wiring-time scope.
- Validation proves schema/shape only, not the truth of outcomes.
- No registry, no promotion/rollback, no MCP exposure, no Core changes.


## Current-head validation boundary (2026-12-16)

Follow-up source and test changes add explicit handling for path-containment
errors, malformed non-object JSON records, and duplicate `skill_id` collisions
(all colliding packages fail closed). These changes are AUTHORED but NOT
EXECUTED on the current branch head. The historical 80/80 author log is
not evidence for these changes. Qw must rerun the complete current suite and
include the malformed-record and duplicate-skill-id collision tests before this package can be marked
verified. Ka should review path-resolution and malformed-record handling.
