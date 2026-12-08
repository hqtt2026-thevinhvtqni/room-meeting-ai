# WP-CO05 — KA EXECUTION PACK: SECURITY GATES 0–3
Date: 2026-12-09
Status: READY FOR KA IMPLEMENTATION ON ISOLATED CANDIDATE BRANCHES
Authority: Anh Vinh delegated technical execution to Xu for WP-CO05. This pack delegates implementation to Ka within the boundaries below.
Execution gate: CLOSED
VS1: NOT AUTHORIZED
Production / PC deployment: NOT AUTHORIZED

## 0. Mission and expected outcome

Ka is assigned one consolidated work package to implement and prepare verification for Security Gates 0–3 as a coherent candidate, rather than stopping for approval after each subtask.

Target:
1. Remove all unauthenticated W10 HTTP execution ingress from the integrated W10 candidate while preserving only explicitly approved non-executing health/diagnostic behavior.
2. Enforce W10-side fail-closed allow-list for exactly `browser.observe.blank.v1`; reject all legacy Action-list operations and unknown fields at the W10 ingress.
3. Make Chromium execution deterministic and isolated: ephemeral profile/context, no user profile/cookies/extensions/downloads, no external debugging endpoint, fixed `about:blank`, no navigation capability.
4. Implement Windows Job Object containment before browser process work; require `KILL_ON_JOB_CLOSE`; prove descendant termination and fail closed if containment cannot be established.
5. Produce complete automated tests, regression tests, CI evidence, a Windows-host test harness and a handoff suitable for an independent Test Expert.
6. Do not open Gate 4 (Named Pipe) or any execution gate. Do not claim Gate 0–3 PASS until independent approved Windows Execution Host evidence and review exist.

Ka must carry all work through to a coherent candidate implementation and handoff in one assignment. Do not ask Anh Vinh for routine technical decisions. If a hard blocker makes a safe implementation impossible, record it with exact source evidence and finish all independent safe work; do not weaken a security gate to manufacture completion.

## 1. Source baseline and repository boundaries

### W10
Repository: `hqtt2026-thevinhvtqni/Computer-Agent`
Inspected source baseline on `main`:
- `04_CODE/agent_api.py` blob `44e16cf75af614b93146f86863beceaf445c35e6`
- `04_CODE/agent_runtime.py` blob `e8153c180afc571efc5fe3e2b2afdee3afc88d13`
- `04_CODE/models.py` blob `e6779ce86b0990cd7cbc795c99e016da347214fb`
- `04_CODE/browser_adapter.py` blob `8e176d07a0f83d0431e16aba221c6e83adc7fa63`
- `05_TEST/test_p0_p5.py` blob `af730f03f5116b5f82a8b44886c8543e4b3dde21`
- `05_TEST/e2e_real_browser.py` blob `3add64344a5353411e2879642838cf561d09d751`

Existing Work 10 is independent. Do not change its `main`, specification, public behavior, or unrelated Work 10 workflows. Create a new isolated candidate branch from the exact inspected W10 main commit. Do not reuse or overwrite the existing dirty local clone. No changes to PC checkout.

### W14 / WP-CO05
Repository: `hqtt2026-thevinhvtqni/room-meeting-ai`
Candidate branch: `work/wp-co05-r04-build-20261208`
Latest known audit addendum commit: `ccb5d847e27013b2836f511dabc674aec1eec88a`
Latest audit addendum:
`docs/work-70/WP-CO05_GATE_0_3_SOURCE_TRACE_ADDENDUM_20261209.md`

Read-only findings:
- W14 `execution_host/server.py` exposes `POST /execute`, verifies Core Grant, then currently calls W14 local `host.execute_work()`.
- W14 `ExecutionRequest` still has free-form `command`, `run_test`, and `collect_artifacts`.
- W14 `execution_host/host.py` uses local `subprocess.Popen`.
- W14 `execution_host/workspace_lease.py` currently has an unconditional fail-closed `require_workspace_lease_integration()` error before ledger claim/launch. Preserve this guard; do not remove it or enable local subprocess execution.
- W14 Core Grant `_ALLOWED_OPERATIONS` currently does not contain `browser.observe.blank.v1`.
- W14 transport hardening tests exist but do not prove Windows execution containment.

Ka may add a concise W14 integration note to the WP-CO05 handoff, but must not modify W14 execution semantics in this assignment unless required to preserve fail-closed behavior. No Core policy activation or credentials.

## 2. Gate 0 — eliminate W10 HTTP execution bypass

### Required implementation
- In the W10 integrated candidate, remove/disable every HTTP route capable of causing browser actions or process execution. Do not merely hide the route, change its URL, or rely on CORS/loopback.
- Prefer removing the HTTP execution server from the integrated runtime entry point. If a compatibility HTTP server must remain for unrelated Work 10 use, it must be a separately built/started mode that is not enabled in the WP-CO05 integrated profile; default integrated profile must fail closed and expose no execution route.
- A health-only endpoint may remain only if it cannot accept commands, mutate state, launch a browser, or invoke AgentRuntime.
- Search all W10 source, scripts, service definitions, alternate entry points, tests, and docs for HTTP listeners and routes. Inventory every listener and prove there is no second execution path.
- Do not treat OPTIONS/CORS changes as closure.
- Preserve independent Work 10 main branch behavior; candidate-only changes.

