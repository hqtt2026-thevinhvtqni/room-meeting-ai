# F9 — W10 Alternate Ingress Trace
Date: 2026-12-09 (UTC+07)
Work: 70 / WP-CO-05
Scope: READ-ONLY source trace; no code/runtime/PC changes
Disposition: SOURCE TRACE PASS; F9 OPEN / NOT CLEARED FOR PROTECTED EXECUTION

## 1. Executive finding

F9 is confirmed at source level. Work 10 exposes two local HTTP POST ingress routes:
- POST /agent/execute — browser workflow execution.
- POST /agent/host/execute — local host capability execution.

Both routes are authenticated by a process-configured bearer token and exact Origin allow-list. The default API server binds to 127.0.0.1. After those local transport checks, the handler dispatches directly to ProcessSupervisor. The inspected W10 handler does not call W37/Core, validate a Core-issued Grant, claim an execution, or bind the request to a W14 execution identity. Therefore the W10 local API is an alternate ingress independent of the W14 → Core Claim path.

This is not evidence of an unauthenticated remote exposure: the default listener is loopback-only and a valid local bearer token is required. It is evidence that local bearer authentication is a separate trust boundary and is not equivalent to Core authorization.

F9 is NOT CLEARED for protected W70 execution. Source presence is confirmed; live PC reachability, active listener configuration, token custody and any production invocation remain NOT VERIFIED.

## 2. Source provenance and revision identity

Repository: hqtt2026-thevinhvtqni/room-meeting-ai
W10 source ref: work/10-computer-agent-mirror
W10 branch HEAD: 6722468e7b51f85498fbe43009c03aa0a1dea604
W10 code baseline: 950da09e08dd7de5bcc165d9aa115333022976c2
Baseline tree: 9bf7dbe5b0f4b966977da2c48362a2ade4122fac
Baseline CI: Work 10 Cross-Platform Verification, Run #275, ID 45196195961, SUCCESS.
Current W10 branch comparison with main at audit time: 279 commits ahead / 1,860 behind; merge base 4baf1a7afe6144bd03cd5a3059072b46999a92ac. This is a materially divergent branch. Do not merge or promote the branch wholesale.

The branch HEAD commit 6722468e is a documentation-only W10 audit disposition. The four implementation/test blobs below were read at both the code baseline and current W10 branch ref and matched exactly:

| File | Blob SHA |
|---|---|
| 10/COMPUTER-AGENT/04_CODE/agent_api.py | 73118d2583c54a61a1eef31584b57127c9959f45 |
| 10/COMPUTER-AGENT/04_CODE/process_supervisor.py | f48ab7f161185c86ff5c5fe873cff36ba01406dc |
| 10/COMPUTER-AGENT/04_CODE/host_operations.py | da45f779ee618dc9e703ce1dceea564e76bdcbdb |
| 10/COMPUTER-AGENT/05_TEST/test_http.py | a8abc61d158c4b52f417ed6e35892af999adefb9 |

Related exact source:
- 10/COMPUTER-AGENT/04_CODE/execution_worker.py — blob 16b947e9137c3794535bfe8fca98ac734e08ef7d
- 10/COMPUTER-AGENT/03_ARCHITECTURE/PC_HOST_CAPABILITY_CONTRACT.md — blob 038a3f40eb86771939a7e495a56b3862cdf152ac
- 10/COMPUTER-AGENT/06_EVIDENCE/W10_ROOM_HOP_INTEGRATION_BOUNDARY_HANDOFF_20261122.md — blob 41b0c2b8d2ced4dcf1fc9583adfd48e468da29ab

## 3. End-to-end source trace

### 3.1 Local startup and listener

05_TEST/START_WORK10_LOCAL.ps1:
1. Configures Work ID 10, API port 8787, Dashboard port 3010 and exact allowed Origin http://127.0.0.1:3010.
2. Generates a local bearer token and passes it to the API process.
3. Clears the parent-shell token before starting the static Dashboard process.
4. Starts 04_CODE/agent_api.py and waits for /health to report Work ID 10.
5. Default read root is the Work 10 directory. Writable and PowerShell roots are empty unless separately supplied with explicit switches.

