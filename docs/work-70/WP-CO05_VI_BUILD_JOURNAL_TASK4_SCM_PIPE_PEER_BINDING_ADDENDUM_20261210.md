# WP-CO05 Vi Build Journal — Task 4 SCM / Pipe Peer Binding Addendum

Date: 2026-12-10
Work: W70 / WP-CO05 / R-04 Windows Workspace Broker
Task: 4 — Broker identity and IPC trust boundary
Role: Vi — CODER / BUILD OWNER
Parent: PR #100, branch work/wp-co05-r04-windows-broker-20261209

## Work performed

Read back PR #100 metadata, changed-file inventory, identity contract, IPC contract, startup-token report, identity design review, IPC lifecycle design, session/DACL matrix, and native integration-readiness audit.

Added the design-only artifact:
- docs/work-70/WP-CO-05_R04_TASK4_SCM_PROCESS_AND_NAMED_PIPE_PEER_BINDING_DESIGN_20261210.md

The artifact defines:
1. Fixed service-name → SCM configuration/status → retained process HANDLE → creation-time → process token binding.
2. Re-query/race checks to reject service restart, PID substitution and mixed process observations.
3. Token evidence collection requirements for TokenUser, TokenGroups, restricting SIDs, privileges, integrity, session, type and AuthenticationId.
4. Explicit limitation that a path reopen does not prove the file object is the exact mapped executable image.
5. Named Pipe server-side PID/session derivation, retained process identity, pipe-client impersonation/token inspection and mandatory revert/cleanup.
6. Connection-generation, nonce, Core Grant/Execution, lease and durable UNKNOWN-state binding.
7. Negative/race tests and decisions reserved for Xu/Owner.

## Verification boundary

This was a documentation-only change. No runtime Python, Windows API adapter, Named Pipe server, SCM provider, token provider, ACL/DACL, service configuration, account, privilege, registry, process, or host state was changed.

No test or workflow was run for this documentation-only commit. Existing hosted CI #412 remains evidence for the prior pure-contract/test head only; it is not evidence for this new design and is not native Windows acceptance.

## Decisions and gates preserved

- Owner option A: LocalService + unique Service SID — APPROVED.
- Service SID type: UNRESOLVED pending Xu independent review.
- Exact privilege allowlist: UNRESOLVED.
- Trust Anchor: NOT SELECTED.
- SCM/token provider: NOT IMPLEMENTED.
- Named Pipe server/peer authentication: NOT IMPLEMENTED.
- Image-to-process provenance: NOT PROVEN.
- Layer A: IN PROGRESS; Layer B: BLOCKED; Layer C: NOT RUN.
- W14 HTTP 503 and G1: CLOSED.
- PR #100 remains OPEN / DRAFT / UNMERGED.

No provisioning, privileged native acceptance, deployment, merge, or gate transition.

[KÝ: VI | CODER / BUILD OWNER]


## Follow-up implementation — SCM/process continuity claim model

Extended the pure identity contract with `ScmProcessSnapshot`, `ScmProcessBindingObservation`, and `assess_scm_process_binding_claims()`. The model compares before/after service state, PID, process creation time and configuration fingerprint, checks explicit liveness claims, and cross-checks PID/creation time against the startup-token claim.

Added negative tests for stopped service, malformed/zero process identifiers, absent config fingerprint, liveness false, PID reuse/restart indicators, creation-time drift, configuration change, and token/process mismatch.

Files:
- `execution_host/r04_broker_identity_contract.py` blob `7bd3231918abe72ea7e8cca9d0b1bb2f9abfae19`
- `tests/test_r04_broker_identity_contract.py` blob `365cebb1cdcba13b2ff4b87d7a0ee6ee079c36bd`

The implementation remains synthetic caller-claim validation. It cannot pin a process HANDLE, query SCM, detect PID reuse, or authenticate token claims. The model is not a native provider and READY_FOR_REVIEW is not proof.

Workflow run `48536931393` was observed running after the code/test commits; final job result must be read back before declaring hosted regression PASS. No native Windows 10 build 19045 test was run.


## Follow-up implementation — Named Pipe peer claim consistency model

Extended the pure identity contract with `NamedPipePeerClaim`, `NamedPipePeerAssessment`, and `assess_named_pipe_peer_claims()`. It checks consistency among pipe-reported PID/session, process PID/session, token session, positive process creation identity, explicit connection/impersonation/revert claims, image identity shape, token-user SID shape, AuthenticationId and pipe-instance identifier.

Added fail-closed tests for PID/session mismatch, invalid process identity, disconnected pipe, failed impersonation, failed revert, invalid image ID/SID, missing AuthenticationId and missing pipe-instance ID.

Source blob: `a7f5792285d88babb74a81ff41f762903a08bf71`
Test blob: `3a6ecf802749bae0e995cda2cc38bf67b66402b0`
Workflow run `48537255367` was QUEUED at the time of this journal update.

This remains synthetic claim validation only. It does not query the pipe handle, inspect a real client token, pin the process, or authenticate W14. A successful assessment is not authorization or native evidence.
