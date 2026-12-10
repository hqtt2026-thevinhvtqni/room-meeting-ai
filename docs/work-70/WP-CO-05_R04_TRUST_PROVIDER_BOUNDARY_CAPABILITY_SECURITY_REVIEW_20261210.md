# WP-CO-05 R-04 — Trust Provider Boundary & Capability Security Review (B2b.5L)

Date: 2026-12-10  
Status: SOURCE AUDIT COMPLETE / CAPABILITY BOUNDARY NOT IMPLEMENTED  
Parent: PR #100 / work/wp-co05-r04-windows-broker-20261209  
Baseline PR head: d2e6c3f88e315597be0b9e3da12191a40eba3bce  
Specification: Machine Trust Provisioning Specification v0.5

> Security conclusion: a Python wrapper around an integer HANDLE is an ownership convenience, not an unforgeable capability boundary.

## 1. Executive decision

Do not implement a production capability by wrapping raw Windows HANDLE integers in a Python class, dataclass, private attribute, random object ID or module-global dictionary. Such techniques can improve API hygiene but do not establish an OS-enforced security boundary against other code executing in the same Broker process.

The current source has useful native primitives, but the capability boundary remains incomplete:
- VerifiedEvidenceRoot.directory_handle returns the writer HANDLE as a Python integer.
- TrustedAncestorChain.handles exposes the full tuple of raw HANDLE values, and leaf_handle returns a raw value.
- create_exclusive_evidence_file() accepts a caller-provided integer parent HANDLE and arbitrary nonempty descriptor bytes.
- finalize_evidence_file_handle() accepts a caller-provided integer file HANDLE.
- Evidence-root opening accepts three caller-supplied token HANDLE integers; current source audit does not bind their TokenUser identities to authenticated Broker/W14/Worker process peers.
- There is no demonstrated Broker-only IPC endpoint that issues a constrained operation rather than exposing HANDLE values.

These are source-level facts, not evidence that an external attacker has already exploited them. The current APIs are source-stage primitives and must remain unavailable to production execution.

## 2. Source trace

Reviewed exact files and blobs on the PR #100 branch:
- execution_host/r04_evidence_root.py — blob afc39e0e270575624163d7f0a6135423017ce69f.
- execution_host/r04_evidence_writer.py — blob 1e1b750cc336b6cc2e1c2b04e5f8e4ea20bda39d.
- execution_host/windows_ancestor_walker.py — blob 3d7b831b98aa008738ec00128e68aa1ae4b1b204.
- tests/test_w14_r04_evidence_root.py — blob 8f3c60936aa04272bbb9a671c2db0f923ce3470e.
- WP-CO-05_R04_MACHINE_TRUST_PROVISIONING_SPECIFICATION_20261210.md — blob 2aebfb83fd9ca9099a67942c69eb67d0c9a6556c.

### 2.1 VerifiedEvidenceRoot

The class stores _writer_handle as an integer and exposes it through directory_handle. close() closes the integer value and zeros only the object's private field. The caller may already have copied the integer. That copied value is not revoked by mutating the Python object.

Consequences:
- The wrapper cannot know whether another caller retained or used a copied integer.
- A caller in the same process can call CloseHandle directly on the exposed value.
- If the wrapper later closes a stale numeric value after the OS has reused that handle-table slot, it risks closing a different object. Correct ownership discipline is therefore essential; the current public integer API cannot enforce it.
- Context-manager exit closes the owned values, but does not invalidate external integer copies.

Existing unit test test_verified_evidence_root_exposes_separate_writer_handle_and_closes_it explicitly asserts that lease.directory_handle == 202. This proves the raw HANDLE exposure is part of the current tested interface, not merely a hypothetical internal implementation detail.

### 2.2 TrustedAncestorChain

The class stores handles as a public tuple and exposes leaf_handle as a raw integer. Its close() closes the values in reverse order. External copies are not revoked and the public tuple permits callers to access every pinned ancestor handle.

This is inconsistent with the v0.5 requirement that the production Lease capability remain Broker-owned and opaque.

### 2.3 Evidence writer

create_exclusive_evidence_file(parent_directory_handle: int, ..., security_descriptor: bytes) accepts raw integer HANDLE and caller-supplied descriptor bytes. It validates basic input shape and performs handle-relative exclusive creation, but it does not prove:
- the integer identifies the verified evidence root;
- the caller is the authenticated Broker;
- the descriptor came from the verified machine policy;
- the HANDLE is still owned by the expected Broker capability;
- the resulting file's effective ACL is the approved exact profile.

finalize_evidence_file_handle(file_handle: int) similarly accepts a raw integer and provides a point-in-time flush/hash/owner/DACL receipt. It does not revoke writer rights or prevent subsequent mutation by another retained handle.

### 2.4 Token and peer boundary

open_verified_evidence_root() receives Broker/W14/Worker impersonation-token HANDLE values from its caller. Distinct numeric HANDLEs do not prove distinct principals. The prior token provenance audit remains controlling: current source does not bind TokenUser SID, token restrictions, process creation identity and authenticated IPC peer into a policy-derived role assertion.

AccessCheck answers whether a supplied token would receive requested rights under a DACL. It does not prove the supplied token is actually the role named by the caller.

## 3. Threat analysis

