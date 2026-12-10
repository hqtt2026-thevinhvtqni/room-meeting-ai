# WP-CO-05 R-04 — Task 4 SCM-to-Process and Named-Pipe Peer Binding Design

Date: 2026-12-10
Parent: PR #100 / work/wp-co05-r04-windows-broker-20261209
Owner decision: A — LocalService + unique Service SID
Status: DESIGN CONTRACT ONLY — NO WINDOWS API PROVIDER IMPLEMENTED
Scope: B2b.6A design input; no provisioning or native execution

## 1. Decision boundary

This document specifies the evidence sequence a future native Broker adapter must satisfy to bind (a) the SCM service configuration to the actual Broker process and startup token, and (b) a Named Pipe connection to the actual W14 client process and token.

It does not implement SCM queries, token inspection, process inspection, Named Pipe creation, impersonation, cryptography, ACL changes, service configuration, or authorization. All process/token values in the existing Python contracts remain caller claims.

Owner-approved identity option A is retained: LocalService base account plus one unique service SID. The service SID type (UNRESTRICTED vs RESTRICTED), exact privilege allowlist, owner/DACL ACE profile, and trust anchor remain unresolved and must not be inferred here.

## 2. Trust boundary and invariants

1. The Broker service process is the only owner of protected filesystem, evidence, lease, and Job Object handles.
2. W14 is an authenticated IPC client, not a filesystem principal.
3. Worker receives no Broker, evidence-writer, pipe-server, or Job Object handles.
4. PID is never a durable identity. Bind PID to process creation time and a pinned process handle.
5. A pipe-supplied PID, SID, image path, session, Grant, Execution, or lease field is never accepted as authentication.
6. SCM configuration, service state, process identity, process token, and pipe peer token are independently queried and cross-checked.
7. If any query fails, values race, service restarts, or identities disagree, close acquired handles and reject the connection/startup. Do not fall back to LocalSystem or a caller claim.
8. The pure Python identity/IPC models remain schema checks only; they cannot mint an authenticated identity or capability.

## 3. Broker startup: SCM → process → token binding

### 3.1 Resolve the configured service

The trusted bootstrap configuration supplies one fixed service name; it is not accepted from W14 or Worker.

- Open the Service Control Manager with only the required query/connect rights.
- Open the exact service with query-config and query-status rights.
- Query the service configuration and service-SID configuration using the appropriate SCM APIs.
- Require the configured service account to be LocalService and require a unique service SID to be configured.
- Treat the service SID type as unresolved policy input. Do not accept either UNRESTRICTED or RESTRICTED until Xu independently reviews the compatibility and target-build evidence.
- Resolve the expected service SID from the service identity using a documented OS lookup/derivation path; compare its binary SID to the token group SID with EqualSid. Do not trust a string supplied by the service caller.
- Record the service configuration snapshot and query result status. Configuration query success does not prove the running process has adopted the current configuration.

### 3.2 Bind the SCM-reported PID to one process object

- QueryServiceStatusEx and require SERVICE_RUNNING with a nonzero process ID.
- Open that PID immediately with the minimum process rights required for query and synchronization. Retain the process HANDLE; never close it and later reopen by PID during the same verification.
- Obtain the process creation FILETIME through GetProcessTimes and retain the exact value. Reject zero, malformed, or unavailable values.
- Re-query service status after opening the process. Require the service still RUNNING and its PID unchanged.
- Re-query creation time from the retained process HANDLE and require it unchanged.
- If SCM PID changes, service state changes, the process exits, or any query fails, close all handles and restart the entire preflight from the fixed service name. Never join observations from two process instances.
- A process HANDLE pins the process object, not its executable file contents. Process creation time prevents PID-reuse substitution but does not alone establish image trust.

### 3.3 Bind executable identity without overstating path evidence

- Query the image path from the retained process HANDLE (for example, QueryFullProcessImageNameW).
- Normalize and validate the path under a separately approved, protected installation-root policy; reject device-path ambiguity, unexpected volume, reparse traversal, and path escape.
- Obtain file identity and signature/hash evidence using a race-resistant file-open and verification procedure. A path returned by the process API followed by an ordinary path reopen is not, by itself, proof that the reopened file is the exact image section mapped into the process.
- If the implementation cannot prove that the measured file object is the mapped executable object, label the result as path metadata only and keep image provenance BLOCKED. Do not promote it to authenticated image identity.
- Bind any accepted image evidence to volume/file ID, digest or signer policy, process creation time, and the fixed service configuration generation.

### 3.4 Query the actual primary process token

