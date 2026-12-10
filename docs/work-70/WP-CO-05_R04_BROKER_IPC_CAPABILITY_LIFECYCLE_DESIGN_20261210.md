# WP-CO-05 R-04 — Broker IPC Contract & Capability Lifecycle Design (B2b.5M)

Date: 2026-12-10  
Status: PURE CONTRACT HARDENED / CI #284–#290 SUCCESS / NO IPC OR OS AUTHORITY  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`  
Predecessor: B2b.5L Trust Provider Boundary & Capability Security Review

## 1. Decision

B2b.5M implements only a deterministic, non-authoritative protocol contract and lifecycle state model. It does not create an OS capability, authenticate a peer, or establish that any caller-supplied identity is true.

The Broker remains the intended sole owner of native HANDLEs. W14 and Worker must never receive HANDLE values. A future authenticated Broker IPC endpoint may expose narrowly scoped operations only after native peer authentication and machine trust are separately implemented and accepted.

## 2. Implemented files

- `execution_host/r04_broker_ipc_contract.py`
- `tests/test_w14_r04_broker_ipc_contract.py`
- `.github/workflows/w14-r04-http-gate.yml` — include the pure contract tests in the existing Ubuntu/Windows regression command.

Commits:
- Contract: `87cc4c03832ebecba2607dfbc1ece3b01f5fa6c2`
- Tests: `8e2639b9f95ef94720b713492bab7159e31de714`
- Workflow: `a6c1b0e1510776db9d9236676a3f804a24af2ea6`

## 3. IPC message contract

The pure request shape contains:
- operation and strictly increasing per-lease sequence;
- unique request ID and nonce; the pure lease model rejects reuse of either, including a reused request ID paired with a fresh nonce;
- Grant ID, Execution ID and policy epoch;
- claimed IPC peer process identity: PID, process creation time, image file identity, user SID and session ID;
- resource ID only for resource-scoped operations.

The peer identity fields are claims in this test model. A future native server must derive them from the connected pipe client and OS process/token APIs; it must not accept them as caller-authored authentication.

Every request is bound to the immutable lease tuple (Grant ID, Execution ID, policy epoch) and the expected W14 process identity. PID alone is insufficient: creation time and image identity are included to make PID-reuse substitution detectable by the future adapter. This model does not prove those values are authentic.

## 4. Operation allowlist

| Operation | Required state | Result / rule |
|---|---|---|
| ACQUIRE | NEW | ACTIVE |
| USE | ACTIVE | Scoped operation; finalized resources cannot be reused |
| FINALIZE_BEGIN | ACTIVE | FINALIZING |
| FINALIZE_COMMIT | FINALIZING | FINALIZED; resource receipt recorded in model |
| REVOKE | ACTIVE or FINALIZED | REVOKING |
| RELEASE | REVOKING | RELEASED only when all four release predicates are supplied true |
| RECOVER | Any nonterminal context | UNKNOWN; never infers release |

Unknown operations, duplicate allowlist entries, sequence gaps, replayed nonces, identity substitution, Grant/Execution/epoch mismatch and illegal state transitions fail closed.

The four modeled release predicates are: evidence sealed, all writer HANDLEs closed, Job Object termination proven, and durable release record committed. The model requires actual boolean values, but those values remain caller-supplied test inputs and are not proof. In production these must be independently verified by trusted Broker-owned/native sources, not booleans supplied by W14.

## 5. HANDLE ownership and transfer matrix

| Principal | Protected root / ancestor HANDLE | Evidence writer HANDLE | Worker workspace HANDLE | Job Object HANDLE |
|---|---|---|---|---|
| Broker | Owns; never exports | Owns; closes/revokes | Does not pass unrestricted root | Owns; queries/terminates |
| W14 | No HANDLE; operation requests only | No HANDLE; operation requests only | No direct namespace authority | No HANDLE; requests scoped status |
| Worker | Never receives | Never receives | Receives only the minimum per-execution workspace access through the W10 launch contract | Never receives |
| Child process | No inherited Broker HANDLE | No inherited writer HANDLE | Explicit allowlist only, if later required and accepted | No inherited Job Object HANDLE |
| Recovery authority | Separate authenticated recovery path; no stale numeric HANDLE reuse | Reconciles durable state, not stale HANDLE values | No implicit access | Reopens/reconciles by durable Job identity; uncertainty => UNKNOWN |

No HANDLE duplication or transfer is defined as an IPC operation. The future Broker must use non-inheritable handles by default, an explicit child-handle allowlist, and deny W14/Worker rights to duplicate or close Broker-owned handles. Any recovery process must obtain fresh handles from verified identities; numeric HANDLE values are never durable identifiers.

