# Work 28 F02 — Audit provenance schema v4 proposal

**Date:** 2026-12-14  
**Owner:** Co  
**Status:** DESIGN PROPOSAL — PENDING KA REVIEW; NOT IMPLEMENTED; NO MIGRATION; NO TEST EXECUTION.

## 1. Purpose and boundary

This proposal closes the audit provenance gap recorded as F02-HIGH-AUDIT-01. It is limited to the isolated SQLite upload-ledger candidate. It does not change Core authority, issue upload grants, alter the approved F03 contract, wire MCP handlers, or migrate any database.

The current candidate declares schema version 3. Do not edit that candidate's migration path or any live database until Ka accepts the event contract and the migration strategy.

## 2. Required immutable event fields

Each audit row must preserve the exact event-time tuple:

- sequence: monotonically assigned SQLite primary key;
- event: stable machine event code;
- object_id: upload_id for upload lifecycle events; intent_id only for intent-scoped events, with an explicit object_kind;
- object_kind: UPLOAD or BEGIN_INTENT;
- principal_id: trusted transport-derived principal, never caller-asserted identity;
- canonical_work_id: canonical Work authorized by Core;
- grant_id: exact grant identifier used for the operation; nullable only for explicitly non-authorized internal bootstrap/repair events approved by Ka;
- revocation_epoch: exact epoch returned by the fresh authorization decision; nullable only under the same narrow exception;
- old_state and new_state: exact persisted state transition; nullable only for events that do not represent a state transition;
- reason_code: bounded stable enum, never free-form exception text;
- destination: canonical logical destination when relevant;
- byte_count and digest: declared/verified values when relevant;
- outcome: stable result enum;
- created_at: UTC Unix timestamp captured inside the transaction.

Do not persist credentials, bearer tokens, raw file bytes, arbitrary exception messages, secrets, or caller-supplied identity claims.

## 3. Event completeness rules

1. Every state transition and corresponding audit insert occur in the same BEGIN IMMEDIATE transaction.
2. Audit old_state must equal the row state read under that transaction; new_state must equal the state written by the conditional update.
3. The update must affect exactly one row. Zero or multiple rows abort the transaction and must not leave an audit event or quota mutation.
4. grant_id and revocation_epoch must be copied from the exact fresh authorization result held by the lifecycle operation under the stable per-upload lock. Never reconstruct them later from a mutable session row.
5. Recovery events use an explicit recovery authorization result and operation scope. A session_id alone is not authority.
6. Non-transition events (e.g. chunk accepted) still include grant_id/revocation_epoch, and use old_state=new_state=current state where the event contract requires a complete state context.
7. reason_code is a finite enum. Initial proposal: REQUEST_ACCEPTED, IDEMPOTENT_REPLAY, AUTH_DENIED, EXPIRED, REVOKED, INVALID_STATE, QUOTA_EXCEEDED, STAGING_IDENTITY_MISMATCH, DESTINATION_CONFLICT, RECOVERY_RECONCILED, RECOVERY_BLOCKED, OPERATOR_REVIEW_REQUIRED. Ka may reduce/rename this set.
8. Existing append-only triggers remain mandatory. Add schema checks for allowed object_kind, reason_code/outcome shape where practical.

## 4. Proposed schema migration strategy

- Bump candidate schema marker from 3 to 4 only after review.
- Refuse unknown versions and incompatible existing tables.
- Never silently rewrite or infer historical grant_id, revocation_epoch, old_state, new_state or reason_code for prior rows.
- Preserve historical rows as legacy provenance with explicit schema/event version, or use a separate immutable audit_v4 table and a deterministic migration marker. Ka must choose one strategy before implementation.
- Migration must be transactional, idempotent, and fail closed on partial/incompatible schema.
- Keep old audit rows unchanged. Do not claim legacy rows satisfy the new provenance contract.
- Add migration rollback/reopen tests and verify append-only behavior after migration.

## 5. ABORT terminal replay policy dependency

The current ABORT handler may return an upload-specific ABORTED result before fresh authorization. This proposal does not decide that policy. Until Xu/Vinh resolves it against F03 revocation semantics, implementation should fail closed: perform fresh authorization before returning any upload-specific state. If the approved contract later permits an opaque acknowledgement, it must reveal no upload existence, state, destination, digest, size, or prior operation details.

## 6. Required acceptance tests (not executed)

- Audit row records exact trusted principal, grant_id and revocation_epoch from authorization result.
- Revoke/rotate grant after operation; historical audit tuple remains unchanged.
- State transition records exact old_state/new_state and bounded reason_code.
- Update row-count mismatch rolls back state, audit and quota together.
- Audit UPDATE and DELETE are rejected.
- Duplicate/idempotent operation emits only contract-approved event(s), with exact authority tuple.
- Recovery audit uses fresh recovery authorization, not stale session grant.
- Migration from empty v3 and representative populated v3 databases preserves all historical rows and refuses ambiguous provenance backfill.
- Unknown schema version and partially migrated schema fail closed.
- ABORT replay after revocation does not reveal upload-specific state until policy is approved and enforced.

## 7. Review gates

- Ka: approve required fields, nullability, event taxonomy and migration strategy.
- Xu/Vinh: resolve ABORT terminal replay semantics against F03.
- Co: implement isolated schema-v4 candidate only after those decisions; add executable tests; do not wire or migrate live DB.
- Vi: independently review and execute transaction/migration tests after implementation exists.

## 8. Evidence boundary

This is a design proposal based on static readback of the v3 candidate and Ka's F02 contracts. No code or database was changed; no migration, compile, pytest, fault injection, runtime, CI, service wiring, deployment or release was performed.

**F02 remains PARTIAL / NOT VERIFIED. F01, F03 and F04 remain blocked. Execution Gate CLOSED.**
