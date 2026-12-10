# WP-CO-05 R-04 — W10 Source Reconciliation (B2b.5E)

Status: SOURCE RECONCILIATION COMPLETE; LOCAL BRANCH / RUNTIME NOT VERIFIED
Date: 2026-12-10
Parent: PR #100
Task 3 pinned W10 commit: `3c7faa044b52e20776e3074497d2fa27f24d63ec`
PR #100 inspected head: `394236b5ae23d723c61a31ffbaf27175675c0b39`

## 1. Question

Does the W10 source used by the Task 3 PC acceptance test match the W10 source snapshot previously used for the B2b.5D session/desktop audit and the W10 files carried at the current PR #100 head?

## 2. Exact source evidence

At Task 3 pinned commit `3c7faa044b52e20776e3074497d2fa27f24d63ec`:

| File | Blob SHA | Relevant source fact |
|---|---|---|
| `10/COMPUTER-AGENT/04_CODE/agent_api.py` | `15c418b9ade0e5efbd85f381a70b5149b31b8ba9` | 448 lines; `COMPUTER_AGENT_HEADLESS` defaults to `0`; constructs `PlaywrightBrowserAdapter(HEADLESS)`; loopback `ThreadingHTTPServer`; routes include `/agent/execute` and `/agent/host/execute`. |
| `10/COMPUTER-AGENT/04_CODE/browser_adapter.py` | `9f2c847448f3c15f2cd972fb40ca0bef20e6260e` | 187 lines; Playwright Chromium launch uses `headless=self.headless`; keyboard/mouse/screenshot operations are page-level Playwright calls. |
| `10/COMPUTER-AGENT/04_CODE/agent_runtime.py` | `7283cf113b01b951b56a204fbbc177ef8b400523` | 580 lines; runtime delegates actions to the adapter; screenshot boundary logic is present. |
| `10/COMPUTER-AGENT/04_CODE/models.py` | `bd6fef4a3a301a4fa3ac7e4c9229a893fea1393d` | Action and result model definitions. |

At PR #100 inspected head `394236b5ae23d723c61a31ffbaf27175675c0b39`:

| File | Blob SHA | Comparison |
|---|---|---|
| `agent_api.py` | `44e16cf75af614b93146f86863beceaf445c35e6` | Different blob; 45 lines versus 448 at Task 3. |
| `browser_adapter.py` | `8e176d07a0f83d0431e16aba221c6e83adc7fa63` | Different blob; 125 lines versus 187 at Task 3. |
| `agent_runtime.py` | `e8153c180afc571efc5fe3e2b2afdee3afc88d13` | Different blob; 171 lines versus 580 at Task 3. |

These PR #100 W10 blobs match the previously audited GitHub-main snapshot blobs. The source revisions are therefore NOT byte-identical to the Task 3 pinned W10 source. Do not cite the PR #100/main blobs as the exact Task 3 implementation.

## 3. Reconciled behavior

The exact Task 3 pinned source independently confirms the bounded B2b.5D finding:

- W10's inspected implementation is Playwright/Chromium browser automation.
- The default `COMPUTER_AGENT_HEADLESS=0` selects headed Chromium in the process launch context.
- `page.keyboard`, `page.mouse`, and `page.screenshot` operate on the browser page; they are not proof of arbitrary Windows desktop input, UI Automation, or native window control.
- The API binds to loopback and exposes a local HTTP execution interface; this source does not establish a Windows service contract or the actual process identity/session at runtime.
- Thus Session 0 is not proven to block the current browser-page workload, but headed visibility in the logged-on user's session remains a product/runtime requirement that source alone cannot settle.

The Task 3 and PR #100 versions differ materially in file size and implementation details. This reconciliation establishes equivalent high-level browser-only capability from the inspected lines, NOT full behavioral parity, regression equivalence, or proof that the current local W10 branch matches either revision.

## 4. DACL/handle design disposition

Keep the matrix in `WP-CO-05_R04_BROKER_SESSION_DACL_HANDLE_MATRIX_20261210.md` as a conceptual proposal only. Its principal boundaries remain:

- SYSTEM: explicit recovery/administrative path.
- Broker service SID: minimum explicit namespace, snapshot provisioning/sealing, lease and evidence lifecycle rights; no assumed Generic All.
- W14: authenticated IPC only; no direct namespace/snapshot mutation.
- Worker SID: read/list/traverse/execute on sealed snapshot; write only inside isolated output/cache/temp; no delete-child, WRITE_DAC, WRITE_OWNER, or broker-root mutation.
- Optional interactive user agent: no broker token, signing key, lease authority, or snapshot namespace rights.

Owner candidate remains SYSTEM for the protected namespace to avoid granting the broker implicit owner-derived WRITE_DAC authority. Broker positive rights must be explicitly granted and natively tested; W14/worker negative rights must be independently verified. Exact numeric masks, inheritance flags, owner semantics, share modes, and cleanup rights remain UNAPPROVED until target-build native AccessCheck and adversarial tests pass.

## 5. Limits and next gate

- GitHub source at the exact Task 3 pinned commit was fetched and blob-identified.
- Current local W10 branch and runtime process/session/token were not inspected in this source-only step.
- No native Win10 19045 LocalSystem acceptance was run by this reconciliation.
- No ACL, account, service, privilege, source implementation, or local machine state was changed.
- B2b.5E source reconciliation: DONE (GitHub source scope).
- B2b.5 native acceptance: NOT RUN / BLOCKED.
- B2b.6 restricted token + suspended Job Object launch: NOT STARTED.
- B3 W14↔W10 lease integration: NOT STARTED.
- R-04 remains BLOCKED / NOT PASS; W14 HTTP 503 and G1 remain CLOSED.