| Threat | Current source boundary | Required control |
|---|---|---|
| Caller copies writer HANDLE | Raw integer returned publicly | Never return HANDLE value outside Broker-owned native boundary; expose narrow RPC operations |
| Caller closes root HANDLE | Same-process caller can call CloseHandle on exposed value | Central handle ownership; no raw HANDLE exposure; validate operation state |
| Stale integer / HANDLE slot reuse | Wrapper zeros only its own field | Single-owner close discipline, generation/lease binding, no stale numeric API; native lifecycle tests |
| Duplicate/transfer to another process | No production Broker-only transfer contract demonstrated | Explicit DuplicateHandle policy; deny W14/Worker duplication; non-inheritable handles and child handle allowlist |
| Inherited handle in worker child | Current root APIs do not establish launch-time handle allowlist | Explicit STARTUPINFOEX handle list / verified non-inheritance on target OS; Job Object remains separate |
| Forged token role | Caller supplies token HANDLE and role parameters | OS-derived TokenUser/group/restricting SID/integrity/privilege/session + process/pipe peer binding |
| Forged security descriptor | Writer accepts bytes from caller | Descriptor derived internally from verified policy; caller cannot supply arbitrary descriptor |
| Reopen or mutate after finalization | Hash receipt does not revoke all writers | Close/revoke all writer handles, policy-approved ACL/owner transition, independent read-only reopen and signed run manifest |
| Broker crash or PID reuse | No integrated durable lease/job recovery shown | Bind execution to process creation identity, Job Object identity, durable lease state and UNKNOWN recovery |

## 4. What “opaque process-local capability” must mean

The term must not mean merely “an object whose field starts with underscore.” The required production properties are:

1. Issuer: only an authenticated Broker component can create the capability after machine trust bootstrap and all policy checks.
2. Owner binding: bound to Broker process creation identity, not PID alone; include machine enrollment, policy epoch, Grant ID, Execution ID, nonce, snapshot/root identity and Job Object identity where applicable.
3. No caller-controlled construction: no public constructor, deserialization path, arbitrary token HANDLE, path, SID, timestamp, callback or descriptor can create authority.
4. No raw HANDLE export: OS HANDLEs remain private to the Broker process/native boundary. W14 and Worker receive only narrowly scoped operation results through authenticated IPC.
5. No ambient transfer: handles are non-inheritable by default; child launch uses an explicit handle allowlist. DuplicateHandle operations are restricted and audited; no W14/Worker duplication or close right.
6. Operation scoping: capability permits only specific operations and exact bound resources. A lease capability cannot be used as a generic filesystem or process-control token.
7. Lifecycle: explicit ACTIVE → REVOKING → RELEASED or UNKNOWN transitions; expiration/revocation and Broker restart invalidate old authority; release requires verified Job Object termination and evidence policy predicates.
8. Crash behavior: process death closes Broker-owned handles, but handle closure alone is not proof the workspace can be released. Recovery reconciles durable lease state, process creation identity and Job Object state; uncertainty remains UNKNOWN/IN_DOUBT.
9. No stale identity reuse: PID and numeric HANDLE values are not durable identities. Use process creation identity and kernel object identity plus execution nonce/epoch; reject stale generations.
10. Auditable ownership: every open/duplicate/close/transfer attempt is attributable; cleanup failures are surfaced and block release.

A Python-only class cannot enforce all these properties against arbitrary code in the same process. The trust boundary must be the authenticated Broker process plus OS access controls and a constrained IPC protocol. Python objects may be used internally as ergonomics only after that boundary exists.

## 5. Recommended architecture boundary

Recommended design for the next design task:
- Broker service process: sole owner of protected root, evidence and Job Object HANDLEs. It does not send their numeric values to W14 or Worker.
- Authenticated IPC: named-pipe server with peer process/token authentication, process creation identity binding, nonce and request-to-Grant/Execution binding.
- Broker capability table: private process-local state maps opaque random identifiers to Broker-held resource handles and policy-bound operation scope. An identifier is not authority by itself; each request is re-authenticated and checked against the owning IPC peer and execution context.
- Native handle adapter: owns HANDLE open/close/duplicate/inheritance semantics; rejects invalid lifecycle transitions and stale generation.
- W14 API: request operations such as acquire lease, create evidence item, finalize evidence item, query job termination, release lease. It never receives a HANDLE.
- Worker API: receives only the minimum snapshot read/execute and output-write access through the W10 execution contract; no evidence-root or Broker capability.
- Evidence finalization: Broker revokes/closes all write paths, performs approved ownership/DACL transition, independently reopens read-only by pinned parent, verifies file ID/size/hash/ACL, signs the run manifest, then applies the approved external checkpoint semantics.
- Recovery: if Broker exits unexpectedly, no automatic release based solely on process exit or PID disappearance. Recovery enters UNKNOWN until Job Object and durable evidence/lease state are reconciled.

The capability table is defense-in-depth inside the Broker, not a substitute for process isolation. If arbitrary untrusted code can execute in the Broker process, it can call the Broker's internal functions or access its handle table; that threat requires reducing code loaded into the Broker and hardening the service process itself.

## 6. Safe next implementation slice

Do not alter native HANDLE behavior or enable production capability code in this audit. Recommended B2b.5M:
1. Specify the Broker IPC operation schema and peer-authentication transcript.
2. Define an explicit state machine for acquire/use/finalize/revoke/release/UNKNOWN.
3. Define handle ownership matrix: Broker, W14, Worker, child process, recovery process.
4. Define negative tests for raw HANDLE export, caller-supplied descriptors/tokens, stale lease ID, duplicate/replay, PID reuse, unauthorized close/duplicate/inheritance, Broker crash and cleanup failure.
5. Add pure protocol/state-machine tests only; no actual named pipe, service, token creation, handle duplication or privileged machine operation.
6. Keep raw native primitives isolated and mark them non-production until a later native integration task.

## 7. Gate status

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

## 8. Non-actions

No source runtime code or tests were changed by this review. No machine, service, account, privilege, ACL, registry, TPM, DPAPI, HSM, key, certificate, protected root, deployment, native runner, W14 gate, G1 or PR merge was changed.

[KÝ: VI | COORDINATOR / SOURCE AUDIT]
