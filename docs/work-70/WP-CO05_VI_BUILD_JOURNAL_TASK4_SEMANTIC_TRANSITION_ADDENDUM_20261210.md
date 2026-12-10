# WP-CO05 VI Build Journal — Task 4 Semantic Lease-Transition Validation

Date: 2026-12-10
Workstream: W70 / WP-CO05 / Task 4 / R-04

## Finding and correction

Source review found that durable lease event-chain validation checked hashes, sequence, generation and materialized-head consistency, but did not validate each event against the legal lease state machine. A rehashed but semantically impossible event could therefore be accepted by the reference validator and then carried into restart recovery.

The correction centralizes the allowed transition map and applies it to both normal writes and historical chain verification. Recovery fences are limited to ACTIVE, FINALIZING, FINALIZED and REVOKING and must advance generation exactly once into UNKNOWN.

## Evidence

- Audit: `docs/work-70/WP-CO-05_R04_DURABLE_LEASE_SEMANTIC_TRANSITION_AUDIT_20261210.md`
- Source commit: `f1e31bcac7fce91d5bdbcf02bbd9fae63d742d6e`
- Regression commit: `914625fb07bfa93d3e6c338cb45c90879fa31e15`
- New regression recomputes the unkeyed event digest after injecting an illegal transition and requires verification and recovery to fail closed.

## Verification and limitations

CI for the new branch head has not yet been read back. No PASS-CI is claimed. Native Windows 10 build 19045 acceptance remains NOT RUN. The journal remains non-authoritative; this correction does not add cryptographic authenticity, anti-rollback, OS-derived peer authentication, Job Object inspection, native handle control, or lease release.

## Gates / non-actions

- Layer A: IN PROGRESS.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Trust Anchor: NOT SELECTED.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.
- No PC, service, account, privilege, ACL, registry, TPM, key, root, deployment, merge or production configuration changed.

[KÝ: XU | COORDINATOR]

## Additional hardening — canonical event payloads

A second source review found that event payload strings were hashed but not parsed/canonicalized during historical verification. The verifier now requires each payload to be a canonical JSON object and fails closed on malformed/noncanonical data or digest serialization errors.

- Source commit: `e4695b93aced65b0b5e215b766bf09108e871687`
- Regression commit: `37696e137336d23a421ead7d87ea5caceb4342c2`
- CI for the resulting head: NOT YET READ BACK; no PASS-CI claimed.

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
