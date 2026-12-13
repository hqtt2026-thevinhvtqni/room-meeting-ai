# Work70 Task 4 — Windows Job Object mechanics build tranche
**Date:** 2026-12-13  
**Status:** SOURCE + HOSTED MECHANICS TESTS; NOT PRODUCTION BROKER  
**Branch:** `work/wp-co05-task4-native-job-mechanics-20261213`

## 1. Purpose

Implement and exercise the Windows API mechanics needed by the selected Native Broker ownership model, without falsely presenting a test harness as an authenticated Broker.

## 2. Implemented

`execution_host/r04_windows_job_mechanics.py`:
- Creates an unnamed Windows Job Object.
- Sets `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` using `SetInformationJobObject`.
- Reads the extended limit information back and verifies the flag.
- Creates a suspended process using `STARTUPINFOEX` and `PROC_THREAD_ATTRIBUTE_JOB_LIST`, so Job association occurs at process creation.
- Calls `IsProcessInJob` before allowing the test harness to resume.
- Accepts `ResumeThread` only when the prior suspend count is exactly one.
- On uncertain containment/resume, attempts process termination and uses Job close as the containment fallback.
- Closing the Job handle exercises kill-on-close semantics.

## 3. Explicit security boundary

This module is a mechanics harness only:
- It uses the current process token, not a restricted primary worker token.
- It creates the Job with a default security descriptor, not an approved Broker/SYSTEM DACL.
- It is not an SCM service and does not authenticate a Named Pipe peer.
- It does not validate machine policy, Core Grant/Claim, signer, revocation, machine identity or trust anchor.
- It does not persist a durable lease or worker binding and is not connected to the dispatch outbox.
- It must not be wired to W14 or used for production dispatch.

These limitations are deliberate. The module proves Windows API mechanics on a hosted runner; it does not prove Task 4 security acceptance.

## 4. Tests and CI

`tests/test_w14_r04_windows_job_mechanics.py` exercises:
1. creation-time Job membership, suspended state, exact ResumeThread result and worker exit;
2. kill-on-close termination of a still-suspended worker.

Workflow `.github/workflows/work70-task4-job-mechanics-ci.yml` runs on Windows and Ubuntu.

Initial hosted run `49136704932`:
- Windows latest / Python 3.12: 53 passed.
- Ubuntu latest / Python 3.12: 51 passed, 2 Windows-only skipped.

A follow-up source change hardened cleanup on ambiguous ResumeThread/Job membership. The PR's pull-request run must validate the exact final HEAD before this tranche is considered CI-verified.

## 5. Next implementation dependencies

1. Approved Broker SCM identity and Service SID type.
2. OS-derived W14 process/token/pipe peer authentication.
3. Machine trust anchor, signed policy, revocation and anti-rollback provider.
4. Restricted primary worker token provider and exact token read-back.
5. Broker-owned Job DACL/owner profile and handle inheritance policy.
6. Durable journal binding before ResumeThread and crash/restart reconciliation.
7. Live Core authority and revocation/Complete reconciliation.
8. Win10 build 19045 LocalSystem native acceptance.

**Disposition:** Job API mechanics are implemented as an isolated test harness. Native Broker production runtime remains NOT IMPLEMENTED. W14 HTTP 503 and Execution Gate remain CLOSED.
