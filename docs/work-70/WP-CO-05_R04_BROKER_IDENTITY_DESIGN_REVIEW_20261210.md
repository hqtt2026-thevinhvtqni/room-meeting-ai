# WP-CO-05 R-04 — Broker Identity Design Review (B2b.5C)

Status: DESIGN REVIEW — NO IDENTITY APPROVED
Date: 2026-12-10
Parent PR: #100
Reviewed PR head: 86b58fb4518f7f950bfc02c0334c2b8a5f4a0a3a

## 1. Decision

Do not remove the LocalSystem guards and do not change the current ACL profiles yet.

LocalSystem is a requirement of the current implementation and test fixture, but its necessity as a Windows API requirement has not been demonstrated. LocalService with a unique service SID is a viable candidate for a least-privilege broker, but it is NOT approved. The identity decision remains OPEN until the service-token, namespace, process-launch, session, and recovery contracts below are resolved and natively accepted on Windows 10 build 19045.

R-04 remains BLOCKED / NOT PASS. W14 HTTP 503 hard gate remains closed. G1 remains CLOSED.

## 2. Evidence reviewed

At PR #100 head 86b58fb4518f7f950bfc02c0334c2b8a5f4a0a3a:

- execution_host/windows_workspace_acl.py:
  - _current_user_is_system() compares TokenUser SID to S-1-5-18.
  - create_broker_directory() and protect_snapshot_tree() reject non-LocalSystem.
  - build_broker_namespace_dacl_sddl() currently emits SYSTEM owner, SYSTEM full control, worker traverse only.
  - build_output_root_dacl_sddl() currently emits SYSTEM owner/full control and worker GRGWGX.
  - protect_snapshot_tree() remains path-walk/path-ACL staging code and explicitly assumes a quiescent tree.
- execution_host/windows_handle_namespace.py:
  - create_directory_relative() also rejects non-LocalSystem.
  - Child DACL profiles are generated internally; the caller cannot supply arbitrary SDDL.
- execution_host/windows_ancestor_walker.py:
  - Opens and pins the volume root and each ancestor by handle.
  - Performs AccessCheck for W14 and worker against namespace mutation rights.
  - The current exact leaf profile is still SYSTEM-owned and has no broker service SID ACE.
- tests/test_w14_r04_windows_ancestor_acceptance.py:
  - LocalSystem-only fixture derives synthetic W14/worker impersonation tokens from the SYSTEM process token.
  - This proves only the fixture's current precondition, not that an alternative broker identity is impossible.
- DOC-035 records hosted CI run 48428726709 as successful. Hosted CI does not execute the LocalSystem-only native tests.

## 3. Identity candidates

### A. LocalSystem broker (current source profile)

Advantages:
- Existing source and native acceptance harness are written around TokenUser S-1-5-18.
- SYSTEM-owned namespace and recovery authority are straightforward to express.
- Avoids introducing service-SID provisioning and a new owner/DACL profile before the current primitives are accepted.

Risks:
- Broad system authority; compromise has a large blast radius.
- Current source's LocalSystem guard can mask whether individual operations actually require SYSTEM.
- Does not remove the need to prove worker isolation, broker IPC authentication, Job Object ownership, and crash recovery.

Status: implementation baseline only; not proven as an OS-level necessity.

### B. LocalService + unique service SID (candidate only)

Candidate model:
- Run a dedicated non-interactive broker service under LocalService.
- Configure a unique service SID using SERVICE_SID_TYPE_UNRESTRICTED, then verify the actual service token at startup.
- Use the service SID as the broker principal in a protected broker namespace DACL.
- Retain SYSTEM as an explicit recovery/administrative principal.
- Give W14 no namespace mutation rights and worker only the exact snapshot/output rights required.
- Derive the worker token from a broker-controlled token, then apply per-execution restricted SIDs and disabled privileges.

This is plausible but not yet source-compatible or accepted.

Unresolved:
1. Whether the service SID is present, enabled, owner-attributed, and usable as the intended owner on the target Win10 build.
2. Exact broker rights on root/parent/child: traverse, read attributes/control, create subdirectory, create files, apply child security at creation, cleanup, and recovery. Do not grant generic full control by convenience.
3. Owner semantics: an owner normally has implicit READ_CONTROL/WRITE_DAC behavior. Define whether the service SID owns the namespace root and how that authority is constrained; SYSTEM must retain recovery access.
4. The ancestor walk currently AccessChecks W14 and worker, not the broker. Define and test broker positive rights separately from W14/worker negative rights.
5. The current SDDL profile verifier assumes SYSTEM owner and exact SYSTEM+worker ACEs; it must become a versioned identity profile, not accept arbitrary caller-supplied SDDL.
6. Token provenance and service restart: the broker must authenticate its own service token and never trust caller-supplied SID/PID/token handles.
7. Service SID and service configuration are deployment prerequisites; they are not to be created or changed on the user's primary PC as part of this design task.

