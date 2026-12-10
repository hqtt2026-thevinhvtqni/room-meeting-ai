# WP-CO-05 / R-04 — VI Build Journal B2b.5M Addendum

Date: 2026-12-10  
Task: B2b.5M — Broker IPC Contract & Capability Lifecycle Design  
Parent: PR #100 / work/wp-co05-r04-windows-broker-20261209

## 1. Baseline and authority

Continued from B2b.5L on the existing PR branch. B2b.5L identified raw HANDLE exports, caller-supplied HANDLE/token/descriptor inputs and missing IPC peer provenance. The B2b.5L decision remains controlling: do not disguise a raw integer HANDLE with a Python wrapper and call it a capability.

## 2. Changes

- Added `execution_host/r04_broker_ipc_contract.py` (commit `87cc4c03832ebecba2607dfbc1ece3b01f5fa6c2`).
- Added `tests/test_w14_r04_broker_ipc_contract.py` (commit `8e2639b9f95ef94720b713492bab7159e31de714`).
- Updated the R-04 regression workflow to include the new pure tests (commit `a6c1b0e1510776db9d9236676a3f804a24af2ea6`).
- Added B2b.5M design report: `docs/work-70/WP-CO-05_R04_BROKER_IPC_CAPABILITY_LIFECYCLE_DESIGN_20261210.md`.

## 3. Contract boundaries

The new module is intentionally non-authoritative. It validates request shape, sequence/nonce replay, immutable Grant/Execution/policy-epoch binding, claimed W14 peer identity, operation allowlist and deterministic lifecycle transitions. It does not perform OS authentication, crypto, I/O, IPC, HANDLE operations, clock access or capability issuance.

The release transition requires four modeled predicates: evidence sealed, every writer HANDLE closed, Job Object termination proven and durable release record committed. The values are supplied only to a pure test model; production must independently derive each fact from trusted Broker/native evidence.

Recovery enters UNKNOWN. PID disappearance, Broker restart or lost IPC never imply release.

## 4. Test coverage

Added tests for valid lifecycle, incomplete release denial, sequence/nonce replay, Grant/Execution/epoch substitution, peer substitution/PID reuse, Broker/W14 identity collision, UNKNOWN recovery, illegal transitions, allowlist validation and absence of native authority primitives.

Hosted CI run **48480327424** (run #248) was read back. Ubuntu test step SUCCESS; Windows test step SUCCESS; Windows PowerShell parser, synthetic JUnit gate and inert-runner fail-closed checks SUCCESS. At the last readback the Windows job was still completing post-job cleanup, so the overall workflow had not yet reported a terminal conclusion. No local or privileged native Windows acceptance is claimed.

## 5. Non-actions and status

No Named Pipe or service was opened; no native HANDLE/token/Job Object operation was performed; no machine/account/privilege/ACL/registry/TPM/DPAPI/HSM/key/certificate/deployment change was made.

Layer A IN PROGRESS; Layer B BLOCKED; Layer C NOT RUN; privileged runner INERT / EXIT 90; W14 R-04 HTTP 503 CLOSED; G1 CLOSED; PR #100 remains DRAFT and UNMERGED.

[KÝ: VI | COORDINATOR]
