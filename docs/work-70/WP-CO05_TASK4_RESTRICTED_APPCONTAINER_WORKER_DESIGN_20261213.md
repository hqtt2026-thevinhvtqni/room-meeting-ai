# Work70 Task 4 — Restricted AppContainer worker profile
**Date:** 2026-12-13  
**Decision authority:** Ka, under Vinh's full Task 4 delegation  
**Status:** DESIGN DECIDED; MECHANICS HARNESS IMPLEMENTED; PRODUCTION PROVIDER NOT ACCEPTED

## 1. Decision D-16

Select a per-execution Windows AppContainer as the worker's restricted primary-token profile.

The Broker derives a restricted token from its own primary token using CreateRestrictedToken with DISABLE_MAX_PRIVILEGE and disables its own verified Broker Service SID. It creates a unique AppContainer profile for the execution, then calls CreateProcessAsUserW with STARTUPINFOEX containing both:
- PROC_THREAD_ATTRIBUTE_JOB_LIST — creation-time Job containment;
- PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES — AppContainer package SID and explicitly approved capabilities.

The process is created with CREATE_SUSPENDED. The Broker verifies process token, AppContainer SID, integrity level, Broker SID disablement and Job membership; durably records worker binding and RESUME_INTENT; only then calls ResumeThread.

No fallback to an unrestricted token, CreateProcessW under the Broker token, or uncontained process is permitted.

## 2. Per-execution identity and ACL contract

Each execution receives a unique AppContainer profile/SID. The AppContainer SID is the worker's ACL principal; the Broker's LocalService user SID is not granted access to protected workspace roots.

Target ACL profiles:
- Broker namespace: SYSTEM full; Broker Service SID full; no LocalService or Worker ACE.
- Snapshot root: SYSTEM full; Broker Service SID full; exact AppContainer SID read/execute.
- Output root: SYSTEM full; Broker Service SID full; exact AppContainer SID read/write/execute.
- Job Object: SYSTEM and Broker Service SID only; worker receives no Job handle.

No broad LocalService ACE is added to snapshot/output roots. This prevents unrelated LocalService processes from receiving the same access.

## 3. Token verification before resume

The Broker must read back and verify:
- TokenType is primary.
- TokenIsAppContainer is true.
- TokenAppContainerSid equals the exact per-execution profile SID.
- Token is restricted and integrity is Low or lower.
- Broker Service SID is present only as disabled/deny-only in the worker token.
- Token capabilities exactly equal the policy allowlist.
- Worker is in the intended Job.
- No Job/Broker authority handle is inherited.

Any mismatch terminates the suspended process and preserves a non-dispatch/UNKNOWN state.

## 4. Capability policy

Default capability set is empty. Any capability must be authorized by the signed Core policy for the specific Work/purpose:
- internetClient may be granted only where the authorized task requires outbound Internet.
- privateNetworkClientServer, broadFileSystemAccess, enterpriseAuthentication and other broad capabilities are denied by default.
- No capability is inferred from a task name or caller payload.

V1 supports headless worker execution. Interactive desktop/UI automation is not assumed to work in this AppContainer profile; if a task requires an interactive desktop, the Broker must reject it rather than silently weaken the token.

## 5. Crash and cleanup

- The Broker owns the Job handle; worker does not inherit it.
- Job uses KILL_ON_JOB_CLOSE.
- AppContainer profile deletion is permitted only after authoritative worker/process-tree cleanup evidence.
- On Broker crash or uncertain process state, preserve the profile and lease as UNKNOWN; do not delete profile, release lease or redispatch.
- The profile name is not proof of worker identity or cleanup.

## 6. Implementation tranche included in this branch

execution_host/r04_windows_appcontainer_worker.py is a mechanics harness:
- Creates a per-user AppContainer profile.
- Derives a restricted token with DISABLE_MAX_PRIVILEGE.
- Optionally disables a supplied Broker Service SID; production mode requires that SID.
- Calls CreateProcessAsUserW with STARTUPINFOEX + Job List + Security Capabilities attributes.
- Verifies AppContainer token, primary token type, low integrity, restricted status and Job membership.
- Leaves the worker suspended for external durable binding and ResumeThread.
- Deletes profile only after process exit is verified.

The hosted test deliberately uses test_only_allow_missing_broker_sid=True and the current runner identity. It does not prove the production Broker service identity or ACL profile.

## 7. Remaining blockers

1. Broker Service SID and SCM service identity must be provisioned and read back.
2. Production Named Pipe peer identity must be bound to the W14 SCM service PID/token/image provenance.
3. Machine trust anchor and Core machine certificate remain unprovisioned.
4. Workspace ACL builder must be extended to Broker SID + per-execution AppContainer SID and read back on Win10 19045.
5. Capability policy and headless workload compatibility require acceptance.
6. Broker-owned durable journal must commit worker binding before ResumeThread.
7. Native LocalService service acceptance and crash fault-injection remain NOT RUN.

## 8. References

- CreateRestrictedToken: https://learn.microsoft.com/en-us/windows/win32/api/securitybaseapi/nf-securitybaseapi-createrestrictedtoken
- CreateProcessAsUserW / STARTUPINFOEX: https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessasuserw
- CreateAppContainerProfile: https://learn.microsoft.com/en-us/windows/win32/api/userenv/nf-userenv-createappcontainerprofile
- PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES: https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute

**Disposition:** AppContainer is selected as the worker sandbox design. The current code is a hosted mechanics harness only. No production dispatch authority is granted. W14 HTTP 503 and Execution Gate remain CLOSED.
