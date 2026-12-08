# WP-CO05 — Vertical Slice 1: Authenticated Browser Observe (Proposal)
Date: 2026-12-09
Status: SELECTED DESIGN CANDIDATE / NOT IMPLEMENTED

## Objective

Prove one narrow end-to-end capability across Core → W14 → W10 without allowing arbitrary command execution or general browser automation.

Candidate operation identifier: `browser.observe.blank.v1`

This is a capability identifier, not a free-form W10 Action and not a shell command.

## Why this operation

The inspected W10 implementation has a browser runtime with a canonical `observe` action. A fresh Playwright page starts at `about:blank`; observation returns URL, title, and bounded body text. This provides a small, deterministic first operation without permitting navigation, clicks, typing, downloads, file access, or arbitrary shell execution.

The existing W10 Action API is still unauthenticated HTTP and is not used for this vertical slice. The operation must be invoked only through the future authenticated W14→W10 IPC server.

## Exact scope

Request:
- `protocol_version = 1`
- `operation_id = "browser.observe.blank.v1"`
- `execution_id`, `grant_id`, `work_id`, `purpose`, `policy_revision`, `source_sha256`
- `parameters = {}` (empty object only)
- `timeout_seconds` bounded to 1..30
- `request_sha256` over the canonical envelope excluding the digest field

W10 behavior:
1. Authenticate the W14 Windows service peer by OS token/SID before parsing or accepting the operation.
2. Require exact operation ID, protocol version, and empty parameters.
3. Create a fresh, isolated, headless browser context/page for this execution; no cookies, persistent profile, downloads, extensions, or inherited user profile.
4. Do not navigate. Require initial URL to remain `about:blank`.
5. Perform exactly one observe call; cap returned text to 4 KiB and redact sensitive values before durable receipt/evidence.
6. Ensure Chromium and all descendants are contained in the W10 Job Object with KILL_ON_JOB_CLOSE. If containment cannot be established before browser launch, reject.
7. Close the browser and confirm the job is empty before releasing execution resources.
8. Persist a W10 receipt bound to execution_id, grant_id, request digest, runtime build identity, final state, and process/job termination evidence.
9. W14 stores the receipt/result in its own dispatch ledger. No retry after an ambiguous handoff.

Expected result:
- observed URL exactly `about:blank`
- title and body text bounded (empty values are valid)
- state COMPLETED only after browser process/job termination is confirmed
- otherwise BLOCKED or UNKNOWN_OUTCOME, never PASS

## Explicitly forbidden in VS1

- navigate, click, type, key_press, scroll, wait, extract, screenshot, download, close as caller-selectable actions
- arbitrary task text, action arrays, selectors, URLs, shell commands, paths, scripts, or environment variables
- reuse of a persistent browser profile or existing desktop session
- direct HTTP execution through `/agent/execute` or `/agent/host/execute`
- W14-local `subprocess.Popen` fallback
- accepting a caller-supplied identity string as proof of Windows peer identity
- treating a successful IPC write as proof that W10 accepted or completed the operation

## Core/W14 changes required before implementation

- Add `browser.observe.blank.v1` to the canonical Core operation registry and allow-list under a versioned policy revision. Do not silently reinterpret existing operation names.
- Core grant must bind operation ID, protocol version, source digest, timeout ceiling, and policy revision.
- W14 must require exactly this operation for VS1 and reject raw `ExecutionRequest.command`, `run_test`, `collect_artifacts`, or extra caller fields on this path.
- Replace the current W14 operation allow-list only through an explicit versioned migration; do not keep unrelated file/script operations implicitly authorized by this browser capability.
- Ensure the protected W14 route cannot call `ExecutionHost.execute_command`, `execute_work`, `start_service`, or any local subprocess method.
- The workspace lease requirement remains in force. If the observe-only slice does not require source workspace access, define a separate no-workspace capability and do not fabricate a source lease.

## Required tests

Contract:
- exact protocol/version/operation accepted
- extra or missing fields rejected
- non-empty parameters rejected
- digest mutation of timeout, operation, grant, policy, source or execution ID rejected
- request size and text output bounds enforced

Authority:
- wrong grant, wrong Work, expired/revoked grant, wrong purpose, wrong policy, wrong operation, wrong timeout rejected
- Core unavailable fails closed
- no caller-controlled authorized flag or identity field grants access

IPC:
- W14 service SID accepted
- ordinary user and unrelated service SID denied by pipe ACL and server-side peer-token verification
- malformed frames, oversized frames, replay and duplicate execution IDs handled deterministically
- W10 durable receipt and W14 ledger survive crash-window tests

Process containment:
- Chromium starts only after Job Object assignment succeeds
- descendant process is terminated on timeout, cancellation, service crash, and Job Object close
- lease/resource release occurs only after job empty and handles closed
- Windows 10 build 19045 evidence includes token/SID, ACL, Job Object limits, process tree and OS error codes

Bypass:
- HTTP `/agent/execute` and `/agent/host/execute` cannot execute the protected operation
- no alternate listener or launcher can reach the same protected handler
- W14 W10-unavailable path cannot invoke local subprocess

## Evidence and acceptance boundary

The source audit shows current W10 `agent_api.py` exposes unauthenticated loopback HTTP `POST /agent/execute`; current W10 Action model has a broader browser action set; and the W10 candidate contract test uses a different operation vocabulary. This proposal does not claim those gaps are fixed.

VS1 is not PASS until exact Core/W14/W10 candidate SHAs pass the combined tests on Windows 10 build 19045 and an independent security review accepts the peer authentication, Job Object lifecycle, HTTP bypass closure, and failure semantics.

No merge, deployment, PC mutation, service restart, or execution-gate opening is authorized by this proposal.