Open the primary process token from the retained process HANDLE with TOKEN_QUERY only. Query and retain typed observations for:

- TokenUser (must be LocalService SID S-1-5-19);
- TokenGroups (the configured unique service SID must occur exactly once with required attributes; exact attribute policy awaits the SID-type decision);
- TokenRestrictedSids (distinguish query failure from a successfully captured empty list);
- TokenPrivileges (capture all entries and enabled/disabled attributes; exact allowlist unresolved);
- TokenIntegrityLevel;
- TokenSessionId (must be Session 0 for the service);
- TokenType (must be Primary);
- TokenStatistics / AuthenticationId as needed to bind the logon session and distinguish a fresh service logon from stale evidence.

Use binary SID comparisons (EqualSid), validate returned buffer lengths and structures, and reject partial/truncated data. Do not reduce the token to only TokenUser. Do not infer that a service SID is enabled merely because it appears in configuration.

### 3.5 Close the startup snapshot race

After token and image collection, query SCM status/configuration again and verify:
- same service state and PID;
- same service configuration and service-SID configuration generation/fingerprint;
- same process creation time on the retained process HANDLE;
- process still alive and not signaled;
- token facts still match the selected profile.

If the service was reconfigured or restarted during collection, discard the entire snapshot and retry a bounded number of times. Exhaustion is BLOCKED, not best-effort acceptance.

The output is a Broker-internal startup identity assessment bound to the retained process/token handles and one configuration snapshot. A serialized Python dataclass or public constructor is not an OS security boundary.

## 4. Named Pipe server: connection → client process → client token

### 4.1 Pipe creation and connection policy

- The future Broker owns pipe creation and the pipe HANDLE.
- Use a fixed, versioned pipe name and an independently approved protected DACL. Exact ACEs and masks remain unresolved.
- Reject remote clients at pipe creation; do not rely only on a client-supplied hostname.
- Use message framing with bounded lengths, strict protocol versioning, and explicit rejection of malformed/truncated messages.
- Do not grant W14 rights to create, replace, delete, or reconfigure the pipe namespace.
- Do not pass the pipe HANDLE to W14 or Worker.

### 4.2 Derive the connected client process from the pipe HANDLE

For each accepted connection:

1. Obtain the client PID from the connected server-side pipe HANDLE using the OS pipe-client PID query.
2. Obtain the client session ID from the pipe HANDLE and reject a session mismatch with the approved W14 execution context.
3. Open the reported PID immediately with minimum query/synchronize rights and retain the process HANDLE.
4. Capture process creation time from that HANDLE.
5. Query the process image path and obtain image provenance under the same limitations in §3.3.
6. Verify the process remains alive and re-check the pipe-reported PID/session against the retained process identity before admitting a request. The process-liveness result must be derived from the retained process HANDLE (for example, a wait/query operation), not a caller-supplied boolean.
7. Bind the connection to this one process instance; if the pipe disconnects, process exits, PID changes, or the server accepts a new connection, discard the binding and repeat authentication.

GetNamedPipeClientProcessId returns a PID association, not a complete authenticated process identity. PID plus creation time and retained HANDLE are required to prevent PID reuse from silently changing the process instance.

### 4.3 Authenticate the connected token through pipe impersonation

- Impersonate the connected Named Pipe client on the serving thread using the documented pipe impersonation API.
- Open the thread impersonation token with TOKEN_QUERY; require that impersonation succeeded and that a token is present.
- Query TokenUser, groups, restricted SIDs, privileges, integrity, session ID, token type and TokenStatistics/AuthenticationId as required by the W14 role policy.
- Capture the impersonation token and process primary token as separate observations. Validate each against the independently approved W14 role/session policy. Do not assume their TokenUser SID or TokenStatistics AuthenticationId must always be equal: a client thread may itself be impersonating, and the allowed relationship must be explicitly selected for the W14 operating mode by Xu. Until that policy is approved, retain both observations and keep admission BLOCKED; any mismatch is evidence for policy evaluation, not an implicit authorization or an unconditional generic equality rule.
- Revert to self in a guaranteed finally/cleanup path on every success and failure branch. A failed revert poisons the serving thread: do not reuse it for another client; terminate or quarantine the worker thread according to the native server design.
- Do not use a caller-supplied SID or a process token opened by PID as a substitute for authenticating the pipe's connected client token.

The pipe impersonation token proves the security context presented by the connected client for that pipe operation. It does not by itself prove that the executable image is trusted or that the client is the configured W14 service. Those are separate policy checks.

### 4.4 Prevent connection and request substitution

