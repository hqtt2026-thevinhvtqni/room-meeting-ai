# WP-CO-05 R-04 — W10 Session & Desktop Boundary Audit (B2b.5D)

Status: SOURCE AUDIT COMPLETE; TARGET RUNTIME / CURRENT W10 BRANCH NOT VERIFIED
Date: 2026-12-10
W10 source snapshot: room-meeting-ai commit 1c4ad62ffaeb9dd7b09da8fc160ea7f2534c39c4
W10 files reviewed by blob:
- 10/COMPUTER-AGENT/04_CODE/agent_runtime.py — e8153c180afc571efc5fe3e2b2afdee3afc88d13
- 10/COMPUTER-AGENT/04_CODE/agent_api.py — 44e16cf75af614b93146f86863beceaf445c35e6
- 10/COMPUTER-AGENT/04_CODE/browser_adapter.py — 8e176d07a0f83d0431e16aba221c6e83adc7fa63
- 10/COMPUTER-AGENT/04_CODE/models.py — e6779ce86b0990cd7cbc795c99e016da347214fb
- 10/COMPUTER-AGENT/03_ARCHITECTURE/COMPUTER_AGENT_ARCHITECTURE.md — 023db1431d4cafe614b58cbe78dee98a17f8e4f0
- 10/COMPUTER-AGENT/03_ARCHITECTURE/SAFETY_POLICY.md — 4c1e4d872586ef325489a1ee8b6dd482cfa1c1aa
- 10/COMPUTER-AGENT/03_ARCHITECTURE/ACTION_CONTRACT.md — 99318aeec14b37959441eed3297319f21a1de365
- 10/COMPUTER-AGENT/03_ARCHITECTURE/WORKFLOW_CONTRACT.md — 1dc4130eae4c820e99164b4039fa754a9a550657

## 1. Findings

1. The reviewed W10 implementation is a browser automation agent, not a native Windows desktop-control agent:
   - agent_api.py constructs PlaywrightBrowserAdapter and exposes /agent/execute.
   - browser_adapter.py uses Playwright sync API, Chromium launch, BrowserContext/Page operations, DOM locators, page.keyboard, page.mouse, page.screenshot.
   - No native Windows desktop APIs such as SendInput, UI Automation, Win32 window/desktop APIs, or direct OS mouse/keyboard injection were found in the reviewed implementation files.
2. The architecture document uses the broad product label "browser/computer agent" and lists screenshot/UI inspection, click, type, key_press and scroll, but its implementation phases explicitly identify P1 as PlaywrightBrowserAdapter and P3/P5 as real-browser E2E. The concrete implementation resolves the ambiguity: current checked source actions are browser-page actions.
3. The Playwright adapter launches Chromium with headless controlled by COMPUTER_AGENT_HEADLESS (default "0"), then creates a new browser page. This is a visible browser window in an interactive launch context, but it is not equivalent to controlling the user's Windows desktop, arbitrary applications, shell windows, or other processes.
4. The HTTP API binds ThreadingHTTPServer to 127.0.0.1 and accepts /agent/execute. This is a local browser-task API, not a Windows service contract. The source alone does not prove runtime process identity, session ID, integrity level, service status, or deployment mode.
5. The checked safety policy is a specification. It describes Work-bound screenshot/extract/download and destructive-action policy, but the reviewed API/runtime files do not establish an OS-level desktop boundary or authenticated service-to-interactive-agent IPC.
6. The source snapshot is GitHub main at 1c4ad62. It is not proven to be the same revision as the W10 local acceptance clone used for Task 3 (pinned W10 commit 3c7faa044b52e20776e3074497d2fa27f24d63ec), nor the currently inspected W10 branch. Do not infer parity.

## 2. Answer to the Session 0 question

For the implementation actually reviewed, a LocalService broker does NOT need to drive the interactive desktop: Playwright browser automation can be a separate headless/browser worker, provided its browser profile, filesystem, network, and process permissions are bounded.

If ROOM-HOP requires the separate capability "control arbitrary applications on the logged-in Windows desktop", that capability is not evidenced in this W10 source snapshot. It must be treated as a distinct future adapter/agent and separately specified. It must not be silently conflated with Playwright browser automation.

A service in Session 0 should not be assumed to control the user's interactive desktop. If native desktop control is later required, keep the privileged broker in Session 0 and introduce a separately authenticated per-user interactive agent. The interactive agent must not receive broker authority, namespace write rights, or a privileged token. IPC must bind user SID, session ID, process identity, Work/Grant, nonce, expiry and replay protection.

## 3. Revised architecture implication

Preferred separation for further design:
- W14: Core-authorized orchestration and Grant binding.
- Workspace Broker service: protected namespace, ACL, lease, Job Object and evidence lifecycle; candidate identity remains LocalService + unique service SID, NOT APPROVED.
- Browser worker: Playwright/Chromium process in a non-interactive or dedicated worker context; no snapshot mutation; output only to designated output/cache/temp.
- Optional future native Desktop Agent: per-user interactive-session component, separately scoped and authenticated; not part of current W10 source evidence and not authorized by this audit.

Do not require the Broker itself to run in the user's interactive session merely because the product is called Computer Agent.

## 4. Remaining questions / blockers

- Fetch and compare the exact W10 branch/commit used by Task 3 and current local W10 clone. Current audit only proves the GitHub main snapshot listed above.
- Determine whether product acceptance for W10 is browser-only or includes arbitrary native Windows applications. The checked source supports browser-only.
- Verify actual launch context, token, integrity, session ID, Chromium process tree and teardown on the target Win10 build; source is not runtime proof.
- Prove browser worker cannot modify sealed snapshot or broker namespace, and can write only to output/cache/temp.
- Resolve LocalService service SID positive rights, owner semantics, broker token provenance, restricted worker creation and Job Object ownership through native acceptance.
- Define authenticated IPC only if a native interactive agent is explicitly in scope.

## 5. Decision

B2b.5D source audit: DONE (scoped to the exact GitHub main blobs above).
Session 0 / interactive desktop is NOT a blocker for the currently reviewed Playwright-only W10 implementation. It remains a separate product-scope question for any future native desktop adapter.
LocalService + unique service SID remains a candidate only; no identity approved.
No source changes, service/account/privilege/ACL changes, local deployment, merge, or gate changes.

R-04 remains BLOCKED / NOT PASS. W14 HTTP 503 hard gate remains closed. G1 remains CLOSED.
Next: reconcile the exact Task 3 W10 commit/current W10 branch against this source snapshot, then draft the versioned DACL/handle rights matrix. Do not start B2b.6 or B3 before native B2b.5 acceptance.
