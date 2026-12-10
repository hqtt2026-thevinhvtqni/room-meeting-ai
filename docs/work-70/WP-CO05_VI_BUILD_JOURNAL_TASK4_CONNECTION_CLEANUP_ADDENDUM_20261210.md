# WP-CO-05 / R-04 — Task 4 Addendum: Deterministic SQLite Connection Cleanup

Date: 2026-12-10  
Task: B2b.5N Task 4 — Crash Recovery & Durable Lease Reconciliation  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`  
Baseline head before this addendum: `e9659c540327f2d3d3c6635dab466bc0cd57d425`

## Finding

Source review identified that Python's `sqlite3.Connection` context manager commits or rolls back transactions but does not close the connection. The journal used `with self._connect() as db`, so deterministic release of database handles was not guaranteed by the code.

## Remediation

- Replaced all six connection context usages with `contextlib.closing(self._connect())`.
- Transaction boundaries remain explicit: write paths still use `BEGIN IMMEDIATE`, explicit `commit()`, and explicit `rollback()`.
- Initialization and read paths now deterministically close the connection on normal return and exceptions.
- Added a regression test with a tracked connection wrapper; it forces a missing-lease read error and asserts `close()` was called.

## Source commits

- Connection cleanup: `cc5e6fe02714c4d7f77a85da7646e8866481115a`
- Connection cleanup regression test: `0dc74938fe11e8df3e796cf7057746a78eec7243`

## Verification status

The code and regression test are committed to the PR branch. CI for the resulting head has not yet been read back at the time this addendum was written. No PASS is claimed until both Ubuntu and Windows workflow results are terminal and logs include the updated durable-journal test.

## Limits and gates

This fixes deterministic SQLite connection closure only. It does not prove abrupt power-loss durability, disk-full behavior, multi-process contention under stress, database ACL/anti-rollback, native Windows Job Object reconciliation, or LocalSystem crash recovery on Windows 10 build 19045.

Layer B remains BLOCKED; Layer C NOT RUN; W14 HTTP 503 CLOSED; G1 CLOSED. PR #100 remains draft and unmerged. No service, Named Pipe, account, privilege, ACL, or running process was changed.

[KÝ: KA | TASK 4 IMPLEMENTATION ADDENDUM]
