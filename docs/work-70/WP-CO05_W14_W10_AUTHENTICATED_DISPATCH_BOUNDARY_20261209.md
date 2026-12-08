# WP-CO-05 — W14 → W10 Authenticated Dispatch Boundary
Date: 2026-12-09
Disposition: DESIGN DECISION / IMPLEMENTATION BLOCKED

## Decision

The target execution path is:

`W37 Core Authority → W14 Execution Host → W10 Computer Agent`.

W14 is the sole consumer of Core Grants and the owner of the durable dispatch ledger. W10 is the sole owner of Windows process creation, process-tree containment, and execution receipts. W14 must not execute the requested command locally as a fallback.

The existing `ExecutionHost.execute_command()` implementation in `execution_host/host.py` uses `subprocess.Popen`. It is not an acceptable implementation of the W14→W10 dispatch boundary. It must remain unreachable from the authorized execution route and must not be treated as an alternate executor.

## Trust boundary

1. Core issues a short-lived grant bound to Work, purpose, policy revision, source digest, timeout, and an explicit allow-list of operations.
2. W14 validates the grant online with Core and independently validates the request against the grant. Caller-supplied authorization booleans or WorkContext fields are never authority.
3. W14 maps each requested operation to exactly one allow-listed operation. Unknown, extra, reordered, or raw free-form command arguments are rejected. The current raw command tuple is not yet proven to satisfy this mapping.
4. W14 verifies/materializes the grant-bound source snapshot and obtains the required workspace lease before claiming the irreversible dispatch slot.
5. W14 commits the dispatch ledger claim before its one adapter handoff. The ledger's `DISPATCH_COMMITTED` state means at-most-one handoff attempt, not exactly-once execution.
6. W14 sends a versioned, bounded, canonical dispatch envelope to the W10 ingress over an authenticated local Windows IPC channel. The selected transport candidate is a Windows Named Pipe with an ACL restricted to the W14 service SID and the designated W10 service identity. A pipe name or caller-supplied identity string alone is not authentication.
7. W10 validates the actual peer identity from the OS, validates the envelope schema/version, enforces ingress deduplication, and returns a durable receipt bound to execution_id, grant_id, request digest, and W10 runtime identity.
8. W10 creates and supervises the process tree under the approved restricted execution token and Windows Job Object. W10 owns process lifetime and confirms job termination before releasing any execution-scoped resources.
9. W14 records the W10 receipt/result in its own ledger. W10 ingress dedupe and W14 dispatch ledger remain separate authorities.

## Failure semantics

- Any failed grant, operation-scope, source-snapshot, workspace-lease, peer-authentication, envelope, or policy check before dispatch commitment: BLOCKED; no child process and no dispatch.
- Failure before the adapter handoff after a durable claim: IN_DOUBT unless the adapter can prove no handoff occurred; never silently reset the claim.
- Timeout, disconnect, or crash after handoff without a conclusive W10 receipt: UNKNOWN_OUTCOME / IN_DOUBT; no automatic retry.
- A completed identical request may replay its stored result. Reuse of a grant_id/execution_id with a different request digest is a conflict.
- W14 must never fall back to local subprocess execution when W10 is unavailable.

## Required W10 ingress contract (candidate, not implemented)

Request fields:
- protocol_version
- execution_id
- grant_id
- work_id
- purpose
- policy_revision
- source_sha256
- operation_id
- operation (typed enum; no arbitrary shell command)
- bounded operation arguments
- timeout_seconds
- request_sha256

Receipt fields:
- protocol_version
- execution_id
- grant_id
- request_sha256
- ingress_deduplication_id
- state (ACCEPTED / RUNNING / COMPLETED / REJECTED / UNKNOWN_OUTCOME)
- W10 runtime instance/build identity
- process/job termination evidence reference when applicable

The receipt is an acknowledgement/evidence object, not a Core Grant and not permission to broaden the operation scope.

## Required implementation and acceptance gates

A. Remove/disable all route reachability to W14-local `subprocess.Popen` for protected execution; add a regression proving W10-unavailable cannot trigger local execution.

B. Implement the W14→W10 Named Pipe client and W10 Named Pipe server. Authenticate the connected peer using Windows OS token/SID inspection; reject unauthenticated clients and wrong service identities. Test ACL denial from an ordinary user and an unrelated service identity.

C. Close or hard-disable W10 HTTP routes `/agent/execute` and `/agent/host/execute` as execution ingress. Prove no direct HTTP route can bypass authenticated IPC.

D. Implement strict operation-to-command mapping. No raw command tuple may be forwarded or executed. Include negative tests for unknown operations, extra arguments, operation substitution, timeout escalation, path escape, and request-digest mismatch.

E. Implement W10 process supervision with Windows Job Object and KILL_ON_JOB_CLOSE; prove descendants terminate before lease/resource release. A Popen wrapper or process-group flag is not a substitute.

F. Implement immutable source snapshot enforcement using protected Windows namespace/ACL and restricted token. Digest verification is snapshot evidence only; it does not close TOCTOU. Test writes, creates, deletes, renames, replacement, reparse points, hardlinks, ACL changes, parent substitution, races, and crash recovery on Windows 10 build 19045.

G. Test ledger crash windows: before claim, after durable claim/before handoff, after handoff/before receipt, after receipt/before completion. Ambiguous outcomes must remain IN_DOUBT and must never auto-redispatch.

H. Run combined Core→W14→W10 positive and negative integration on the exact candidate SHAs, then independent security review. Linux unit tests alone cannot pass Windows IPC, ACL, Job Object, or namespace gates.

## Current evidence-based status

- W14 credential-bearing URL validation and redirect refusal: focused GitHub Actions PASS (22 tests on commit `0972e8b99368a083c35b0820aaa546e623bc9256`).
- W14 dispatch ledger: source present; no claim here of Windows integration.
- Workspace lease provider: fail-closed scaffold only; real Windows broker NOT IMPLEMENTED.
- W14→W10 Named Pipe: NOT IMPLEMENTED.
- W10 authenticated peer identity: NOT IMPLEMENTED.
- W10 HTTP bypass closure: NOT VERIFIED.
- Operation-to-command mapping: BLOCKED.
- Windows restricted token / ACL / Job Object / namespace enforcement: NOT VERIFIED.
- Core→W14→W10 runtime E2E: NOT RUN.
- R-04: NOT PASS. Execution remains blocked.

## Scope and custody

This is a design/acceptance contract only. It does not authorize merge, deployment, service restart, local PC checkout changes, credential provisioning, or opening the execution gate. Existing dirty worktrees and prior candidate artifacts must be preserved.
