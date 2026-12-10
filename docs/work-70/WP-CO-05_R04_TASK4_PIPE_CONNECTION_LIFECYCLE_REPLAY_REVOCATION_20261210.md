# WP-CO-05 R-04 — Named Pipe Connection Lifecycle, Replay and Revocation Contract

Date: 2026-12-10
Task: 4
Status: DESIGN / SYNTHETIC CONTRACT ONLY — NO NATIVE PIPE PROVIDER
Parent: PR #100 / branch work/wp-co05-r04-windows-broker-20261209

## 1. Purpose and boundary

This addendum closes design gaps between the existing synthetic Named Pipe peer-claim model and a future authenticated IPC session. It defines connection generations, request sequencing, replay handling, impersonation cleanup, revocation, reconnect behavior, and durable UNKNOWN semantics.

This document does not authenticate a Windows client. It does not call Named Pipe, token, SCM, process, Job Object, or cryptographic APIs. A Python model or caller-supplied field cannot create OS authority. All lifecycle predicates below are requirements for a future native Broker provider, not claims that the requirements are implemented.

## 2. Separate identities and lifetimes

The implementation must keep these identities distinct:
1. Pipe instance — one kernel pipe instance and its server-side handle lifetime.
2. Connection generation — monotonically increasing Broker-local generation assigned when a new client connection is accepted. It is never supplied by W14.
3. Pipe instance identity — one Broker-recorded identifier for the exact server-side pipe instance HANDLE; the channel state and peer observation must bind to the same instance identifier.
4. Peer process identity — OS-derived PID plus process creation identity, bound to a retained process handle and actual token observation.
4. Authentication identity — token AuthenticationId / logon-session identity captured from the impersonation token and bound to the process/token observation.
5. Channel nonce — fresh unpredictable challenge for this connection generation; not reused across reconnects.
6. Lease generation — durable execution lease generation, independent of the pipe connection generation.
7. Request sequence — strictly increasing within one authenticated channel; durable idempotency is enforced separately by request ID, nonce, canonical digest and receipt.

A reconnect MUST create a new pipe instance identity, connection generation and channel nonce. The channel-to-peer binding must reject different pipe-instance identifiers even when PID, session or channel-generation claims otherwise match. It MUST NOT silently revive an old channel or lease.

## 3. Native accept and bind sequence

The future native server path must perform the following sequence, with all handles owned by the Broker:
1. Create/open the fixed pipe endpoint using the independently approved pipe security descriptor and reject unexpected endpoint configuration.
2. Accept one connection and assign a fresh Broker-generated connection generation and pipe-instance identifier.
3. Derive client PID and session from the connected pipe handle using OS APIs; never accept these values from the IPC message.
4. Open and retain the peer process handle with only the rights required for identity/liveness checks; capture process creation time from that handle.
5. Query process token facts from the retained process handle and compare them to the pipe-derived peer identity.
6. Impersonate the pipe client on the dedicated request thread; open/query the thread token and capture user SID, groups, restricting SIDs, AuthenticationId, session, integrity and token type as required by the approved policy.
7. Revert impersonation in a guaranteed cleanup path before returning the thread to any pool or processing another client.
8. Re-query/revalidate the retained process and pipe connection generation before minting a native session binding.
9. Bind the session to the approved Broker identity, policy generation, machine enrollment, W14 role, lease identity, connection generation and fresh channel nonce.
10. Only then accept application requests. No request may establish or replace its own peer identity.

If any step fails, close the connection, release all handles and reject the session. There is no fallback to caller-supplied PID, SID, session, or identity strings.

## 4. Impersonation thread hygiene

Impersonation is thread-scoped and must not leak across requests or pooled-thread reuse.
- Enter impersonation only on a dedicated worker thread for the accepted pipe request.
- Capture the exact thread token identity before any privileged decision.
- Revert on every exit path: success, parse failure, timeout, cancellation, exception, disconnect and shutdown.
- If revert fails, quarantine the thread, stop accepting work on it, record a high-severity integrity failure and fail the Broker closed. Do not return that thread to a pool.
- Do not perform unrelated filesystem writes, child-process creation or asynchronous continuation while impersonating unless the operation is explicitly part of the authenticated request and policy.
- Never infer successful revert from a caller-supplied boolean; the native provider must check the actual API result and verify the thread is no longer impersonating.
- Close impersonation-token handles and other temporary handles in deterministic reverse acquisition order.

A failed revert is a Broker integrity event, not an ordinary request error.

## 5. Request sequencing and replay domains

The protocol must enforce independent replay fences:

| Fence | Scope | Required rule |
|---|---|---|
| Connection generation | One accepted pipe connection | Requests must reference the current Broker-issued generation; prior generations are rejected |
| Channel nonce | One connection | Fresh, unpredictable and single-generation; never reused on reconnect |
| Sequence | One authenticated channel | Each next request is exactly previous + 1 |
| Request ID | Durable lease / operation | Unique; duplicates return only a previously committed idempotent result or are rejected |
| Request nonce | Durable operation | Unique and bound to canonical request digest |
| Lease generation | Durable lease | Must match the currently active durable generation |
| Policy generation/epoch | Machine policy | Stale or revoked epochs are rejected before side effects |
| Connection-to-lease binding | One session | A channel may act only on the explicitly bound lease and execution tuple |

A sequence gap, duplicate sequence, duplicate request nonce, duplicate request ID with a different digest, stale connection generation, stale lease generation or policy epoch mismatch MUST fail closed.

The server must not advance in-memory sequence state before the request is durably accepted at the appropriate transaction boundary. The exact ordering between durable receipt creation, side effect dispatch and receipt commit must follow the existing durable journal/UNKNOWN contract; a pipe reconnect is not permission to redispatch.

