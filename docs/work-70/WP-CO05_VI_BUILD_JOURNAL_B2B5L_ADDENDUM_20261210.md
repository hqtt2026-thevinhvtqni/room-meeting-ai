# WP-CO-05 / R-04 — VI Build Journal B2b.5L Addendum

Date: 2026-12-10  
Task: B2b.5L — Trust Provider Boundary & Capability Security Review  
Parent: PR #100 / work/wp-co05-r04-windows-broker-20261209  
Report: docs/work-70/WP-CO-05_R04_TRUST_PROVIDER_BOUNDARY_CAPABILITY_SECURITY_REVIEW_20261210.md  
Report commit: 5053e690b7d04fec1f790bc5c0b70931e185abf8

## 1. Source reviewed

- execution_host/r04_evidence_root.py — blob afc39e0e270575624163d7f0a6135423017ce69f.
- execution_host/r04_evidence_writer.py — blob 1e1b750cc336b6cc2e1c2b04e5f8e4ea20bda39d.
- execution_host/windows_ancestor_walker.py — blob 3d7b831b98aa008738ec00128e68aa1ae4b1b204.
- tests/test_w14_r04_evidence_root.py — blob 8f3c60936aa04272bbb9a671c2db0f923ce3470e.
- Machine Trust Provisioning Specification v0.5 — blob 2aebfb83fd9ca9099a67942c69eb67d0c9a6556c.

## 2. Findings

1. VerifiedEvidenceRoot.directory_handle exports the writer HANDLE as a Python integer. close() zeros only the internal field; copied values remain outside the wrapper's control.
2. TrustedAncestorChain exposes the raw handle tuple and leaf_handle.
3. Evidence writer APIs accept raw integer HANDLE values and caller-supplied security descriptor bytes.
4. Evidence-root opening accepts caller-supplied Broker/W14/Worker token HANDLEs; role provenance and IPC peer binding remain unimplemented.
5. Current test suite explicitly asserts the public raw writer HANDLE value.
6. Python object encapsulation or a random identifier alone cannot create an OS-enforced capability boundary against arbitrary code in the same Broker process.

## 3. Decision

Do not implement a production capability as a Python wrapper around raw HANDLE integers. The production boundary must be an authenticated Broker process that retains native handles and exposes only constrained operations over authenticated IPC. Capability requests must bind to process creation identity, machine/policy epoch, Grant/Execution/nonce, resource identity and Job Object state. HANDLE inheritance, duplication, close and crash recovery require explicit OS-level controls and native target-build tests.

Recommended next task B2b.5M: design the IPC operation schema, capability lifecycle state machine, handle ownership matrix and pure negative protocol tests. No actual named pipe, service, token creation, HANDLE duplication or privileged machine operation in that slice.

## 4. Verification

This was a read-only source/design audit. No runtime source or tests were modified. No new CI run was required or claimed for this documentation-only change. Prior CI #236 remains the evidence for B2b.5K-S1 only and does not test capability security.

## 5. Status

- B2b.5L source review: COMPLETE.
- Opaque Broker capability: NOT IMPLEMENTED.
- Authenticated IPC peer/process binding: NOT IMPLEMENTED.
- Token provenance: BLOCKED.
- Raw HANDLE APIs: SOURCE-STAGE ONLY / NOT PRODUCTION.
- Evidence immutability: NOT ESTABLISHED.
- Layer A: IN PROGRESS.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 HTTP gate: CLOSED / HTTP 503.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

## 6. Non-actions

No machine, service, account, privilege, ACL, registry, TPM, DPAPI, HSM, key, certificate, protected root, deployment, native runner, W14 gate, G1 or PR merge was changed.

[KÝ: VI | COORDINATOR]
