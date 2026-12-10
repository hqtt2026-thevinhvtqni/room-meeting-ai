# WP-CO-05 / R-04 — Task 4 Concurrent Writer Addendum

- Owner: Ka
- Workstream: WP-CO-05, R-04, Task 4 — Crash Recovery & Durable Lease Reconciliation
- Date-Time: 2026-12-10
- Status: TEST ADDED; hosted CI pending; native Windows acceptance NOT RUN

## Finding and scope

The durable journal uses `BEGIN IMMEDIATE` and sequence compare-and-swap, but the existing stale-writer test was sequential. It did not directly exercise two independent journal instances contending for the same lease sequence.

## Change

Added a deterministic two-thread contention test using two independent `SQLiteLeaseJournal` instances against the same database file. Both writers start from the same expected sequence and attempt the same legal ACTIVE-to-ACTIVE `USE_COMMITTED` transition.

Expected invariant:
- exactly one writer commits;
- the other observes the advanced sequence and fails with `StaleLeaseError`;
- exactly one new event exists;
- the final chain verifies and the materialized sequence advances once.

This test covers in-process independent connections. It is not a substitute for multi-process, multi-host, power-loss, or storage fault-injection acceptance.

## Evidence

- Test commit: `49ec422cab6e901c56a37ef89881bf1c638aeecd`

## Limits

No production OS lease reconciliation, native Job Object inspection, LocalSystem execution, or W14 HTTP enablement is performed. All release gates remain unchanged and blocked pending required native evidence.
