# WP-CO05 VI Build Journal — B2b.5Q Persistent Request Receipt

Date: 2026-12-10
Task: 4 / R-04

## Implemented

Added SQLite `request_receipts` with unique request ID and nonce constraints per lease generation, a composite primary key by lease/generation/sequence, and a foreign key to the corresponding lease event.

Added `commit_request()` to write the lifecycle event, durable receipt and materialized head within one `BEGIN IMMEDIATE` transaction. Added `get_request_receipts()`, which verifies the complete event chain and receipt/event cross-links before returning rows.

The receipt operation is checked against the exact event type. RELEASE and RECOVER are intentionally absent from the receipt commit allowlist.

## Source and test commits

- Source: `c352a1342434a1a94217a7024fd9d0868abb13be`
- Initial receipt tests: `a04ab205aa80abfa2a9b8cf2e778246d22dbea25`
- Event-type binding hardening: `ad5d1ee203d8d46e5248f4191f0d2def2719c65e`
- Operation/event mismatch test: `06939c7e0e03d2344439220b06ebd9b65ab91d98`
- Design: `docs/work-70/WP-CO-05_R04_PERSISTENT_REQUEST_RECEIPT_ATOMIC_JOURNAL_DESIGN_20261210.md`

## Regression intent

Covers persistence after reopen, atomic rollback on duplicate request ID or nonce, binding mismatch, receipt-row tampering, malformed digest/generation and rehashed operation/event mismatch.

## Verification status

GitHub source/test readback confirms the new schema, methods and named regression tests are present on the branch. No CI run is currently associated with the latest head in the workflow readback. Therefore syntax/runtime execution and CI are NOT VERIFIED; no PASS claim is made.

## Safety boundaries

No peer authentication, authorization, OS token verification, worker dispatch, retry, external exactly-once side effect, RELEASE, automatic resume, native IPC or Win10 19045 LocalSystem acceptance. Hashes are unkeyed consistency checks. Layer B BLOCKED; Layer C NOT RUN; privileged runner INERT / EXIT 90; W14 HTTP 503 and G1 CLOSED; PR #100 OPEN/DRAFT/UNMERGED.

[KÝ: XU | COORDINATOR]

## Follow-up hardening — mandatory receipt path

Review found generic `transition()` could bypass persistent receipts for broker request lifecycle events. It now rejects those event types; callers must use `commit_request()`. Regression cases were migrated and a bypass test was added.

- Guard source: `c0246d95670c5516f4d2ea066a3af5c368924205`
- Migrated tests: `862f7517ed7a29b89fe313ac27b955b6f806d39e`
- Bypass test: `a431f4d660cca2e9ebeb9597b17e7a056d95839a`
- CI #334 / run `48504951478` verified the earlier receipt implementation head: Ubuntu 306 passed / 10 skipped; Windows hosted 307 passed / 9 skipped.
- CI for latest bypass-guarded head: PENDING; no PASS-CI claim for latest code.

The generic API still supports non-request internal journal transitions; receipt-bearing request lifecycle events cannot use it. Native Win10 LocalSystem acceptance remains NOT RUN.

## Semantic-transition test precision

The rehashed illegal-transition regression now also updates the duplicated receipt result state and event hash consistently before verification. This isolates the state-machine rule rather than relying on a receipt-row mismatch to reject the tampered history.

- Test refinement commit: `3f47e357a052d2ac8dc4f46aa4772f5aad6a9078`
- CI for this exact head: PENDING.
