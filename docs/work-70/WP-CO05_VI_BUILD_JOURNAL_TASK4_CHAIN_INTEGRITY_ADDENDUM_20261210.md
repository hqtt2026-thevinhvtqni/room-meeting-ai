# WP-CO-05 / R-04 — Task 4 Chain Integrity Addendum

- Owner: Ka
- Workstream: WP-CO-05, R-04, Task 4 — Crash Recovery & Durable Lease Reconciliation
- Date-Time: 2026-12-10
- Status: IMPLEMENTED; hosted CI pending; native Windows acceptance remains NOT RUN

## Finding

Source review found that `recover_after_restart()` appended `RECOVERY_FENCE` events using the materialized head's `last_event_hash` without first validating the persisted event history. A corrupted event chain could therefore be extended by a recovery event. The existing public `verify_chain()` detected tampering, but recovery did not enforce that validation.

## Remediation

1. Added a shared chain validator that checks the genesis predecessor, event hash, previous-hash linkage, contiguous sequence numbers, head sequence, and materialized head hash.
2. `verify_chain()` now uses the same validator and checks the head and event history from one database connection.
3. `recover_after_restart()` validates every nonterminal candidate lease inside the same `BEGIN IMMEDIATE` transaction before appending any recovery event.
4. Any invalid candidate raises `JournalError("lease_event_chain_invalid")`; the transaction rolls back as a whole. No automatic repair, truncation, or overwrite is attempted.

## Regression coverage

- Corrupt one candidate lease while another candidate remains valid; recovery must fail closed for the entire candidate set.
- Assert both materialized lease heads remain unchanged and no `RECOVERY_FENCE` event is appended.
- Assert the corrupted chain remains detectable.
- Assert a materialized head sequence mismatch fails verification.

## Evidence / commits

- Integrity enforcement: `1be2f44a1ee3f905d3878697dc12c2af67b971db`
- Regression tests: `8aa5023000995bb26ac0456a354014f6c4d0e710`

## Limits

This is hosted source/test evidence only. It does not prove SQLite media durability under power loss, anti-rollback authenticity, Windows LocalSystem deployment, ACL isolation, native process/Job Object reconciliation, or safe release. Native Windows acceptance and independent review remain required. Task 4 and all release gates remain open/blocked pending their existing evidence requirements.
