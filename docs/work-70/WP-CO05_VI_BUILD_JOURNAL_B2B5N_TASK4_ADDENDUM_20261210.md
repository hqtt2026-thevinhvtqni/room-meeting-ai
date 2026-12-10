# WP-CO-05 / R-04 — VI Build Journal B2b.5N Task 4 Addendum

Date: 2026-12-10  
Task: B2b.5N Task 4 — Crash Recovery & Durable Lease Reconciliation  
Parent: PR #100 / work/wp-co05-r04-windows-broker-20261209

## 1. Baseline

Reviewed the current PR #100 head and the B2b.5M pure IPC/lifecycle contract. The existing model entered UNKNOWN on RECOVER but explicitly had no durable lease database, transaction protocol, or restart reconciliation. No existing native recovery authority was assumed.

## 2. Work performed

Added:
- execution_host/r04_durable_lease_journal.py
- tests/test_w14_r04_durable_lease_journal.py
- docs/work-70/WP-CO-05_R04_DURABLE_LEASE_CRASH_RECOVERY_RECONCILIATION_20261210.md
- CI command update to include the new tests.

Implementation properties:
- SQLite WAL and synchronous=FULL requested.
- Foreign keys enabled and busy timeout bounded.
- BEGIN IMMEDIATE serializes state/event updates.
- Lease head and append-only event are committed in one transaction.
- Expected-sequence compare-and-swap rejects stale writers.
- Event hash chain allows integrity consistency checks.
- Restart recovery fences every nonterminal lease to UNKNOWN, increments a generation and sequence, and is idempotent for already-UNKNOWN leases.
- The journal does not expose a recovery-to-RELEASED API.

## 3. Test scope added

- Initial durable record and hash-chain verification.
- Restart fencing and UNKNOWN preservation.
- Idempotent recovery.
- Prohibition of release through the recovery journal.
- Stale writer conflict.
- Invalid transition rollback.
- Tamper detection.
- Missing-lease fail-closed behavior.

## 4. Explicit limits

The code is a reference persistence layer only. It is not yet connected to Broker runtime. SQLite durability depends on filesystem, storage, ACL, and deployment properties not tested here. The hash chain is not a signature or anti-rollback anchor. OS state must be re-established through fresh trusted native handles; the journal alone cannot establish Job termination, writer HANDLE closure, evidence sealing, or safe release.

No Win10 19045 LocalSystem crash-injection, power-loss, disk-full, corruption, multi-process race, native Job Object recovery, Named Pipe, service, W14/W10 runtime integration, or local machine mutation was performed.

## 5. Verification and gates

Hosted CI was updated to run the new module on Ubuntu and Windows. Results are PENDING readback at time of this journal entry; no PASS is claimed.

Layer B remains BLOCKED; Layer C NOT RUN; W14 HTTP 503 CLOSED; G1 CLOSED; PR #100 OPEN / DRAFT / UNMERGED. No merge or release action performed.

[KÝ: VI | BUILD JOURNAL — TASK 4]