### Required negative tests
- Direct POST to legacy `/agent/execute` is refused or no listener exists.
- Try alternate paths, methods, trailing slash, case variants, encoded path, malformed JSON, and route aliases where router behavior makes relevant.
- Prove rejected requests do not call AgentRuntime, create browser processes, or change state (spy/mock + process observation).
- Health route, if retained, is read-only and cannot reach AgentRuntime.
- Test every discovered alternate HTTP entry point.
- Include a repository-wide static inventory test or explicit route inventory report; explain limits of static search.

### Gate 0 acceptance
No HTTP execution ingress is reachable in integrated W10 mode. All negative tests pass. No browser/process launch occurs from HTTP attempts. Any compatibility server is demonstrably disabled in integrated mode.

## 3. Gate 1 — W10-enforced operation allow-list

### Exact operation
Only:
`browser.observe.blank.v1`

Contract:
- Protocol version explicitly fixed.
- Exact operation ID and immutable schema digest required.
- Parameters must be exactly an empty object `{}` (no unknown keys).
- No task string, Action list, selectors, arbitrary URL, shell command, path, script, environment, verification instructions, or caller-supplied identity.
- W10 must validate the operation and schema hash itself before any browser/process creation.
- Reject by default. Do not translate legacy Action arrays into the new operation.
- No compatibility fallback to `navigate`, `click`, `type`, `extract`, `download`, or other existing actions.
- Bind a unique execution ID, Grant ID, nonce, expiry and request digest in the future authenticated ingress envelope. This assignment may define parser fields but must not implement Gate 4 Named Pipe or pretend caller-provided fields authenticate identity.

### Required negative tests
At the W10 ingress and runtime boundary, reject:
- `navigate`, `click`, `type`, `key_press`, `scroll`, `wait`, `extract`, `screenshot`, `download`, `close`;
- raw `command`, `task`, `actions`, `verification`, `url`, `path`, `env`, and all unknown fields;
- missing operation ID, wrong version, wrong schema digest, expired grant metadata, empty/missing nonce, duplicate or malformed IDs, non-empty params, null params, arrays in place of objects, wrong types, oversized payloads, duplicate JSON keys if parser can detect them;
- schema mutation with same operation version.
All rejections must happen before creating browser or child processes.

### Gate 1 acceptance
W10 runtime has a dedicated typed VS1 handler. Legacy Action model may remain for independent Work 10 code paths, but is unreachable from the WP-CO05 integrated ingress. Only exact VS1 operation can enter the handler.

## 4. Gate 2 — Chromium isolation

### Required implementation
- Use a fresh ephemeral browser context/profile for every execution. Do not reuse a persistent user profile.
- No user cookies, credentials, local storage, extensions, downloads, or browser profile state.
- Fixed target is `about:blank`; no navigation API or user-controlled URL parameter exists on the VS1 handler.
- Verify actual page URL is exactly `about:blank` before and after observation; unexpected URL means fail closed and do not return PASS.
- Return bounded output only; default maximum 4 KiB for visible text and strict title/URL limits. No arbitrary file export.
- Disable remote debugging / CDP TCP listener and any externally attachable debugging endpoint. Do not claim this solely from an assumed Playwright default; inspect effective launch arguments and runtime listeners on Windows host.
- Explicitly define launch arguments and context settings; document why each is required.
- Close context/browser on all success and failure paths. Do not release Job Object or lease until process termination is independently confirmed.
- Redact secrets and avoid collecting browser environment/profile data.

### Required tests
- Assert new isolated context per execution and distinct temporary profile/context state.
- Seed a separate test user profile with a sentinel cookie/local-storage item; prove VS1 cannot read it.
- Prove extensions and downloads are unavailable.
- Prove no navigation field/method is accepted; attempt navigation through every exposed input and ensure rejection before browser start.
- Observe page remains `about:blank` before and after.
- Inspect process command line and listening TCP ports on Windows host; prove no remote debugging endpoint is exposed.
- Inject failures at browser launch, context creation, observation, and close; prove cleanup and fail-closed status.

## 5. Gate 3 — Windows Job Object containment

