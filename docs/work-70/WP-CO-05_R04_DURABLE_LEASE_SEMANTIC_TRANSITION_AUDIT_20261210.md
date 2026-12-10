# WP-CO-05 / R-04 — Durable Lease Journal Semantic Transition Audit

Date: 2026-12-10
Task: 4 — Crash Recovery & Durable Lease Reconciliation
Scope: `execution_host/r04_durable_lease_journal.py` and its regression suite
Disposition: SOURCE CORRECTION COMMITTED; CI NOT YET VERIFIED

## Finding TJ-01 — Event-chain verification did not enforce the lease state machine

Severity: HIGH (recovery integrity)
Status: CORRECTED IN SOURCE; CI PENDING

### Evidence before correction

The journal's `_chain_is_valid()` checked:
- contiguous sequence numbers;
- previous-hash linkage and event digest;
- genesis structure;
- generation progression for recovery fences;
- final materialized head sequence, state, generation and hash.

It did not require each non-genesis event's `(state_before, event_type, state_after)` tuple to be a legal transition. A stored event could therefore describe an impossible transition, have its unkeyed SHA-256 recomputed, and have the materialized head updated to match; the chain validator would accept the internally consistent but semantically invalid history.

The same gap affected restart recovery because recovery relies on this validator before adding a recovery fence.

### Correction

- Promoted the legal event transition map to a shared class-level contract used by both `transition()` and chain verification.
- Chain verification now validates every non-genesis event against the exact allowed state transition.
- Recovery fences are accepted only from the defined nonterminal states (ACTIVE, FINALIZING, FINALIZED, REVOKING), must increment generation exactly once, and must end in UNKNOWN.
- No automatic repair, release, resume, or redispatch was added.

### Regression

Added a test that:
1. creates a valid lease and a valid USE event;
2. changes the stored event to an impossible ACTIVE → RELEASED transition;
3. recomputes the unkeyed event digest and updates the materialized head consistently;
4. asserts `verify_chain()` rejects the history and `recover_after_restart()` fails closed.

This test is specifically intended to prove semantic validation, not cryptographic authenticity.

### Commits

- Source: `f1e31bcac7fce91d5bdbcf02bbd9fae63d742d6e`
- Regression: `914625fb07bfa93d3e6c338cb45c90879fa31e15`

### Limits

The journal remains a non-authoritative reference implementation. Unkeyed hashes do not provide authenticity or anti-rollback against an actor able to rewrite the database and recompute hashes. This correction validates the state-machine semantics of the stored event history; it does not establish OS identity, Broker IPC, Job Object state, handle ownership, LocalSystem behavior, or safe lease release.

### Gate disposition

- Source and test commits: PRESENT.
- CI for the new head: NOT YET READ BACK; no PASS-CI claimed.
- Native Windows 10 build 19045: NOT RUN.
- Layer A: IN PROGRESS.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Trust Anchor: NOT SELECTED.
- Privileged runner: INERT / EXIT 90.
- W14 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.
- No PC, service, account, privilege, ACL, registry, TPM, key, root, deployment, merge or production configuration changed.

## Additional finding TJ-02 — Event payload canonicalization was not checked

Severity: MEDIUM (journal input integrity)
Status: CORRECTED IN SOURCE; CI PENDING

The chain verifier previously hashed the stored `payload_json` string but did not parse every non-genesis payload or require it to be a canonical JSON object. A malformed or noncanonical payload could be rehashed and accepted as part of an otherwise consistent history.

Correction:
- Every event payload must parse as a JSON object.
- Its serialized form must exactly equal the journal's canonical sorted-key, compact JSON representation.
- Parsing, serialization or digest errors fail verification rather than escaping as an unhandled exception.

Regression:
- Added a test that replaces a valid event payload with invalid JSON, recomputes the unkeyed event digest, updates the materialized head, and requires verification and restart recovery to fail closed.

Commits:
- Source: `e4695b93aced65b0b5e215b766bf09108e871687`
- Regression: `37696e137336d23a421ead7d87ea5caceb4342c2`

This remains a reference-journal consistency check, not cryptographic authenticity or anti-rollback.

## Verification update — CI #326

Workflow: `W14 R-04 HTTP Gate Regression`
Run: `48503120095`
Test/source head included in this run: `36db45242c9b8537da31bdc7c029fd1abd354a5a`

- Ubuntu Python 3.12: SUCCESS — 299 passed, 10 skipped.
- Windows Python 3.12 hosted runner: SUCCESS — 300 passed, 9 skipped.
- Windows PowerShell JUnit gate synthetic fixtures: SUCCESS.
- Privileged acceptance runner fail-closed checks: SUCCESS.
- Windows PowerShell acceptance-script parse: SUCCESS.

The Windows hosted runner is not a LocalSystem acceptance host. These results establish PASS-CI for the named workflow and test commit only. They do not establish LocalSystem ACL provisioning, native Job Object/handle behavior, trust-anchor provisioning, external witness integration, or Windows 10 build 19045 PASS-NATIVE.

## Final verification disposition

- TJ-01 semantic transition validation: SOURCE + REGRESSION CI-VERIFIED.
- TJ-02 canonical JSON event payload validation: SOURCE + REGRESSION CI-VERIFIED.
- CI #326 / run `48503120095`: Ubuntu 299 passed / 10 skipped; Windows 300 passed / 9 skipped.
- Native Windows 10 build 19045 acceptance: NOT RUN.
- Layer A: IN PROGRESS; independent reviewer and owner approvals remain NOT RECORDED.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Trust Anchor: NOT SELECTED.
- Privileged runner: INERT / EXIT 90.
- W14 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.