## 6. Disconnect, reconnect and stale-generation behavior

On disconnect, pipe error, client process exit, Broker restart or failed peer revalidation:
- mark the connection generation closed;
- invalidate the active channel nonce and all connection-scoped session references, while retaining a non-authoritative retired-nonce tombstone in the Broker's generation history so immediate reconnect reuse can be rejected;
- reject all late messages tagged with that generation;
- close the pipe and temporary peer/token handles;
- preserve durable lease state and receipts;
- do not infer that the execution job terminated or that resources were released;
- do not infer success or failure of an in-flight native operation from the pipe disappearing.

A reconnect obtains a new generation and challenge and must re-authenticate the peer from OS state. It may resume only through an explicit recovery protocol that loads the durable lease/journal and reconciles the exact request digest and operation receipt. It must never continue from client-provided last-sequence or last-result claims.

The deterministic reconnect fence must require: the prior channel is closed and its retired channel nonce remains available as a replay-fence tombstone; the replacement connection generation is strictly greater; the pipe-instance identifier and channel nonce are both new relative to the retired generation; the lease ID, lease generation and policy epoch remain equal to the currently authorized values (otherwise a separate re-authorization path is required); and the replacement channel starts with sequence zero and empty connection-local request history. This is a model invariant only; generation and nonce must be minted by the native Broker, not supplied by W14.

Receipt reconciliation is separate from connection-local sequence history. A matching committed **lease-lifecycle request receipt** may be replayed only after exact lease ID, lease generation, sequence, operation, binding fingerprint, request ID, request nonce, canonical request digest and policy epoch match. It must never cause redispatch. This receipt proves only that the lifecycle request receipt was committed; it does not prove worker creation, side-effect completion, Job Object state, evidence finalization or lease release. Those require separate Broker-owned stage evidence and verifiers. IN_PROGRESS, UNKNOWN, NOT_FOUND or CONFLICT all remain blocked for authoritative reconciliation; in particular, NOT_FOUND alone is not proof that an operation never started.

If a side effect may have started but no durable terminal receipt exists, state remains UNKNOWN. The system must reconcile from authoritative operation evidence or require a separately authorized recovery decision. Blind redispatch is prohibited.

## 7. Revocation and lease termination

Revocation triggers include policy epoch or signer/revocation state change; machine enrollment invalidation; Broker identity/process generation change; W14 peer process exit or identity drift; pipe endpoint or connection-generation invalidation; lease generation replacement; explicit Core/Owner revocation; expiry under an approved trusted-time source; and failed impersonation revert or integrity check.

Revocation must atomically prevent new requests and new side effects for the affected binding, invalidate active channel generations, preserve the durable journal and in-flight operation status, initiate the existing revoke/release state machine, and require evidence sealing, writer-handle closure, job termination and durable release record before RELEASED. Retain UNKNOWN if any predicate or operation outcome is unresolved.

Revocation does not mean immediate deletion, forced termination, or automatic release. Cleanup actions must follow the approved lease contract and must not erase evidence needed for reconciliation.

## 8. Deterministic model/test requirements

Before native integration, add pure tests for:
- generation must be Broker-issued and strictly newer than the prior generation;
- prior channel must be closed; replacement pipe-instance ID and channel nonce must be fresh;
- replacement starts at sequence zero with empty channel-local history and retains the same lease/policy generations unless separately re-authorized;
- channel state and peer observation must carry the same pipe-instance identity;
- a message from a closed or older generation is rejected;
- channel nonce cannot be reused across generations;
- sequence duplicate, gap, rollback and overflow are rejected;
- same request ID + same digest follows the defined idempotent receipt path;
- same request ID + different digest is rejected;
- same nonce + different digest is rejected;
- lease-generation and policy-epoch drift block before dispatch;
- disconnect during each operation phase preserves UNKNOWN where outcome is not authoritative;
- reconnect cannot trust client-reported sequence, receipt or completion state;
- a matching committed durable receipt is replay-only and never redispatched;
- UNKNOWN, NOT_FOUND, IN_PROGRESS and CONFLICT receipt states remain blocked; NOT_FOUND alone never proves no side effect started;
- revocation prevents new dispatch but does not falsely mark in-flight work RELEASED;
- impersonation cleanup failure quarantines the worker and fails the Broker closed;
- cleanup closes all temporary handles in reverse acquisition order.

Mocked tests can verify deterministic policy logic only. Native acceptance must separately prove actual pipe-derived PID/session, retained process-handle binding, token acquisition, impersonation/revert, endpoint DACL, process lifetime and race behavior on the target Windows build.

## 9. Decisions reserved for independent review

Xu must independently review the approved pipe endpoint name, DACL and exact ACE matrix; W14 role and allowed session policy; whether one channel may bind more than one lease (default: no); trusted-time and policy-revocation source; exact semantics for idempotent duplicate requests and receipt replay; thread quarantine and Broker recovery behavior after failed revert; and interaction with the approved LocalService + unique Service SID profile.

No decision here selects Service SID type, privilege allowlist, Trust Anchor, owner rules, pipe ACL or production endpoint.

## 10. Current gate and non-actions

- Owner identity choice remains A: LocalService + unique Service SID.
- Service SID type and exact privilege allowlist remain unresolved.
- Trust Anchor NOT SELECTED; provisioning authority/custodian NOT ASSIGNED.
- No native pipe provider, token API, impersonation, SCM binding, service, account, privilege, ACL, DACL or registry change implemented.
- Layer A IN PROGRESS; Layer B BLOCKED; Layer C NOT RUN.
- W14 HTTP 503 and G1 CLOSED.
- Native Windows 10 build 19045 acceptance NOT RUN.
- PR #100 remains OPEN / DRAFT / UNMERGED.

[KÝ: VI | CODER / BUILD OWNER]