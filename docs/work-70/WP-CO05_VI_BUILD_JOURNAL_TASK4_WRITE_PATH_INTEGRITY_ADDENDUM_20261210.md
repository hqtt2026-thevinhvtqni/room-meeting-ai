# WP-CO-05 / R-04 — Task 4 Write-Path Integrity Addendum

- Owner: Ka
- Workstream: WP-CO-05, R-04, Task 4 — Crash Recovery & Durable Lease Reconciliation
- Date-Time: 2026-12-10
- Status: IMPLEMENTED; hosted CI pending; native Windows acceptance NOT RUN

## Finding

After recovery was changed to fail closed on a corrupt event chain, a separate write path remained: `transition()` validated the materialized sequence but did not verify the existing event chain before appending a new event. A caller with a matching expected sequence could therefore extend a tampered chain.

## Remediation

Within the same `BEGIN IMMEDIATE` transaction, `transition()` now reads the lease's complete event history and validates:
- genesis and previous-hash linkage;
- event digest for every event;
- contiguous sequence numbers;
- final sequence and digest against the materialized lease head.

An invalid chain raises `JournalError("lease_event_chain_invalid")`. The transaction rolls back before appending or changing the lease head.

## Regression coverage

A test tampers with the initial event payload, attempts a valid-state `USE_COMMITTED` transition with the current expected sequence, and asserts:
- the transition is rejected with `lease_event_chain_invalid`;
- the materialized lease head remains unchanged;
- event count remains one (no extension);
- `verify_chain()` continues to report the chain invalid.

## Evidence / commits

- Transition enforcement: `f7567eeb08f7eadd738cfb1a72ba2af0de767d3e`
- Regression test: `550a0cc1d99e90198433f8b48f90f68e22279011`

## Limits

Hosted CI is pending. This does not prove protection against offline database replacement, rollback of the entire database, malicious filesystem administrators, SQLite media failure, Windows LocalSystem deployment, native process/Job Object reconciliation, or safe release. No gate is changed; native Windows acceptance remains NOT RUN.
