# WP-CO-05 R-04 — B2b.5K-S1 Non-Authoritative Bootstrap Contract Implementation Report

Date: 2026-12-10  
Status: SOURCE + HOSTED REGRESSION PASS / NON-AUTHORITATIVE ONLY  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`  
Feasibility audit: `WP-CO-05_R04_TRUST_BOOTSTRAP_IMPLEMENTATION_FEASIBILITY_AUDIT_20261210.md`

## 1. Objective

Implement the smallest safe slice from B2b.5K: a deterministic, non-authoritative contract-completeness classifier and tests. This slice must not authenticate policy, invoke machine trust providers, inspect OS identity, read time, access protected storage, perform cryptography, or mint a capability.

## 2. Files changed

- `execution_host/r04_bootstrap_contract.py`
- `tests/test_w14_r04_bootstrap_contract.py`
- `.github/workflows/w14-r04-http-gate.yml` — add the new test file to the existing R-04 regression command.

## 3. Implemented behavior

The module defines:
- A fixed conceptual provider ordering for machine enrollment, protected bootstrap root, pinned policy reader, trust anchor, signature verifier, trusted time, protected state, revocation, OS identity, pinned resource verifier and capability-issuer review boundary.
- Typed provider states: AVAILABLE, UNAVAILABLE, STALE, INVALID, MISMATCH and UNKNOWN.
- A pure completeness classifier that rejects missing, duplicate, unknown and non-AVAILABLE provider observations.
- A result state of either BLOCKED or COMPLETE_FOR_REVIEW_NOT_AUTHORITY.

The result object contains no trusted-policy field, no capability and no authorization method. Even if every synthetic observation is AVAILABLE, the result is only a review-readiness statement. It does not prove that observations came from authenticated providers.

## 4. Explicit security boundaries

This module:
- performs no filesystem, registry, network, clock, TPM, DPAPI, HSM, Windows token, process, IPC, cryptographic or service operation;
- accepts no verifier callback, signer allowlist, key path, machine identity, role SID, token HANDLE or timestamp as a trust root;
- does not implement any production provider;
- does not return or construct `VerifiedMachinePolicy`;
- cannot open the W14 R-04 gate or G1.

The provider observations are ordinary caller-created data and are deliberately untrusted. The classifier is useful only for deterministic contract tests and review completeness.

## 5. Tests

Added tests cover:
1. All synthetic provider observations AVAILABLE → COMPLETE_FOR_REVIEW_NOT_AUTHORITY only.
2. Each non-AVAILABLE state → BLOCKED.
3. Missing provider → BLOCKED.
4. Unknown provider → BLOCKED.
5. Duplicate provider → BLOCKED.
6. Untyped observation → rejected.
7. Caller string instead of typed provider enum → rejected.

The test asserts that the result has no capability or verified-policy attribute.

## 6. CI evidence

Workflow run: `48479109272` (R-04 HTTP Gate Regression), triggered by push to the PR branch at source/test/workflow commit `70d10bc935b46b00ed8fdf28eb0070603d982e54`.

- Windows Python 3.12: **191 passed, 9 skipped**, job SUCCESS.
- Ubuntu Python 3.12: **190 passed, 10 skipped**, job SUCCESS.
- Windows PowerShell acceptance-runner parse: SUCCESS.
- Synthetic JUnit gate tests: SUCCESS.
- Inert privileged-runner fail-closed regression: SUCCESS.

The skipped tests include identity/native-gated cases. Hosted Windows is not the authorized target Windows 10 build 19045 LocalSystem acceptance environment. CI PASS applies only to the named regression suite and does not establish machine trust, native ACL/token semantics or R-04 completion.

## 7. Status and next gate

- B2b.5K feasibility audit: COMPLETE.
- B2b.5K-S1 contract classifier: IMPLEMENTED.
- B2b.5K-S1 hosted regression: PASS.
- Real trust providers: NOT IMPLEMENTED.
- Trust Anchor: NOT SELECTED.
- P-01…P-10: OWNER-CONTROLLED / NOT FULLY APPROVED OR PROVISIONED.
- Layer A: IN PROGRESS.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 HTTP gate: CLOSED / HTTP 503.
- G1: CLOSED.

Next safe work is source review of the S1 contract and, if accepted, additional pure tests for provider dependency/freshness state combinations. No real provider integration is authorized by this slice.

## 8. Non-actions

No machine, TPM, DPAPI, HSM, key, certificate, account, service, privilege, ACL, registry, protected root, local deployment, native runner, W14 gate, G1 or PR merge was changed.

[KÝ: VI | COORDINATOR]