agent_api.py calls serve() without overriding its host; serve() defaults to 127.0.0.1. The source launcher therefore creates a loopback-only local service by default. The source default/launcher port is 8787; a prior owner-PC conversation referenced 8790. Environment overrides or another launcher revision could explain that difference, but the live PC listener and exact runtime source were not inspected in this trace.

### 3.2 HTTP ingress controls

Handler.do_POST checks:
- Origin must be in COMPUTER_AGENT_ALLOWED_ORIGINS.
- Authorization must contain the configured Bearer token; missing/invalid token returns 401.
- Content-Type must be application/json; otherwise 415.
- Only /agent/execute and /agent/host/execute are accepted.
- Transfer-Encoding is rejected; Content-Length is capped at 1 MiB.
- Request JSON must be an object and route-specific fields are validated.

These are useful local transport and request-shape controls. Origin is a browser CSRF boundary, not an authenticated principal. The bearer token authenticates possession of a local shared secret; it does not identify a Core principal, Work Assignment, policy decision or W14 execution.

### 3.3 Two independent routes

Browser route:
POST /agent/execute
→ Action construction/field validation
→ verification schema validation
→ process-wide execution lock
→ ProcessSupervisor.execute(mode=browser)
→ execution_worker.py
→ AgentRuntime + Browser Adapter
→ result/evidence returned over worker stdout
→ ProcessSupervisor verifies worker correlation and process cleanup
→ HTTP response.

Host route:
POST /agent/host/execute
→ HostOperations.ALLOWED_OPERATIONS validation
→ process-wide execution lock
→ ProcessSupervisor.execute(mode=host)
→ execution_worker.py
→ HostOperations.execute(operation, arguments)
→ result/evidence returned over worker stdout
→ ProcessSupervisor verifies worker correlation and process cleanup
→ HTTP response.

The host operation allow-list contains:
- list_directory
- read_file
- write_file
- run_pytest
- run_powershell_script
- validate_acceptance_manifest

### 3.4 Authority finding

In the inspected agent_api.py handler and the route-to-worker payload, there is no Core authority URL/client call, no Grant validation, no Core Claim request, no principal/assignment/gate binding, and no caller-supplied grant_id, execution_id, nonce or expiry that is checked by Core.

The handler builds a local SafetyPolicy from process environment and passes it to ProcessSupervisor. ProcessSupervisor is an execution containment boundary, not an authorization authority. The W10 handoff document explicitly classifies this as a local operator API, not a ROOM-HOP remote identity/authorization API, and states that W14 consuming W10 is NOT IMPLEMENTED / NOT VERIFIED.

### 3.5 Process and operation containment

ProcessSupervisor:
- Windows: creates the worker atomically inside a named Windows Job Object using the Job List process-creation attribute; Job Object uses KILL_ON_JOB_CLOSE.
- POSIX: uses a limited process-group profile; hardened Linux is fail-closed unless the explicit limited-profile override is enabled. This is not cgroup-v2.
- Generates an internal run_id and request_id for each supervisor invocation.
- Verifies the returned worker request_id, inspects active Job Object/process-group members, records process-run evidence, and blocks if cleanup cannot be proven.

execution_worker.py reads one JSON request and invokes either AgentRuntime or HostOperations. The worker does not validate a Core Grant.

HostOperations:
- list/read/pytest are confined to configured allowed roots.
- write_file is blocked unless COMPUTER_AGENT_HOST_WRITABLE_ROOTS is configured.
- run_powershell_script is blocked unless Windows and explicit COMPUTER_AGENT_HOST_POWERSHELL_ROOTS are configured.
- run_pytest uses a fixed sys.executable -m pytest argument vector, rejects command-line flags, and uses shell=False.
- PowerShell runs only an existing allow-listed .ps1 file, also with shell=False.

Important limitation stated by PC_HOST_CAPABILITY_CONTRACT.md: path allow-lists are not an OS-level sandbox for code inside an approved pytest test or PowerShell script. Those scripts run with the local agent service account's privileges and must be trusted.

### 3.6 Replay and duplicate execution

The HTTP request does not carry a caller-bound idempotency key/nonce that is checked against a durable replay store. ProcessSupervisor creates a new run_id and request_id for each call. The process-wide lock serializes overlapping requests but does not deduplicate repeated requests. Therefore a repeated valid request can create a new worker and invoke the operation again after the first request completes.

