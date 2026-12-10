# WP-CO-05 / R-04 — Task 4 Materialized Lease-Head Integrity Addendum

- Owner: Xu coordination
- Workstream: WP-CO-05, R-04, Task 4 — Durable Lease Journal
- Date-Time: 2026-12-10
- Status: SOURCE + REGRESSION TESTS IMPLEMENTED; CI #279–#281 SUCCESS; NATIVE WINDOWS ACCEPTANCE NOT RUN

## Finding F-05

The original event-chain validator checked event sequence, previous hash, event digest, materialized head sequence and last-event hash. It did not compare the materialized head's `state`, `generation`, `grant_id`, `execution_id` or `policy_epoch` with the event history.

Consequences at the reference-journal layer:
- An independently altered materialized state or generation could remain undetected by `verify_chain()`.
- Immutable binding columns could diverge from the genesis event without detection.
- Recovery filtered out `UNKNOWN` and `RELEASED` rows before validating them. A corrupted row changed to one of those labels could be silently skipped during recovery.

## Remediation

1. The genesis `ACQUIRE_COMMITTED` event now records the binding fingerprint, Grant ID, Execution ID and policy epoch.
2. Chain validation checks the exact genesis structure and binds those fields to the materialized head.
3. Chain validation checks event state continuity, generation progression, final state, final generation, sequence and final event hash against the materialized head.
4. Recovery loads and validates every lease head first, including already-`UNKNOWN` and `RELEASED` rows. Only after the entire stored set validates does it select nonterminal rows for recovery fencing.
5. `verify_chain()` reads the full materialized head required by the validator.

These are consistency/integrity checks for the reference journal. They do not provide cryptographic authenticity against an attacker who can rewrite the database and recompute unkeyed hashes.

## Regression coverage

- Tamper each of materialized `state`, `generation`, `grant_id`, `execution_id` and `policy_epoch`; chain verification must fail and a normal transition must be rejected.
- Change a lease head to `UNKNOWN` without a matching event; recovery must validate it, fail closed, and must not fence any other lease.
- Existing event-chain corruption, recovery atomicity, strict numeric validation and concurrency tests remain in the suite.

## Source/test commits

- Genesis/head binding validator: `376cd94290f7e5cef7fb0f1c6c0812ac5a2cec0c`
- Materialized-head tamper tests: `0f7bf48a44da6e2dd908e33b4af647ecbc0ae965`
- Syntax correction: `8f1bfa95f1a255b270f2f6c5bb162fb7a9ba5888`
- Full-head verification read: `31236eab203d1e94bc5057c712f1162c8d97770b`
- Validate all heads during recovery: `5c5b39124dd6f74eda1aa2c993aad91e6eaaa822`
- Recovery regression test: `88429cdd42fa4733d090af64296123d80941c681`

## CI evidence

- Runs #276–#278 failed due to the malformed escaped-newline source formatting in intermediate commits; the source was corrected before #279. These failures are retained in the evidence trail and not represented as successful runs.
- CI #279 / run `48488077465`: SUCCESS; Ubuntu 229 passed / 10 skipped; Windows 230 passed / 9 skipped.
- CI #280 / run `48488179736`: SUCCESS; Ubuntu 229 passed / 10 skipped; Windows 230 passed / 9 skipped.
- CI #281 / run `48488201840`: SUCCESS; Ubuntu 230 passed / 10 skipped; Windows 231 passed / 9 skipped.

Hosted CI verifies Python/SQLite reference behavior on hosted runners only. It does not establish native Windows 10 build 19045 LocalSystem recovery, power-loss durability, authenticated IPC, OS token/Job Object reconciliation or safe release.

## Gate disposition

- F-05 source remediation and configured regressions: CI-VERIFIED.
- SQLite journal: NON-AUTHORITATIVE REFERENCE IMPLEMENTATION.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Privileged acceptance runner: INERT / EXIT 90.
- W14 R-04 HTTP gate: CLOSED / HTTP 503.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No PC, service, account, privilege, ACL, registry, deployment, merge or gate change was made.
