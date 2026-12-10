# WP-CO-05 R-04 — v0.4 Cross-Document Consistency Audit (B2b.5J.5)

Date: 2026-12-10
Reviewed artifact: Machine Trust Provisioning Specification v0.4
Reviewed blob: `c39effe8b4ffdfa47e3fc90a87fdc89b826480a2`
Branch: `work/wp-co05-r04-windows-broker-20261209`
Review type: Coordinator cross-document/source consistency audit; NOT an independent approval by a separate reviewer.
Disposition: CORRECTIVE REVISION REQUIRED

## 1. Evidence reviewed

- Full v0.4 specification readback at the exact blob above.
- Workflow #232 / run `48477176498`: Ubuntu SUCCESS and Windows SUCCESS. This is the existing R-04 HTTP gate regression workflow, not dedicated execution of LEASE-07…LEASE-14 or EV-05…EV-06, and not native Win10 build 19045 acceptance.
- PR #100 metadata: OPEN / DRAFT / UNMERGED.
- Previously audited source baseline and limitations retained: ACL, ancestor walker, handle namespace and evidence-root modules are primitives; no integrated authenticated Broker/Lease/Job Object capability is proven.

## 2. Correctly incorporated in v0.4

The v0.4 normative additions correctly address the four previous findings at design level:
- Suspended launch, assignment-before-resume, breakaway prohibition and nested-job policy.
- Separate local evidence, checkpoint pending, externally checkpointed and final acceptance states.
- Explicit limitation of hash-only witness semantics.
- Opaque Lease capability and handle lifecycle requirements.

These remain requirements only. No corresponding new native test has been run.

## 3. Findings

### V45-01 — Stale current-disposition text contradicts v0.4 normative scope
Severity: HIGH (document acceptance integrity)
Status: MUST FIX.

Evidence:
- §13 says only LEASE-01…LEASE-06 and EV-02/EV-04 state descriptions; it does not include LEASE-07…LEASE-14 and EV-05…EV-06.
- §14.5 and §14.6 explicitly extend the families to LEASE-01…LEASE-14 and EV-01…EV-06.
- §13 also describes the current document as pending independent re-review, but does not identify the exact final v0.4 blob or its current review disposition.

Risk:
Readers using the summary/current disposition may believe newer requirements are absent or may use obsolete acceptance scope. The same artifact gives two different descriptions of what has been specified.

Correction:
Replace §13 with a superseding status summary that names v0.4 blob, LEASE-01…LEASE-14, EV-01…EV-06, AUTH and REC status, CI scope, native status, Layer A/B/C, P-01…P-10 and gate states. Do not claim independent approval; record separate reviewer/owner approval as NOT RECORDED until actually supplied.

### V45-02 — Main traceability matrix remains stale
Severity: HIGH (test coverage traceability)
Status: MUST FIX.

Evidence:
- §8 table still lists Workspace Lease / Job Object as LEASE-01…LEASE-06 and Evidence as EV-01…EV-04.
- §14.5 says the families are LEASE-01…LEASE-14 and EV-01…EV-06 and adds a second table for the new IDs.
- The new table does not fully replace the old matrix's minimum evidence and CI/native proof columns for all new IDs.

Risk:
A test planner or release reviewer relying on §8 may omit the new native and external-verifier tests. Duplicate traceability tables can drift again.

Correction:
Update §8 as the single authoritative traceability matrix, incorporating all new IDs and distinguishing CI, integration, native Win10, cryptographic witness and semantic verifier evidence. §14.5 should refer to §8 rather than maintain a parallel list, or explicitly mark its table as an additive delta.

### V45-03 — P-10 is omitted from Layer B gate in §9.1
Severity: HIGH (gate consistency)
Status: MUST FIX.

Evidence:
- §5 lists P-10 as trusted time and anti-clock-rollback input, NOT APPROVED.
- §4.2 requires fail-closed trusted time for policy validity, signer validity, revocation freshness and evidence ordering.
- §14.6 says Layer B requires approved/provisioned P-01…P-10 as applicable.
- §9.1 still states Layer B is blocked until P-01 through P-08 are approved/provisioned.

Risk:
The primary gate summary can be read as permitting Layer B to proceed without the time-trust input that other sections make mandatory for time-dependent policy decisions.

Correction:
Make the gate conditional and explicit: P-01…P-08 plus P-10 are required for every Layer B function that relies on policy validity, signer validity, revocation freshness, evidence ordering or checkpoint freshness; any documented P-10 exception must disable those time-dependent functions and remain fail-closed. P-09 remains a separate Layer C native-host prerequisite.

### V45-04 — Independent review status must distinguish internal consistency audit from external approval
Severity: MEDIUM (governance)
Status: MUST FIX in status records.

Evidence:
- §4.3 requires a reviewer who did not author the reviewed revision and a separate owner approval.
- This review was performed by the coordinating assistant using repository readback; it is not evidence of a separate reviewer identity or owner approval.

Risk:
Calling this audit an independent approval would violate the specification's own governance rule.

Correction:
Label B2b.5J.5 as coordinator consistency audit only. Set independent reviewer approval and owner approval to NOT RECORDED. Do not set Layer A PASS-DOCUMENTATION.

## 4. Workflow #232 disposition

- Run: `48477176498`.
- Ubuntu: SUCCESS.
- Windows: SUCCESS.
- Scope: existing R-04 HTTP gate regression workflow.
- It does not execute the new native LEASE-07…LEASE-09 / LEASE-13…LEASE-14 tests or external EV-05/EV-06 tests.
- It does not establish native Windows 10 build 19045 acceptance.
- Therefore report only PASS-CI for the named existing regression workflow at its tested commit, not PASS-CI for the new requirements and not PASS-NATIVE.

## 5. Required correction

Documentation-only v0.5 should:
1. Replace stale §13 status.
2. Make §8 the authoritative complete traceability matrix.
3. Align §9.1 Layer B gating with P-10 and §14.6.
4. Record this as a coordinator audit, not independent approval.
5. Preserve all security gates and non-actions.

## 6. Disposition

- B2b.5J.5 coordinator consistency audit: COMPLETE.
- v0.4: NOT ACCEPTED as final internally consistent documentation due V45-01…V45-04.
- v0.5: corrective documentation revision required.
- Separate independent reviewer approval: NOT RECORDED.
- Owner approval: NOT RECORDED.
- Layer A: IN PROGRESS.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Trust Anchor: NOT SELECTED.
- Native Win10 build 19045 acceptance: NOT RUN.
- Privileged runner: INERT / EXIT 90.
- W14 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.
- No source runtime, PC, service, account, privilege, ACL, registry, TPM, key, root or production configuration changed.

