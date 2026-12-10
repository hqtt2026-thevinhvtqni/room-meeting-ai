# WP-CO-05 R-04 — Broker Session and DACL/Handle Boundary Matrix

Status: DESIGN PROPOSAL v0.2 — NOT APPROVED FOR IMPLEMENTATION
Date: 2026-12-10
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`

## 1. Source evidence and bounded conclusion

Reviewed W10 source at the broker candidate branch:

- **Task 3 pinned W10 source** (`3c7faa044b52e20776e3074497d2fa27f24d63ec`): `agent_api.py` blob `15c418b9ade0e5efbd85f381a70b5149b31b8ba9`; `browser_adapter.py` blob `9f2c847448f3c15f2cd972fb40ca0bef20e6260e`; `agent_runtime.py` blob `7283cf113b01b951b56a204fbbc177ef8b400523`. These exact files default to headed Chromium (`COMPUTER_AGENT_HEADLESS=0`) and use Playwright browser-page actions.
- **PR #100/main snapshot** uses different blobs: `agent_api.py` `44e16cf75af614b93146f86863beceaf445c35e6`; `browser_adapter.py` `8e176d07a0f83d0431e16aba221c6e83adc7fa63`; `agent_runtime.py` `e8153c180afc571efc5fe3e2b2afdee3afc88d13`. Do not treat these as byte-identical to Task 3 source. See `WP-CO-05_R04_W10_SOURCE_RECONCILIATION_20261210.md` for exact comparison.

Conclusion:
- The current default is a **headed Chromium browser**, so the current deployment intent may include a visible browser window.
- The inspected source proves Playwright browser automation, but does **not** prove a requirement to inject input into the user's Windows desktop, inspect arbitrary desktop windows, or use Win32 UI Automation.
- Headed Chromium in a Windows service's Session 0 is not equivalent to a browser visible in the logged-in user's interactive session. Do not silently move the privileged broker or its token into that session.
- Therefore the W10 session requirement is **partially evidenced, not resolved**. Before selecting a broker identity, product owner must decide whether W10 requires (A) isolated/headless browser execution, (B) headed browser visible to a logged-in user, or (C) arbitrary interactive desktop/CUA. These are distinct execution modes and must not be conflated.

## 2. Proposed process/session split

| Component | Proposed session | Identity boundary | Allowed responsibility |
|---|---|---|---|
| Windows Workspace Broker | Session 0, non-interactive service | Dedicated service identity candidate; LocalSystem remains baseline only | Snapshot namespace, ACL sealing, restricted worker token, Job Object, lease state, signed attestation |
| W14 | Existing service/orchestrator context | Unprivileged service identity | Request lease/execute/release through authenticated IPC; verify broker attestation; no direct namespace mutation |
| W10 headless worker | Broker-created non-interactive process | Per-execution restricted token | Execute allowlisted headless browser workload against sealed snapshot; write only output root |
| W10 interactive browser agent (only if required) | Logged-on user's session | Per-user token, no broker signing key or privileged broker token | Browser/UI interaction through a separate authenticated user-session channel; never owns snapshot ACL or lease |
| SYSTEM | OS recovery context | S-1-5-18 | Explicit recovery/administrative path; not a normal execution worker |

No interactive agent is approved or implemented by this proposal. If only Playwright browser automation is required, first test whether the workload can run headless and avoid introducing a desktop-session dependency. If visible-browser or desktop interaction is a hard requirement, define a separate user-session agent and authenticated broker-to-agent handoff.

## 3. Versioned directory/IPC rights matrix — conceptual only

Rights are capability labels, not an approved numeric ACE mask. The implementation must map each label to exact Windows access-mask bits, inheritance flags, owner semantics, and native effective-access tests before source changes.

| Object | Owner candidate | SYSTEM | Broker service SID | W14 | Worker SID | Interactive user agent |
|---|---|---|---|---|---|---|
| Broker root | SYSTEM (preferred for v0) | Recovery/admin | Traverse, enumerate controlled children, create child, read security; no blanket generic-all | No filesystem access | No access | No access |
| Snapshot parent | SYSTEM | Recovery/admin | Create snapshot child and set child security at creation; enumerate own lease children; cleanup after Job active-process-zero | No mutation; preferably no direct access | No access | No access |
| Sealed snapshot tree | SYSTEM | Recovery/admin | Read/verify metadata; no content mutation after seal | No access | Read/list/traverse/execute only | No access |
| Output/cache/temp root | SYSTEM | Recovery/admin | Create/provision, read/collect, cleanup after job exit | Read/collect only through controlled channel | Create/read/write within this root only; no parent/DACL/owner control | No direct access unless explicit per-user artifact export |
| Lease/evidence store | SYSTEM | Recovery/admin | Create/update authoritative lease state and evidence | Read signed receipt only through IPC; no direct write | No access | No access |
| Broker named pipe | SYSTEM | Manage service | Server endpoint | Authenticated client; request-scoped operations only | No access | Separate endpoint only if interactive mode is approved |
| Interactive-agent IPC (conditional) | SYSTEM/broker | Recovery/admin | Authenticate user SID, session ID, process identity, grant, nonce and replay state | No direct control over user desktop | No privileged broker token | User-session client; only explicitly scoped UI/browser requests |

Owner choice is intentionally conservative: SYSTEM ownership avoids giving the service SID implicit owner-derived WRITE_DAC authority over the namespace. If the broker service SID must own an object, document the owner-derived rights and prove the service token is protected from worker inheritance/duplication.

## 4. Handle and lifecycle contract to implement

1. Pin the trusted volume root and every ancestor by no-follow handles; reject reparse points and unexpected filesystem/volume identities.
2. Verify owner, protected DACL, exact ACEs, and effective access for SYSTEM, broker, W14, and worker tokens by handle.
3. Open a broker-only creation handle to the verified parent with the exact required access. Do not assume the ancestor-walker read handle is sufficient for relative child creation.
4. Create child directories relative to that held parent handle with the security descriptor attached atomically; read back owner/DACL by the resulting handle.
5. Materialize into a new staging child; verify digest; seal the snapshot; re-open and verify by handle. Path-based recursive ACL application is not a sealing primitive.
6. Create worker with a restricted primary token and CREATE_SUSPENDED; assign to a configured Job Object; verify assignment/limits; only then resume.
7. Hold snapshot/namespace handles and lease state until Job Object active-process-zero is observed. Close/release only after all descendants terminate.
8. On ambiguous broker restart or post-resume crash, recover as IN_DOUBT; never infer that the worker did not run and never auto-redispatch.

## 5. Identity decision remains OPEN

- LocalSystem is the current source/test-fixture baseline, not a demonstrated Windows API necessity.
- LocalService + unique SERVICE_SID_TYPE_UNRESTRICTED service SID remains a candidate only.
- No source guard, SDDL profile, service identity, account, privilege, or local ACL is changed by this design note.
- Hosted CI/mocked native calls do not establish privileged Windows behavior.

## 6. Required decision and acceptance gates

Before selecting the broker identity:
- Decide whether W10 is headless browser-only, headed browser-visible, or arbitrary desktop/CUA.
- If headed/desktop mode is required, specify the user-session agent and authenticated IPC contract without transferring broker privilege.
- Specify exact owner SID, DACL ACE masks/flags, broker positive rights, W14/worker negative rights, SYSTEM recovery, and handle share modes for every object above.
- Verify service token groups, service SID attributes, owner, privileges, integrity, token type, and session ID on Windows 10 build 19045.
- Execute native creation, AccessCheck/effective-access, relative child creation, ACL readback, restricted-token, suspended Job launch, descendant cleanup, and crash/restart tests under the selected identity.
- Run ancestor rename/reparse/concurrent substitution tests at every path depth on the target build.

Until all gates pass: B2b remains IN PROGRESS; R-04 remains BLOCKED / NOT PASS; W14 HTTP 503 hard gate remains CLOSED; G1 remains CLOSED.
