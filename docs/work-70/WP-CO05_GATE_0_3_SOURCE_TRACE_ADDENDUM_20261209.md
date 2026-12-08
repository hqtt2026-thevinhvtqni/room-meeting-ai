# WP-CO05 — Gate 0–3 Source Trace Addendum
Date: 2026-12-09
Disposition: READ-ONLY SOURCE AUDIT / SECURITY GATES NOT VERIFIED

## 1. Scope and method

This addendum records a read-only source inspection against:
- W14 candidate ref: `work/wp-co05-r04-build-20261208` in `hqtt2026-thevinhvtqni/room-meeting-ai`.
- W10 source ref: `main` in `hqtt2026-thevinhvtqni/Computer-Agent`.

No source was changed. No tests were executed. No HTTP/API endpoint was called. No PC checkout, service, process, or configuration was touched. GitHub code-search results were used only for discovery; conclusions below are limited to the exact files and blob hashes listed. A no-result code search is not proof of global absence.

## 2. Findings by gate

### Gate 0 — W10 HTTP execution bypass

**Disposition: BLOCKED — source-level bypass confirmed; runtime listener NOT TESTED.**

Inspected W10 `04_CODE/agent_api.py`, blob `44e16cf75af614b93146f86863beceaf445c35e6`:
- Starts `ThreadingHTTPServer(("127.0.0.1", PORT), Handler)`, default port 8787.
- Accepts `POST /agent/execute`.
- Parses caller JSON fields `task`, `actions`, and `verification`, constructs `Action` objects, and directly calls `AgentRuntime(...).execute(...)`.
- No authentication, Core Grant, W14 service identity, or authenticated IPC check is present in this handler.
- Adds `Access-Control-Allow-Origin: *`; CORS is not an authentication boundary.
- Loopback binding limits network reachability but does not prevent another local process from connecting.

The inspected endpoint is a direct W10 execution path that does not traverse the W14 dispatch ledger or W14-to-W10 peer authentication. This is a source-level finding, not a claim that a listener is currently running on the approved Execution Host.

### Gate 1 — W10-enforced VS1 operation allow-list

**Disposition: BLOCKED — current runtime explicitly supports operations outside VS1.**

Inspected W10:
- `04_CODE/models.py`, blob `e6779ce86b0990cd7cbc795c99e016da347214fb`.
- `04_CODE/agent_runtime.py`, blob `e8153c180afc571efc5fe3e2b2afdee3afc88d13`.
- `05_TEST/test_p0_p5.py`, blob `af730f03f5116b5f82a8b44886c8543e4b3dde21`.
- `05_TEST/e2e_real_browser.py`, blob `3add64344a5353411e2879642838cf561d09d751`.

The canonical action set contains 11 actions: `observe`, `navigate`, `click`, `type`, `key_press`, `scroll`, `wait`, `extract`, `screenshot`, `download`, and `close`. `AgentRuntime` dispatches these actions to the browser adapter. Existing offline tests explicitly exercise `navigate`, `click`, and `type`; the real-browser E2E script exercises a multi-action workflow including navigation, click, typing, keyboard, scrolling, extraction, screenshot, and download.

These tests may support the existing Work 10 Action Contract. They do not prove the VS1 allow-list. No W10-side enforcement for the single operation `browser.observe.blank.v1` was found in the inspected runtime files.

### Gate 2 — Chromium profile and navigation isolation

**Disposition: NOT VERIFIED.**

Inspected W10 `04_CODE/browser_adapter.py`, blob `8e176d07a0f83d0431e16aba221c6e83adc7fa63`:
- Launches Chromium through Playwright using `chromium.launch(headless=...)`.
- Creates a page using `browser.new_page(accept_downloads=True)`.
- Exposes a `navigate(url)` method that accepts a caller-supplied URL.
- The inspected file does not define a VS1-only fixed URL guard, explicit launch-argument policy, explicit profile-directory policy, or an enforcement check that the page remains `about:blank`.

The source inspection does not establish whether a debugging endpoint is exposed at runtime, nor does it prove whether any external process can attach to the browser. Those require configuration/runtime evidence. No claim is made that a debugging port is definitely open.

### Gate 3 — Windows Job Object and descendant containment

**Disposition: NOT VERIFIED; no Job Object evidence in inspected W10 execution files.**

The inspected W10 API, runtime, and browser adapter do not show Windows Job Object creation, process assignment, `KILL_ON_JOB_CLOSE`, or descendant termination verification. Bounded GitHub code searches for `win32job`, `KILL_ON_JOB_CLOSE`, `CreateJobObject`, `AssignProcessToJobObject`, and `JobObjectExtendedLimitInformation` returned no indexed matches in the W10 repository. Search-index no-results are not proof that no such code exists elsewhere.

The inspected W14 `execution_host/host.py`, blob `631e786da2aa6969fe501c81ec1d89736e1cfc92`, uses `subprocess.Popen` and parent-process cleanup. This is not evidence of Windows Job Object containment and is not an acceptable substitute for W10 process ownership.

