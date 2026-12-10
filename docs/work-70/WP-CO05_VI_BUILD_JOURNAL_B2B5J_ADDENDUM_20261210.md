# WP-CO05 VI Build Journal — B2b.5J Addendum

Date: 2026-12-10  
Parent journal: WP-CO05_VI_BUILD_JOURNAL_20261209.md  
Workstream: W70 / WP-CO05 / Task 4 / R-04  
Author role: VI | CODER  
Status: DOCUMENTATION DRAFT COMMITTED / SECURITY NOT ACCEPTED

## 1. Source baseline and PR state

- Repository: hqtt2026-thevinhvtqni/room-meeting-ai
- PR #100: OPEN / DRAFT / UNMERGED.
- Base: work/wp-co05-r04-snapshot-materializer-20261209.
- Head branch: work/wp-co05-r04-windows-broker-20261209.
- Pre-change PR head: 851d96f0d25791620b022a901548e9693d9b2d31.
- B2b.5J specification commit: 6fb61596e4aa1466f16b80ef92f7f846b232207b.
- Specification path: docs/work-70/WP-CO-05_R04_MACHINE_TRUST_PROVISIONING_SPECIFICATION_20261210.md.
- Readback blob SHA: 7407ed54736c1fdaa4684654467d15a4b402c3bf.

## 2. Work completed

Created B2b.5J consolidated specification v0.2. It includes:

1. Threat model for compromised Worker, compromised W14, ordinary Windows user and compromised Local Administrator. Local Administrator is explicitly outside the current prevention scope; external detection/quarantine is required and detection is not prevention.
2. TPM, DPAPI Machine Scope and HSM comparison without selecting or provisioning a technology.
3. Owner-controlled provisioning inputs P-01 through P-09 and a hard rule: absent Trust Anchor/provisioning decision means Layer B BLOCKED; documentation status cannot be described as PASS-SECURITY.
4. Workspace negative tests WS-01 through WS-04, including token evidence, handle-relative traversal, reparse/junction substitution, pre-existing writable handles, share-mode limitations and seal-to-open TOCTOU.
5. Evidence requirements EV-01 through EV-03, including finalization/write-right revocation, hash chain, independent anti-truncation checkpoint, non-exportable signing key and authorized-use boundary.
6. Broker authentication tests AUTH-01 through AUTH-06 covering TokenUser SID, token type/level, groups/restricting SIDs, privileges, IPC peer/process binding, replay and Broker-only authority.
7. Recovery tests REC-01 through REC-07, explicit UNKNOWN state, human reconciliation and no automatic redispatch.
8. Task 3 evidence references and an explicit list of Task 4 properties Task 3 did not prove.
9. Traceability matrix, PASS-DOCUMENTATION / PASS-CI / PASS-NATIVE / BLOCKED / NOT RUN semantics, source gap table and implementation sequence.

## 3. Technical clarifications preserved

- FILE_FLAG_OPEN_REPARSE_POINT on CreateFile does not prove no-reparse traversal of every ancestor.
- Handle-relative NtCreateFile traversal with OBJ_DONT_REPARSE and per-handle identity checks is required where applicable.
- Omitting FILE_SHARE_DELETE prevents some later delete/rename opens while the handle is held; it does not revoke pre-existing handles or alone prevent writes.
- A hash chain and Broker signature alone do not prevent tail truncation or rollback.
- A monotonic counter detects sequence rollback but does not retain deleted event content; an independently retained checkpoint/witness is required.
- A non-exportable key does not prevent a compromised authorized Broker from invoking signing. Signing use must be identity- and purpose-authorized.
- At-most-once control-plane dispatch does not prove an external side effect occurred only once; destination reconciliation/idempotency is required.

## 4. CI evidence

- Push workflow run: 48475508017, run number 220, workflow W14 R-04 HTTP Gate Regression.
- Exact tested head: 6fb61596e4aa1466f16b80ef92f7f846b232207b.
- Workflow has Ubuntu and Windows Python 3.12 jobs.
- At journal creation/readback, Ubuntu job completed SUCCESS; Windows job was still IN_PROGRESS.
- Workflow scope is the existing R-04 regression suite, PowerShell parser, synthetic JUnit gate and disabled-runner fail-closed checks. It is not a dedicated test of the new Markdown specification and is not native Win10 19045 acceptance.
- Refresh the run before recording final CI disposition.

## 5. Current disposition

- B2b.5J document: v0.2 committed; documentation draft, not yet independently reviewed/accepted.
- Trust Anchor: NOT SELECTED; no key or trust material created.
- Layer B: BLOCKED.
- Native Win10 build 19045 acceptance: NOT RUN.
- Privileged runner: remains inert/fail-closed.
- W14 R-04 HTTP 503: remains closed.
- G1: CLOSED.
- PR #100: remains OPEN / DRAFT / UNMERGED.
- No PC, service, account, privilege, ACL, registry, TPM, root or production configuration changed.

[KÝ: VI | CODER]
