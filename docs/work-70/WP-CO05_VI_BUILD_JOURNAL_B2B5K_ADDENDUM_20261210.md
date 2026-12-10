# WP-CO-05 / R-04 — VI Build Journal B2b.5K Addendum

Date: 2026-12-10  
Task: B2b.5K — Trust Bootstrap Implementation Feasibility Audit  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`  
Audit report: `docs/work-70/WP-CO-05_R04_TRUST_BOOTSTRAP_IMPLEMENTATION_FEASIBILITY_AUDIT_20261210.md`  
Report commit: `95aae3698db309ad4dea5bdacae34b841ab7c58c`

## 1. Objective

Assess the feasibility and dependencies for machine trust bootstrap on Windows 10 build 19045 without selecting/provisioning a trust anchor or changing the machine.

## 2. Work completed

- Reconciled P-01…P-10 into mandatory, conditional-by-function and target-native acceptance dependencies.
- Compared TPM-backed key/protected state, DPAPI Machine Scope and external/HSM at the level of security properties, provisioning, rotation, revocation, recovery, anti-rollback and compromised-Broker residual risk.
- Defined cryptographic envelope and known-answer test requirements without selecting a production algorithm, key, certificate or signer.
- Separated P-03 protected anti-rollback state from P-10 trusted time/freshness; specified their independent failure modes and combined reboot/offline/restore tests.
- Defined conceptual trust-bootstrap provider order, typed failure behavior and prohibition on caller-supplied callbacks/allowlists/paths/timestamps/token handles as trust roots.
- Reconciled OS token provenance and IPC peer authentication prerequisites.
- Recommended S1 as a non-authoritative contract/test-harness slice only; no production capability may be minted in S1.

## 3. Evidence and implementation status

- Feasibility audit report created in commit `95aae3698db309ad4dea5bdacae34b841ab7c58c`.
- This journal addendum records design findings only. No runtime source or tests were added in B2b.5K.
- No TPM/DPAPI/HSM calls, key generation, certificate creation, machine enrollment, service/account/privilege/ACL/registry changes, native runner execution, deployment, merge or gate change occurred.
- No PASS is claimed for trust bootstrap or native acceptance.

## 4. Findings / decision

1. P-01…P-05 are foundational prerequisites; P-06…P-08 are protected-resource/evidence prerequisites; P-09 is required for Layer C; P-10 is mandatory before any time-dependent Layer B decision is enabled.
2. TPM non-exportability does not prevent an authorized compromised Broker from invoking a signing operation. DPAPI Machine Scope does not provide a per-service trust boundary or anti-rollback. HSM capability is provider-specific and is not automatically semantic corroboration.
3. P-03 and P-10 are separate: monotonic freshness/rollback state does not establish trusted wall-clock time; trusted time does not prevent policy/evidence rollback.
4. A hash-only witness can retain/check a chain head but cannot prove a Broker assertion was true. Semantic corroboration requires independent Core and W10 facts.
5. S1 may test provider ordering and fail-closed semantics using test-only fake providers, but cannot produce a production `VerifiedMachinePolicy` capability.

## 5. Status and gates

- B2b.5K feasibility audit: COMPLETE.
- B2b.5K-S1: RECOMMENDED / NOT STARTED.
- Trust Anchor: NOT SELECTED.
- P-01…P-10: OWNER-CONTROLLED; not fully approved/provisioned.
- Layer A: IN PROGRESS; independent reviewer approval and owner approval NOT RECORDED.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 HTTP gate: CLOSED / HTTP 503.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

## 6. Next action

Proceed with B2b.5K-S1 only as non-authoritative typed contracts and deterministic tests after review of this feasibility report. Keep all production trust providers, privileged runner, native acceptance and execution gates disabled until owner-controlled provisioning and separate authorization exist.

[KÝ: VI | COORDINATOR]