## 3. Additional W14/Core contract blockers

These findings are not a substitute for Gate 0–3. They affect whether the proposed VS1 can be dispatched after those gates pass.

### W14 HTTP route and local executor

Inspected W14 `execution_host/server.py`, blob `1f3947810001095c4e84e0b70ef608bf94ee5c57`:
- Exposes `POST /execute`.
- Requires configured W14 Bearer token and validates the Core Grant online.
- Builds `WorkContext` from the validated grant, not caller-supplied workspace fields.
- Parses caller `execution_request` into `ExecutionRequest`.
- Calls `self.host.execute_work(ctx, req)` after source digest and workspace lease checks.

Inspected W14 `execution_host/models.py`, blob `3c0a2d105b090c78c0357b02d16dc0e9b166bb35`: `ExecutionRequest` still includes free-form `command`, `timeout_seconds`, `collect_artifacts`, and `run_test`.

Inspected W14 `execution_host/host.py`, blob `631e786da2aa6969fe501c81ec1d89736e1cfc92`: `execute_work()` calls `execute_command()`, which launches local `subprocess.Popen`. This is not W10 dispatch.

Important current safety fact: W14 `execution_host/workspace_lease.py`, blob `c3d4dd59e6c1eed103cedd2e6cb7cfe9e27c9eab`, defines `require_workspace_lease_integration()` to unconditionally raise `WorkspaceLeaseError("immutable_workspace_lease_not_integrated")`. The inspected W14 server calls this fail-closed gate before ledger claim and before `host.execute_work()`. Therefore the current candidate route should block before local process launch; this does not mean the W14-to-W10 dispatch path exists.

### Core Grant operation vocabulary mismatch

Inspected W14 `execution_host/core_grant.py`, blob `b40d4fb4a6b84007733879e81e6db143b091a9f5`: its `_ALLOWED_OPERATIONS` currently contains `list_directory`, `read_file`, `write_file`, `run_pytest`, `run_powershell_script`, and `validate_acceptance_manifest`. It does not contain `browser.observe.blank.v1`.

The inspected W14 server does not map a typed VS1 operation ID to a fixed W10 operation; it constructs the general `ExecutionRequest`. The Core/W14 operation registry and exact schema-hash binding therefore remain unresolved for VS1.

## 4. Existing test evidence — scope limitation

The inspected W10 offline test file and offline matrix cover the existing general Action Contract, including positive `click`/`type` cases. The matrix explicitly excludes real Chromium launch and real-browser E2E from offline execution. The real-browser E2E script itself uses broad navigation and interaction operations. None of these source files is an independent Gate 0–3 execution log.

No tests were run in this audit. No runtime listener or Windows host behavior was tested. No independent Test Expert evidence was supplied or generated.

## 5. Required next actions

1. Gate 0: remove/disable W10 HTTP execution ingress and add a negative test proving direct HTTP execution is rejected on the approved Windows host. Keep any health-only endpoint non-executing.
2. Gate 1: add W10-side, fail-closed validation accepting only the exact `browser.observe.blank.v1` operation and its fixed empty/bounded parameter schema. Test rejection of all legacy actions and unknown fields at the W10 ingress.
3. Gate 2: specify and verify the exact Chromium launch configuration, isolated ephemeral profile/context, fixed `about:blank` target, no persistent user profile/extensions/downloads, and no externally reachable debugging interface.
4. Gate 3: implement and independently verify Job Object assignment before untrusted browser work can run; prove `KILL_ON_JOB_CLOSE` terminates Chromium and every descendant before resource release.
5. Only after Gates 0–3 pass: implement authenticated W14→W10 IPC and reconcile Core Grant operation/schema hash/nonce/expiry with the VS1 operation.
6. Test Expert must run on the approved Execution Host and provide original logs, host/build identity, source commit hashes, exact commands, exit codes, and test inventory. Xu's source review is not independent test evidence.

## 6. Current disposition

| Item | State |
|---|---|
| Gate 0 — W10 HTTP bypass | BLOCKED — source-level bypass confirmed; live host NOT TESTED |
| Gate 1 — W10 VS1 allow-list | BLOCKED — current action set broader than VS1 |
| Gate 2 — Chromium isolation | NOT VERIFIED |
| Gate 3 — Job Object | NOT VERIFIED |
| W14 local subprocess fallback | Present in source, currently blocked by unconditional workspace-lease gate |
| VS1 Core/W14 operation binding | BLOCKED — operation absent from W14 allow-list |
| Named Pipe | NOT IMPLEMENTED |
| Independent Gate 0–3 test run | NOT RUN |
| Execution gate | CLOSED |
| VS1 | NOT AUTHORIZED |
| R-04 | NOT PASS |

This addendum is source-trace evidence only. It does not authorize source changes, merge, deployment, service restart, local PC checkout changes, API execution, or opening any execution gate.