Internal request_id correlation protects the parent/worker response association; it is not an external replay/idempotency control. No exactly-once side-effect guarantee is established.

## 4. Tests and CI evidence

### Existing test coverage

05_TEST/test_http.py exercises the real local HTTP API and isolated worker with a deterministic adapter:
- Missing/invalid bearer token is rejected.
- Host endpoint also requires bearer token.
- Hostile/missing Origin is rejected.
- JSON/body-size/preflight checks are exercised.
- Valid browser workflow, post-condition failure, destructive action denial and process-containment evidence are checked.
- Valid host list/read/write/pytest/validator operations are exercised through /agent/host/execute.
- Path traversal is rejected.
- The test config deliberately enables writable and PowerShell roots for its temporary test directory; this is test configuration, not proof those capabilities are enabled on the Owner PC.

05_TEST/test_host_operations.py checks path traversal/symlink escape, generic shell rejection, pytest flag rejection, write disabled by default, explicit overwrite, and PowerShell root restrictions.

05_TEST/test_process_containment.py checks exclusive HostOwnerLease generation and Windows Job Object worker/descendant cleanup; POSIX process-group cleanup is a limited profile.

### CI

W10 journal records Run #275 / ID 45196195961 on exact code baseline 950da09e08dd7de5bcc165d9aa115333022976c2:
- Windows Server 2022: 235 PASS / 0 FAIL / 0 SKIP.
- Ubuntu 24.04: 229 PASS / 0 FAIL / 2 expected SKIP.
- The W10 journal reports HTTP/API, host-operation, ProcessSupervisor, validator, Dashboard and headless Chromium fixture checks in that run.

This proves hosted CI behavior for the exact W10 code baseline. It does not prove physical Windows 10 behavior or Core/W14 integration.

### Missing F9-specific negative evidence

No inspected test demonstrates:
- /agent/execute or /agent/host/execute is denied when a Core Grant is absent/expired/revoked.
- W10 rejects a caller that has a local bearer token but no Core Claim.
- A repeated request with the same external execution ID/nonce is deduplicated.
- W14 is the only protected ingress to W10.
- A response lost after a side effect is reconciled without redispatch.
- The currently running Owner PC listener uses these exact source blobs and configuration.

Therefore F9 is source-confirmed, but its live reachability/configuration and runtime exploitability are NOT VERIFIED.

## 5. Finding register

| ID | Finding | Status | Consequence |
|---|---|---|---|
| F9-01 | W10 has independent local HTTP ingress at /agent/execute and /agent/host/execute | CONFIRMED — SOURCE | W10 can be called without entering W14 first if local bearer/Origin conditions are met |
| F9-02 | W10 handler does not validate Core Grant/Claim | CONFIRMED — SOURCE | Local bearer is a separate trust domain, not Core authorization |
| F9-03 | No external replay/idempotency key or durable dedupe in inspected request path | CONFIRMED — SOURCE | Repeated requests can dispatch a fresh worker |
| F9-04 | ProcessSupervisor provides process containment and cleanup, not permission authority | CONFIRMED — SOURCE | Containment does not close the Core authorization gap |
| F9-05 | W14 consuming W10 is documented NOT IMPLEMENTED / NOT VERIFIED | CONFIRMED — DOCUMENT + SOURCE SCOPE | No canonical W14→W10 mediated integration evidence |
| F9-06 | Current PC listener/source/configuration and live F9 invocation | NOT VERIFIED | No runtime reachability or production impact claim |
| F9-07 | F9-specific denial/replay/recovery tests | NOT PRESENT IN INSPECTED TESTS | Required regression coverage remains open |

## 6. Risk assessment and decision

F9 is a material architecture/control-plane gap for protected Work execution, not proof of an unauthenticated remote vulnerability. The local loopback and bearer controls reduce exposure, but they do not make the route Core-authorized. The host endpoint includes operations that can read files and run pytest; write and PowerShell require explicit roots, but allow-listed test/script code executes with the service account's privileges.

Decision:
- F9 = OPEN / BLOCKED for protected W70 execution and G1 release.
- Do not expose W10 API remotely.
- Do not treat the local bearer token or Origin as Core identity/authorization.
- Do not merge the divergent W10 branch into main.
- Do not change W10 code or Owner PC configuration in this trace.