Status: CANDIDATE ONLY.

### C. Dedicated virtual service account / dedicated local service account

Not selected for this increment. These options add account lifecycle, password/managed-identity, logon-right, and recovery complexity. Revisit only if LocalService + service SID cannot meet the measured access requirements.

## 4. Process creation and token constraints

The design must distinguish:
- CreateProcessWithTokenW: requires SeImpersonatePrivilege.
- CreateProcessAsUser: privilege requirements differ; Microsoft documents an exception for a restricted version of the caller's own primary token with respect to SeAssignPrimaryTokenPrivilege, but quota and other conditions still require target-build verification.
- CreateRestrictedToken: restricts a token; it does not itself prove the resulting worker can access only the intended workspace.
- Job Object: worker must be created suspended, assigned to the configured Job Object, assignment and limits verified, and only then resumed.

Do not assume LocalService's default privilege set is sufficient. At service startup and during native acceptance, capture the actual enabled/disabled privilege set and verify the exact API call sequence and GetLastError values.

## 5. Session 0 / W10 desktop compatibility — blocking design question

A Windows service normally runs in Session 0, isolated from the interactive user's desktop. The current ROOM-HOP W10 Computer Agent may require interactive desktop/session access for computer-use operations.

Before selecting LocalService:
- Define whether the broker launches a headless worker only, or whether W10 must interact with the logged-in desktop.
- If desktop interaction is required, keep the privileged broker in Session 0 and use a separately authenticated per-user agent in the interactive session; the broker must not move its privileged token into the user session.
- Define the authenticated IPC boundary between service and interactive agent, including user SID, session ID, process identity, nonce/replay controls, and grant binding.
- Prove that no desktop interaction requirement causes the broker to grant the worker write access to the sealed snapshot or broker namespace.

No assumption that a LocalService service can directly satisfy interactive desktop requirements is accepted.

## 6. Required DACL and handle model before source changes

Produce a versioned profile with distinct principals:
- SYSTEM: recovery/administrative access only as explicitly required.
- Broker service SID: minimum broker namespace operations; child ACL creation/sealing and lease lifecycle only where required.
- W14 service identity: authenticated IPC client; no write/delete/WRITE_DAC/WRITE_OWNER over snapshot or parent.
- Worker execution SID: read/list/traverse/execute on sealed snapshot; write only to dedicated output/cache/temp roots; no namespace mutation or ACL/owner control.

For every directory class (broker root, snapshot parent, snapshot tree, output root, evidence/lease store), specify:
- Owner SID.
- Protected DACL and exact ACE masks/flags.
- Positive effective access for the broker.
- Negative effective access for W14 and worker.
- SYSTEM recovery behavior.
- Whether child creation is path-based or relative to a held parent handle.
- Handle desired-access and share-mode contract.
- Cleanup and crash/restart behavior.

Do not reuse the existing SYSTEM-only SDDL builders as if they were already compatible with a service SID.

## 7. Acceptance plan for the selected identity

On isolated Windows 10 Pro 22H2 build 19045:
1. Capture service User SID, service SID, groups, owner attribute, privileges, integrity, session ID, and token type.
2. Provision a disposable test root under an already authorized test environment; record exact owner/DACL and verify by handle.
3. Verify broker positive rights needed to create a child relative to the held parent handle and apply its child DACL atomically.
4. Verify W14 and worker cannot create, write, delete, rename, replace, hard-link, reparse, change ACL, or change owner in the broker/snapshot namespace.
5. Verify worker can write only to output/cache/temp.
6. Verify SYSTEM recovery and cleanup.
7. Verify restricted worker token and suspended launch; no worker instruction runs before Job assignment.
8. Verify Job Object descendant lifetime and lease release only after active-process-zero.
9. Test rename/reparse/concurrent replacement at each ancestor depth and record native errors.
10. Stop/restart/crash broker across each state transition; uncertain post-resume state must remain IN_DOUBT and must never auto-redispatch.

Hosted CI/mocks are supporting evidence only; they do not satisfy native acceptance.

## 8. Go/no-go criteria

GO for LocalService + service SID only if all are true:
- Service token and SID are independently verified on the target build.
- Exact DACL gives broker required positive rights while W14/worker remain denied.
- Handle-relative creation and sealing succeed under that identity without broad privileges.
- Worker token is restricted and output-only for writes.
- Session 0 / interactive-agent boundary is defined and accepted.
- Job Object and lease recovery survive fault tests.
- SYSTEM recovery remains possible without making W14/worker privileged.

Otherwise retain LocalSystem as the implementation baseline for further isolated acceptance, without claiming it is inherently required by Windows.

## 9. Explicit non-actions

This design review performs no source changes, service installation, account creation, privilege adjustment, ACL changes on the user's PC, deployment, merge, or W14 gate change.

Next task: resolve W10 session/desktop requirements and draft the exact versioned DACL/handle matrix. Only after that review should source changes be proposed.
