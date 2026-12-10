# WP-CO-05 / R-04 — Task 4 Strict Numeric Input Validation Addendum

- Owner: Xu coordination
- Workstream: WP-CO-05, R-04, Task 4 — Durable Lease Journal
- Date-Time: 2026-12-10
- Status: SOURCE + REGRESSION TESTS COMMITTED; HOSTED CI IN PROGRESS; NATIVE WINDOWS ACCEPTANCE NOT RUN

## Finding

Python's `bool` is a subclass of `int`. The prior comparisons accepted `policy_epoch=True` in `create()`; similarly, `expected_sequence=True` could compare equal to sequence 1 in `transition()`. Floats and numeric strings were also not rejected by an explicit type contract before the database write path.

## Remediation

Added `SQLiteLeaseJournal._require_positive_int(value, error_code)`, which requires `type(value) is int` and `value > 0`.

Applied it before opening a write transaction to:
- `policy_epoch` in `create()`, error `policy_epoch_invalid`;
- `expected_sequence` in `transition()`, error `expected_sequence_invalid`.

The helper is deliberately narrow. It does not confer trust on values or make this journal an authority boundary.

## Regression coverage

Parameterized tests reject `True`, `False`, `1.0`, `"1"`, zero and negative values for both fields.

The tests also assert:
- invalid create input leaves both lease-head and event tables empty;
- invalid transition input leaves the materialized lease and event count unchanged.

## Evidence

- Source commit: `6597bb1ccbde79e2d2c7b72d7d1c7590f2bc13c2`
- Test commit: `106b2cc2bb7d53288e3744f3c520de2258fcba0a`
- Report reconciliation commit: `302eba4207497da620e8e6065e8126dbac4f00f1`
- Prior CI #269 / run `48482394892`: SUCCESS on pre-F-03 head `bb71b7ec534ef9b74d8a37c8d6062c249ecc1007`; it does not cover this remediation.
- CI #270 / run `48487594296`: SUCCESS on source commit `6597bb1ccbde79e2d2c7b72d7d1c7590f2bc13c2`; this run predates the new regression test commit.
- CI #271 / run `48487646550`: SUCCESS on Windows-latest and Ubuntu-latest, test commit `106b2cc2bb7d53288e3744f3c520de2258fcba0a`.
- CI #272 / run `48487700911`: SUCCESS on Windows-latest and Ubuntu-latest, report commit `302eba4207497da620e8e6065e8126dbac4f00f1`.
- CI #273 / run `48487765471`: QUEUED on addendum head `65cf19f1929b997c26d92a1ac8aa1c8dd9005c58`.

## Limits

This is strict input validation for a non-authoritative SQLite reference journal. It does not prove anti-rollback, database authenticity, storage power-loss durability, multi-process/multi-host concurrency, authenticated Broker IPC, OS token/Job Object state, native Windows 10 build 19045 recovery, or safe lease release.

No runtime service, PC, account, privilege, ACL, registry, deployment, W14 gate, or G1 state was changed.