## 6. State and failure semantics

- A request with a sequence other than last+1 is rejected.
- A repeated nonce or request ID is rejected, including a repeated request ID paired with a fresh nonce.
- PID, process creation time, session ID, sequence and policy epoch require exact positive/nonnegative integer types; bool and float values are rejected.
- Resource IDs and replay-state collections are type-checked; release predicate inputs must be actual booleans.
- RECOVER is allowed only for a nonterminal, non-UNKNOWN lease; UNKNOWN is already fenced and cannot be reprocessed by the normal request path.
- Peer identity, Grant ID, Execution ID and policy epoch are immutable for the lease.
- Broker restart, crash, lost IPC, PID disappearance, failed cleanup, uncertain Job state or missing durable evidence transitions recovery to UNKNOWN.
- UNKNOWN is not RELEASED and cannot be converted to RELEASED by a normal W14 request.
- Release is denied unless evidence sealing, writer-handle closure, Job termination and durable release are all independently established.
- A future native implementation must ensure that cleanup failures are observable and block release.

## 7. Tests added

The pure tests cover:
1. Valid acquire → use → finalize → revoke → release sequence.
2. Missing release predicate blocks release; non-boolean predicate input is rejected.
3. Sequence, nonce and request-ID replay rejection, including duplicate request ID with a fresh nonce.
4. Exact numeric type validation for PID, process creation time, session ID, sequence and policy epoch.
5. Grant, Execution and policy-epoch substitution.
6. Peer substitution including same PID with different process creation identity.
7. Broker/W14 identity collision.
8. Recovery enters UNKNOWN, cannot infer RELEASED and cannot be re-entered through normal RECOVER.
9. Illegal state transitions, malformed resource IDs and malformed Lease state shape.
10. Closed operation allowlist and isolated recovery operation.
11. Absence of named-pipe, HANDLE, and capability-issuer primitives in this module.

The tests establish deterministic behavior of the Python contract only. They do not establish Windows security semantics or IPC authentication.

## 8. Explicit non-goals and blockers

Not implemented or executed:
- Named Pipe creation, ACL, remote-client rejection or pipe impersonation.
- OS-derived peer token/process authentication or process creation identity verification.
- Nonce generation, cryptographic MAC/signature, channel binding or trusted time.
- HANDLE open, close, duplication, inheritance, transfer or revocation.
- Restricted token creation, Job Object creation/assignment, service installation or recovery service.
- Durable lease database, atomic transaction, crash-consistency or restart recovery.
- Windows 10 build 19045 LocalSystem acceptance.
- W14/W10 runtime integration.

No cryptographic suite, key, certificate, signer, machine identity or service account is selected by this task. No production capability is minted.

## 9. Verification and gate status

CI runs #284 (`48488512463`), #285 (`48488543610`) and #286 (`48488571585`) completed SUCCESS on both Ubuntu and Windows. Run #286 recorded Ubuntu 244 passed / 10 skipped and Windows 245 passed / 9 skipped. CI #287 (`48488629883`) passed with Ubuntu 244 passed / 10 skipped and Windows 245 passed / 9 skipped. CI #288 (`48488646795`) passed with Ubuntu 247 passed / 10 skipped and Windows 248 passed / 9 skipped. These runs cover the numeric type, request-ID replay, release-predicate shape and state-shape guards committed through `3451cc413a9bbcc41ba9fe994b6d97e101d7733c`. CI #289 (`48488738270`) and #290 (`48488754887`) completed SUCCESS after the UNKNOWN-recovery and allowlist refinements. Run #289: Ubuntu 247 passed / 10 skipped; Windows 248 passed / 9 skipped. Run #290: Ubuntu 247 passed / 10 skipped; Windows 248 passed / 9 skipped.

- B2b.5L source audit: COMPLETE.
- B2b.5M pure IPC/lifecycle contract: IMPLEMENTED.
- B2b.5M hosted regression: CI #284–#290 SUCCESS on both hosted OS; no native IPC acceptance.
- Native IPC / HANDLE security: NOT RUN.
- Layer A: IN PROGRESS.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 HTTP gate: CLOSED / HTTP 503.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

## 10. Non-actions

No named pipe, service, process, account, privilege, ACL, registry, TPM, DPAPI, HSM, key, certificate, protected root, native runner, local deployment, W14 gate, G1 or PR merge was changed.

[KÝ: VI | COORDINATOR — B2b.5M]
