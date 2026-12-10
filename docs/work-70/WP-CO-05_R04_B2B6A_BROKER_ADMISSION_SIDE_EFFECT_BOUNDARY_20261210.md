# WP-CO-05 R-04 — B2b.6A Broker Admission and Side-Effect Boundary Contract

Date: 2026-12-10
Task: 4
Status: DESIGN CONTRACT / SOURCE NOT IMPLEMENTED
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`

## 1. Purpose

Define the only acceptable composition order for the B2b.5T–W typed IPC/journal primitives and distinguish a durable request receipt from authorization, worker dispatch, execution outcome and lease release.

This document does not implement a Windows service, Named Pipe, Core Authority provider, machine trust provider, worker launcher or release verifier.

## 2. Trust domains

| Component | Trust role | Must not do |
|---|---|---|
| Core Authority (W37) | Authoritative Work Grant, execution binding, policy revision, source digest, revocation decision | Delegate its authority to W14 caller-supplied booleans |
| Windows Broker service | Trusted OS identity acquisition, machine policy verification, pinned resource handles, lease/journal ownership, Job Object and evidence lifecycle | Accept caller-supplied SID/PID/path as proof; expose raw HANDLEs or journal write APIs |
| W14 | Unprivileged request orchestrator and attestation verifier | Mint Broker authority, mutate sealed namespace, select durable generation, infer worker outcome |
| W10/Worker | Restricted execution client | Write snapshot/lease/evidence authority, change ACL/owner, duplicate Broker handles |
| SQLite journal | Durable lease/request history | Authenticate callers or prove OS/worker side effects |

A Python module, dataclass, closure or private attribute is not a security boundary against arbitrary code already running inside the same Broker process. The real boundary is the separately provisioned service process, OS token/ACL/handle controls and authenticated IPC.

## 3. Required admission order

The Broker request handler must not construct a trusted `PeerBinding` or call `commit_validated_ipc_request()` until every applicable provider has returned verified data:

1. **Core authorization** — verify the grant is active and bound to Work, Execution, policy revision, source digest, permitted operation and expiry/revocation state.
2. **Pipe peer authentication** — obtain client PID from the connected pipe handle; open and pin the process; verify creation time, image file identity, token SID, groups, session, integrity, token type and required privileges. Reconcile pipe PID with the opened process handle to prevent PID reuse.
3. **Broker identity** — derive the Broker process/service SID and service token facts from the running service, not configuration claims in the request.
4. **Machine trust** — authenticate exact machine-policy bytes using an independently provisioned trust anchor; enforce machine binding, signature, signer/revocation freshness, trusted-time policy and protected anti-rollback epoch.
5. **Resource binding** — pin Snapshot, Workspace root and Job Object identities by native handles; resolve the stable IDs from those handles and authoritative Broker state.
6. **Protocol validation** — enforce frame-size limits before parsing, duplicate-key rejection, protocol version, operation allowlist, bounded fields, nonce/request replay checks and exact request-to-binding equality.
7. **Digest derivation** — construct typed objects from the verified provider outputs and derive the durable fingerprint/request digest internally.
8. **Durable request receipt** — call the typed adapter. ACQUIRE sequence 1 must use `create_request()`; subsequent supported lifecycle requests use `commit_request()`.
9. **Native operation stage** — perform only the state-machine operation authorized by the Core grant and Broker state. Persist distinct evidence for snapshot, ACL, token, Job, launch, process/job completion and finalization.
10. **Response** — return opaque IDs, state and signed attestation. Never return a raw privileged HANDLE, private signing key or direct journal path.

If any provider is unavailable, stale, mismatched, ambiguous or unverifiable, return BLOCKED/UNKNOWN without dispatch.

## 4. Lost-response semantics — critical distinction

`reconcile_validated_ipc_request()` classifies whether the *lease lifecycle request receipt* is durably committed. `COMMITTED_MATCH` means the exact request ID, nonce, operation, sequence, binding fingerprint and request digest match a verified durable receipt.

It does **not** prove:
- a worker was created or resumed;
- an external side effect occurred exactly once;
- a browser/action workflow completed;
- a Job Object became empty;
- output/evidence was finalized;
- a lease can be released or resumed.

The current SQLite journal's `result_state` is the lease state after the journal transition, not a worker execution result. Do not display it as an execution outcome.

For every side-effect stage, the future Broker needs its own durable state/evidence and recovery rules. After a lost response:
- first reconcile the exact durable receipt;
- never blindly re-submit or dispatch again;
- inspect Broker-owned process/Job state and durable stage evidence;
- if post-dispatch state cannot be proven, fence as UNKNOWN/IN_DOUBT;
- do not infer success from a receipt or process PID absence.

The current journal intentionally has no durable RELEASE transition. Release remains a separate Broker-owned verifier requiring sealed evidence, closed writer handles, observed Job active-process-zero and durable finalization.

## 5. Required native pipe framing contract

Before allocating/parsing a frame:
- read a fixed-size length prefix;
- reject zero, negative, overflowed or greater-than-64-KiB frame lengths;
- read exactly the declared bytes with bounded timeout;
- reject truncated frames and trailing bytes;
- decode strict UTF-8;
- reject duplicate JSON keys, unknown schema fields, unsupported protocol version and invalid enum values;
- enforce per-connection request/nonce replay limits and bounded concurrent clients;
- impersonate only for the minimum identity query and always revert in a `finally` path;
- bind the authenticated peer identity to the exact pipe connection and request.

The 64-KiB value is a proposed protocol ceiling for implementation review, not a selected production setting. It must be validated against actual message needs and denial-of-service limits before approval.

## 6. Required negative tests

Native acceptance must prove:
- caller-supplied PID/SID/image/path substitutions are ignored or rejected;
- PID reuse and process exit/replacement between pipe connect and process open are rejected;
- token impersonation is reverted after every success/failure path;
- wrong user/session/integrity/service identity is denied;
- malformed/oversized/truncated/duplicate-key frames are rejected before object construction;
- stale policy epoch, wrong machine fingerprint, expired/revoked signer and stale revocation data fail closed;
- stale Grant, wrong Work/Execution/source digest and revoked capability fail closed;
- wrong Snapshot/Workspace/Job identity and handle substitution fail closed;
- exact lost-response retry returns the stored receipt without duplicate dispatch;
- mutated retry with reused request ID/nonce returns conflict;
- restart after dispatch fences uncertainty and never auto-redispatches;
- no RELEASE occurs before independent Job/evidence/handle proof.

Hosted CI can validate pure parsing, mapping and state models. It cannot prove real Windows pipe impersonation, token facts, handle pinning, ACL behavior or service-process isolation.

## 7. Implementation gate

Before native Broker source work:
- decide and provision the service identity and service SID;
- select and independently provision the machine trust anchor and protected anti-rollback store;
- define Core Authority's authenticated interface and revocation semantics;
- approve the exact pipe DACL, frame limit, token checks and handle ownership model;
- define native resource identity extraction and Job Object lifecycle ownership.

Until then, do not implement a fake trust provider or silently choose local SIDs, key stores, ACL profiles, paths or privileges.

## 8. Status

- Typed IPC/journal adapter and reconciliation: HOSTED CI VERIFIED.
- Bounded IPC object validation: HOSTED CI VERIFIED in run #376.
- Native Named Pipe service: NOT IMPLEMENTED.
- Core Authority / machine trust provider: NOT IMPLEMENTED.
- Worker dispatch / Job Object / attestation / release verifier: NOT IMPLEMENTED.
- Windows 10 build 19045 LocalSystem acceptance: NOT RUN.
- W14 HTTP 503: CLOSED; G1: CLOSED; Layer B: BLOCKED; Layer C: NOT RUN.
- PR #100: OPEN / DRAFT / UNMERGED.

[KÝ: XU | COORDINATOR]