Required next technical gate before F9 can be cleared:
1. Define the W14-owned, versioned W14→W10 provider contract.
2. Require a server-verifiable Core Grant/Claim bound to principal, Work, operation, root/scope, source revision, expiry and revocation.
3. Bind execution_id + nonce to a durable dedupe/claim record; replay must not redispatch.
4. Keep the local operator API separate from the protected cross-Work ingress, with distinct credentials/capabilities.
5. Add negative tests for no grant, wrong Work/operation/root, expired/revoked grant, duplicate/replay, lost response and uncertain side-effect recovery.
6. Run integrated W37/Core → W14 → W10 tests on exact source revisions; then separately verify the physical Windows 10 PC.

## 7. Non-actions and final status

- No source code modified.
- No W10 branch rebased or merged.
- No W14/W37/W24/W112/W113 source changed.
- No host command, local API call, process start/stop, PC access, runtime deployment or production action executed.
- No token or secret was requested, read or recorded.

Final: READ = DONE; TRACE = DONE; ANALYZE = DONE; source-level evidence review = DONE; F9 source finding = CONFIRMED; F9 runtime = NOT VERIFIED; F9 clearance = BLOCKED / OPEN.


## 8. Remediation addendum — 2026-12-09

### Implemented candidate
A focused W10 change was built on a dedicated branch and opened as PR #93:
- Branch: work/wp-co05-w10-f9-host-api-guard-20261209
- PR: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/pull/93
- Head: 1e201c1ed6941303c01048faa2983d9f3e29f533
- Base: work/10-computer-agent-mirror at 6722468e7b51f85498fbe43009c03aa0a1dea604
- Changed files: .github/workflows/w10-f9-host-api-guard.yml; 10/COMPUTER-AGENT/04_CODE/agent_api.py; 10/COMPUTER-AGENT/05_TEST/test_http.py.

The legacy local host-operation endpoint POST /agent/host/execute is now disabled by default through COMPUTER_AGENT_LOCAL_HOST_API_ENABLED=0. POST and CORS preflight return 403 while disabled. It is enabled only by explicit local-operator opt-in. /health reports enabled=false/true and labels this trust domain LOCAL_OPERATOR_ONLY_NOT_CORE_AUTHORIZED. The test suite explicitly opts in for its positive host-operation cases, then starts a separate disabled server and verifies POST/preflight denial and zero worker dispatch. The browser route /agent/execute remains a separate local operator browser workflow; it is not represented as Core-authorized.

### Verification
GitHub Actions workflow W10 F9 Local Host API Guard, run #1 / ID 48318047985, exact head 1e201c1ed6941303c01048faa2983d9f3e29f533.
- Ubuntu latest / Python 3.12: SUCCESS; test_http.py reports HTTP API tests: ALL PASSED.
- Windows latest / Python 3.12: SUCCESS; test_http.py reports HTTP API tests: ALL PASSED.
- Both logs show the new default-disabled, POST denial, preflight denial and no-worker-dispatch checks PASS.
- Both jobs emitted a non-blocking actions/checkout post-job warning because .gitmodules contains no URL for submodule path room-meeting-ai; job conclusions remained SUCCESS.
- This is focused HTTP API verification, not the full Work 10 suite or physical Windows 10 acceptance.

### Revised disposition
- Local host-operation alternate ingress: MITIGATED IN CANDIDATE (default-off; explicit local operator opt-in remains possible).
- Local browser operator route: remains a separate local operator capability, not Core-authorized.
- W14→W10 protected dispatch: NOT IMPLEMENTED / NOT VERIFIED.
- Core Claim/nonce validation at W10 provider boundary: NOT IMPLEMENTED / NOT VERIFIED.
- Live PC listener/configuration and physical Windows 10: NOT VERIFIED.
- PR #93 is OPEN / DRAFT / UNMERGED. The mitigation is not active on main or Owner PC until separately accepted and deployed.

Therefore the source defect has a tested mitigation candidate, but F9 is not cleared for protected W70 execution and G1 remains CLOSED. No merge, deployment, PC change or live execution was performed.