### Required implementation
- Windows-specific process supervisor creates a Job Object with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` (or exact equivalent documented constant).
- Create browser process in a suspended/controlled state where supported, assign to Job Object before allowing it to execute; if safe pre-assignment cannot be guaranteed, fail closed.
- Configure and verify Job Object limits. Do not silently fall back to parent-process-only cleanup.
- Chromium and every descendant/helper process must belong to the Job Object.
- Keep Job Object handle alive for the complete browser lifetime.
- On success, failure, cancellation, or W10 host termination, closing the owning Job Object must terminate all contained processes.
- Do not release source/temporary resource leases until job is confirmed empty and browser processes are gone.
- If nested-job restrictions, permissions, OS build behavior, or assignment failures prevent containment, reject before browser work begins.
- Capture process IDs, parent-child tree, Job Object configuration, assignment result, termination events, and post-termination process absence.

### Required tests
- Process tree test with a child and grandchild spawned by a controlled fixture.
- Closing Job Object kills all descendants.
- W10 worker crash/forced termination kills descendants.
- Assignment failure prevents child from running.
- Browser launch failure and timeout still terminate all descendants.
- Race tests around process creation, assignment, cancellation, and handle close.
- Prove no process escapes the Job Object.
- Run on the exact approved Windows build and account context. Linux CI may test parser/state logic but is not evidence of Windows Job Object behavior.

## 6. Cross-gate and regression suite

- Run existing W10 Work 10 offline suite unchanged where possible; record exact tests and results. If changes are needed, preserve original tests and explain compatibility.
- Add new WP-CO05-only test suite; do not relabel old Action Contract tests as VS1 evidence.
- Run lint/type/static checks available in repo.
- Add static search/report for HTTP listeners, execution routes, alternate launch entry points, subprocess creation and browser actions.
- Add fault injection at each irreversible boundary.
- Test every denial happens before process creation.
- Add an explicit regression that W10 legacy HTTP API cannot execute in integrated mode while independent Work 10 mode remains unchanged.
- Provide CI workflow for deterministic non-Windows tests. Mark Windows-only tests as NOT RUN until executed on the approved Windows Execution Host.
- No test result may be represented as PASS without exact command, environment, commit SHA, exit code and raw log.

## 7. Deliverables required from Ka

Ka must deliver one consolidated handoff containing:

1. Candidate W10 branch name and base commit SHA.
2. All changed file paths, per-file purpose, and source diff summary.
3. Gate 0–3 implementation details and security invariants.
4. Route/listener inventory and alternate execution path analysis.
5. Test inventory: old regression, new positive, new negative, fault injection, static checks.
6. Exact commands, environment, Python/Playwright versions, Windows build if available, exit codes, and raw CI/local logs.
7. CI run URL and commit SHA for non-Windows tests.
8. Explicit list of Windows-only tests not run.
9. Independent Test Expert runbook with exact setup, commands, expected results, evidence paths, and rollback/reset steps.
10. Updated SHA-256 manifest generated from actual artifacts.
11. Updated WP-CO05 handoff linking source branch, commits, test evidence and blockers.
12. A clear verdict per gate: IMPLEMENTED-UNVERIFIED, TESTED-IN-CI, WINDOWS-VERIFIED, BLOCKED, or NOT RUN. Never collapse these states into a generic PASS.

Ka must not use readback of its own handoff as independent review. Xu will review the candidate diff and handoff; an independent Test Expert must run the Windows suite.

## 8. Strict prohibitions / authority boundary

- Do not modify W10 `main`, W14 `main`, Core `main`, or unrelated Work 10 workflows.
- Do not modify the user's PC checkout, local environment, service configuration, Windows policies, firewall, registry, credentials, secrets, or running processes.
- Do not start/stop/restart any PC service or listener.
- Do not call W10/W14/Core execution APIs.
- Do not merge, deploy, release, or open execution gate.
- Do not implement Named Pipe, SID/PID/image authentication or Gate 4 in this package.
- Do not remove W14's unconditional workspace-lease fail-closed gate or enable W14 local subprocess fallback.
- Do not enable Core policy for VS1.
- Do not claim exactly-once delivery.
- Do not claim Gate 0–3 PASS based only on unit tests, Linux CI, source inspection, or self-review.
- Preserve all existing dirty checkouts and candidate branches. Work only on fresh isolated Git candidate branches and preserve commit ancestry.

## 9. Stop conditions

If any requirement cannot be safely implemented:
- stop that specific path before weakening the invariant;
- complete other independent work;
- document exact file/line, failure mode, test evidence and decision needed;
- mark affected gate BLOCKED or IMPLEMENTED-UNVERIFIED;
- do not move on to Gate 4.

If source baseline differs from the hashes above, Ka must first record the actual baseline and perform a scoped diff. Do not overwrite or silently rebase existing work.

## 10. Final handoff format

Return one final consolidated report:
- Problem / exact source evidence
- Candidate branch + base/HEAD commit
- Implemented changes
- Tests attempted + exact evidence
- Per-gate status
- Remaining blockers / missing conditions
- Independent Test Expert runbook
- Rollback procedure
- SHA-256 manifest

Required terminal state after Ka completes:
- Candidate implementation may be ready for independent testing.
- Gate 0–3 remain NOT VERIFIED until independent approved Windows Execution Host evidence is reviewed.
- Gate 4 NOT AUTHORIZED.
- VS1 NOT AUTHORIZED.
- Execution gate CLOSED.
