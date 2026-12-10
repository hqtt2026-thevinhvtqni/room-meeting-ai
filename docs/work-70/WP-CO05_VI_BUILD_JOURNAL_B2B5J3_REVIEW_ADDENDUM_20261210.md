# WP-CO05 VI Build Journal — B2b.5J.3 Independent Re-review Addendum

Date: 2026-12-10
Workstream: W70 / WP-CO05 / Task 4 / R-04
Status: REVIEW COMPLETE / CORRECTIVE REVISION REQUIRED
Review role: Xu / coordinating technical reviewer

## 1. Reviewed specification baseline

- PR #100, branch `work/wp-co05-r04-windows-broker-20261209`.
- Specification: `docs/work-70/WP-CO-05_R04_MACHINE_TRUST_PROVISIONING_SPECIFICATION_20261210.md`.
- Specification blob SHA: `d899fd648037bb84d92e4f5e3ea9ccb91522d60e`.
- v0.3 readback confirms prior review findings F-01…F-04 were incorporated at documentation level.
- Source readback confirmed the ACL, ancestor walker, handle-relative namespace and evidence-root modules remain low-level primitives, not an integrated authenticated Broker/Lease/Job Object boundary.

## 2. Review report

Created:
`docs/work-70/WP-CO-05_R04_MACHINE_TRUST_PROVISIONING_SPEC_REVIEW_V03_20261210.md`

Review commit:
`c72f0988be81b859f98acdcbe44f411c5f68c666`

The report records four findings:
- FJ-01 HIGH — Job Object process escape/breakaway and suspended assignment semantics are not fully specified.
- FJ-02 HIGH — Lease release, external witness acknowledgment, and Core Complete ordering/recovery are ambiguous.
- FJ-03 HIGH — A hash-only external checkpoint cannot detect a semantically false but correctly signed Broker event; independent semantic corroboration or explicit residual classification is required.
- FJ-04 MEDIUM — Lease capability handle ownership, inheritance, duplication, transfer, close and Broker-crash semantics need an explicit contract.

## 3. Corrective decision

- v0.3 is NOT accepted as PASS-DOCUMENTATION.
- Required next revision: documentation-only v0.4 addressing FJ-01…FJ-04.
- Do not begin Trust Anchor implementation before owner-controlled P-01…P-10 decisions are approved.
- No source code changes were made.

## 4. Gates / non-actions

- Layer A: IN PROGRESS.
- Layer B: BLOCKED.
- Layer C / native Win10 build 19045: NOT RUN.
- Privileged acceptance runner: INERT / EXIT 90.
- W14 R-04 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.
- No PC, service, account, privilege, ACL, registry, TPM, key, protected root or production configuration changed.

[KÝ: XU | COORDINATOR]
