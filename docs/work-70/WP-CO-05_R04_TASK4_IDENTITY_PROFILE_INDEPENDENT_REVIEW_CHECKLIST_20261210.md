# WP-CO-05 R-04 — Task 4 Identity Profile Independent Review Checklist

Date: 2026-12-10
Parent: PR #100
Review target: LocalService + unique Service SID profile v1
Review role: Xu — independent architecture reviewer
Status: **REVIEW REQUEST PREPARED — NOT YET REVIEWED / NOT APPROVED**

## Review boundary

The Product Owner has approved identity option A. This review is not to reopen A/B/C unless a concrete technical impossibility is evidenced. It is to determine whether the selected identity can be implemented safely and what additional design decisions remain. Do not treat the pure contract's READY_FOR_REVIEW as runtime proof or gate approval.

## Required independent decisions

### R1. Service SID type
Compare `SERVICE_SID_TYPE_UNRESTRICTED` and `SERVICE_SID_TYPE_RESTRICTED` for the exact Broker service:
- Token group and restricting-SID semantics.
- Whether ACL grants to the unique service SID remain effective under the chosen type.
- Compatibility with required Broker operations and child process/token creation.
- Required service configuration and restart behavior.
- Fail-closed startup checks and rollback/recovery.
Return one recommendation, assumptions, and native tests required. Do not configure the service.

### R2. Owner and per-object DACL model
Review the proposed SYSTEM-owner baseline and decide whether any object requires a different owner. For each Broker root, snapshot parent, sealed snapshot, output/cache/temp root, lease/evidence store and pipe object, specify:
- Owner SID.
- SYSTEM recovery rights.
- Broker service SID positive rights.
- W14 and Worker negative rights.
- Whether the owner receives implicit READ_CONTROL/WRITE_DAC implications.
- Exact ACE type, mask, flags, inheritance and ordering.
- Exact handle desired-access and share modes.
No blanket GENERIC_ALL/FILE_ALL_ACCESS. Any unresolved right remains a blocker; do not fill gaps by broadening ACLs.

### R3. Startup identity proof
Confirm the minimum OS-derived checks needed to prove:
- SCM service name/configuration maps to the expected process.
- TokenUser is LocalService SID.
- The unique service SID corresponds to the configured service and is present with correct attributes.
- TokenGroups/restricting SIDs, privileges, integrity, token type, session and logon SID are captured.
- PID + creation time + image file identity are bound to the service process.
- Restart/mismatch behavior fails closed.

### R4. Named-pipe peer authentication
Review the exact Windows API sequence for deriving the client PID and token from the pipe, binding PID to process creation time, validating W14's actual token, and binding the peer to Grant/execution/policy epoch/lease/nonce. Explicitly identify PID reuse, process exit/replacement, impersonation, token handle lifetime and race conditions. The pure IPC model is not peer authentication.

### R5. Session and Worker boundary
Confirm the selected Broker remains a non-interactive service; determine whether current W10 headed Chromium needs a separate interactive agent. Keep Worker token restriction, suspended Job Object assignment and snapshot/output separation explicit. No broker token or namespace authority crosses into the user session.

## Required review output

For each R1–R5: PASS / GAP / BLOCKED, source evidence, exact correction or decision, native acceptance cases, and residual risks. Identify any requirement that needs Product Owner approval separately. A design review cannot claim runtime or native acceptance.

## Gate rules

- Do not remove current LocalSystem fail-closed guards until the replacement identity/DACL/IPC contract is independently reviewed and an implementation plan is approved.
- No service/account provisioning, privilege assignment, ACL/DACL/registry change, native privileged runner, deployment, merge, W14 HTTP 503 opening or G1 opening.
- Trust Anchor remains NOT SELECTED and must be handled separately.
- Layer A remains IN PROGRESS; Layer B BLOCKED; Layer C NOT RUN; R-04 BLOCKED / NOT PASS.

[KÝ: VI | CODER / BUILD OWNER]
