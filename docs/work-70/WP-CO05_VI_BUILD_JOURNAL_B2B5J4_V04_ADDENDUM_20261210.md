# WP-CO05 VI Build Journal — B2b.5J.4 Corrective Specification v0.4

Date: 2026-12-10
Workstream: W70 / WP-CO05 / Task 4 / R-04
Status: DOCUMENTATION DRAFT COMMITTED / SECURITY NOT ACCEPTED

## 1. Baseline and commits

- PR #100 branch: `work/wp-co05-r04-windows-broker-20261209`.
- Independent re-review report commit: `c72f0988be81b859f98acdcbe44f411c5f68c666`.
- Review report path: `docs/work-70/WP-CO-05_R04_MACHINE_TRUST_PROVISIONING_SPEC_REVIEW_V03_20261210.md`.
- v0.3 specification blob reviewed: `d899fd648037bb84d92e4f5e3ea9ccb91522d60e`.
- Corrective specification v0.4 commit: `cc14637917d26a7c1e357f06ff950cbe1a23a201`.
- v0.4 specification blob: `6dbaa8073487810895c45f268286b305fb37ac2b`.

## 2. B2b.5J.3 re-review findings

- FJ-01 HIGH: Job Object breakaway/nested-job and suspended assignment-before-resume semantics were incomplete.
- FJ-02 HIGH: local evidence, witness acknowledgment, lease release and Core Complete ordering/recovery were ambiguous.
- FJ-03 HIGH: a hash-only checkpoint cannot prove semantic truth of a Broker-signed event.
- FJ-04 MEDIUM: Lease capability ownership, handle inheritance/duplication/transfer/close and Broker crash semantics were underspecified.

The independent re-review report records evidence, risk, corrections and acceptance conditions.

## 3. v0.4 corrective content

Added normative §14 superseding less-specific earlier wording:
- Suspended process creation, Job Object assignment and membership verification before resume.
- KILL_ON_JOB_CLOSE, breakaway prohibition, nested-job policy and native LEASE-07…LEASE-09.
- Separate LOCAL_EVIDENCE_VERIFIED, CHECKPOINT_PENDING, EXTERNALLY_CHECKPOINTED and FINAL_EVIDENCE_ACCEPTED states.
- Explicit policy alternatives for lease release and witness acknowledgment; Core Complete timeout/recovery tests LEASE-10…LEASE-12.
- Hash-only checkpoint detection limits and independent semantic corroboration; EV-05…EV-06.
- Opaque process-local Lease capability ownership, non-inheritable handle policy, transfer/duplication restrictions and crash semantics; LEASE-13…LEASE-14.
- Updated test-family traceability and explicit no-PASS-by-specification rule.

## 4. Validation and limitations

- Documentation-only update. No source/runtime code changed.
- This commit is not a dedicated Markdown semantic test and does not establish PASS-CI or PASS-NATIVE.
- Native Windows 10 build 19045 acceptance remains NOT RUN.
- No owner-controlled Trust Anchor or P-01…P-10 provisioning decisions were invented or applied.
- Independent re-review of v0.4 remains NOT RUN; owner approval remains NOT RECORDED.

## 5. Gates / non-actions

- Layer A: IN PROGRESS pending independent v0.4 review and owner approval.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.
- No PC, service, account, privilege, ACL, registry, TPM, key, root, deployment or production configuration changed.

[KÝ: XU | COORDINATOR]