- Bind the authenticated connection to the process creation identity, token AuthenticationId, session, pipe instance generation, and a server-generated channel nonce.
- Bind each request to Core-authoritative Grant ID, Execution ID, policy epoch, machine enrollment, lease ID/generation, snapshot ID, workspace-root identity, Job identity, sequence, request ID and fresh nonce.
- Derive authoritative values from Core, the Broker's pinned handles, and the durable lease journal; reject caller-authored values that do not exactly match.
- A fresh nonce is not a substitute for peer authentication. A valid peer is not a substitute for authorization.
- On disconnect, impersonation failure, token change, process exit, policy change, lease generation change, or server restart, revoke the connection binding. Do not reuse the old connection capability.
- Unknown durable lease state remains UNKNOWN; never redispatch an operation merely because the client reconnects.

## 5. Handle and cleanup requirements

- Process, token, SCM, pipe, image-file, and thread-token handles are non-inheritable unless an explicit reviewed allowlist says otherwise.
- All handles remain Broker-owned. No numeric HANDLE, token object, process object, or raw identity-provider object is serialized to W14/Worker.
- Use RAII/context-managed native handle wrappers with explicit ownership and close-on-failure behavior; Python wrappers alone are not a security boundary.
- Close in reverse acquisition order. Revert impersonation before returning the thread to a pool.
- Any close/revert failure is recorded and blocks admission/release as appropriate.
- Never persist HANDLE values as durable identifiers. Recovery reopens by verified service/process/configuration identity and reconciles durable state.

## 6. Required negative and race tests

### SCM/startup
- wrong service name, wrong account, missing service SID, wrong service SID, wrong service SID attributes;
- SCM not RUNNING, PID zero, PID changes between queries, service restart during token capture;
- PID reuse between status query and OpenProcess;
- process exits during collection; process HANDLE signaled;
- creation time mismatch; Session not 0; token not Primary;
- TokenUser not LocalService; missing/duplicate/disabled/deny-only service SID group;
- missing vs captured-empty restricting SIDs and privileges;
- malformed/truncated token buffers and failed GetTokenInformation classes;
- service config changes after startup; bounded retry exhaustion;
- image path substitution/reparse/volume mismatch and proof (or explicit failure) to bind file identity to the mapped image.

### Named Pipe peer
- remote client rejected;
- pipe PID/session query failure;
- process HANDLE reports signaled/exited before admission or during request;
- PID reuse, client exits, process restart, same PID/different creation time;
- pipe impersonation fails, token query fails, token SID/session/AuthId mismatch;
- impersonation revert failure prevents thread reuse;
- client disconnects during authentication or request;
- stale connection generation, replayed request ID/nonce, sequence gap, Grant/Execution/epoch/lease substitution;
- Worker, unrelated local process, and interactive user agent cannot authenticate as W14;
- pipe reconnect never inherits old connection binding or durable lease authority.

All native tests must run on the authorized Windows 10 build 19045 environment and record exact source SHA, OS build, service configuration, token facts, API return values, and cleanup results. Hosted CI and synthetic tests are supporting evidence only.

## 7. Decisions deliberately left open for Xu / Owner

1. Service SID type: UNRESTRICTED vs RESTRICTED, including actual token group/restricting-SID semantics on build 19045.
2. Exact privilege allowlist and required API sequence under LocalService.
3. Exact service SID, owner model, per-object ACE masks/flags/inheritance and handle desired-access/share modes.
4. Trusted executable identity method capable of binding the measured file object to the mapped process image.
5. Named Pipe DACL and W14 client role policy.
6. Trust anchor, machine enrollment and authenticated policy provider.
7. Whether W10 requires headless browser-only, headed interactive browser, or arbitrary desktop/CUA; no Broker privilege crosses into a user-session agent.

No decision in this document selects any of these.

## 8. Gate status and non-actions

- Owner identity choice A: APPROVED.
- Service SID type and exact privilege allowlist: UNRESOLVED.
- SCM/token native provider: NOT IMPLEMENTED.
- Named Pipe server and peer authentication: NOT IMPLEMENTED.
- Image-to-process provenance: NOT PROVEN.
- Trust Anchor: NOT SELECTED.
- Layer A: IN PROGRESS; Layer B: BLOCKED; Layer C: NOT RUN.
- W14 HTTP 503 and G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No service/account provisioning, service configuration, token/pipe API, privilege/ACL/DACL/registry change, privileged runner, native acceptance, deployment, merge or gate transition was performed.

[KÝ: VI | CODER / BUILD OWNER]
