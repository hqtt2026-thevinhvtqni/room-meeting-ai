# Work70 Task 4 — Named Pipe peer observation build tranche
**Date:** 2026-12-13  
**Status:** OS-API OBSERVATION + HOSTED WINDOWS TEST; NOT W14 AUTHENTICATION  
**Branch:** `work/wp-co05-task4-pipe-peer-observation-20261213`

## 1. Implemented

`execution_host/r04_windows_pipe_peer_observation.py`:
- Reads client PID from the connected server pipe handle using `GetNamedPipeClientProcessId`; no caller-supplied PID is accepted.
- Opens and retains a process handle with query/synchronize rights.
- Captures process creation FILETIME and image path.
- Captures process TokenUser SID and TokenSessionId.
- Calls `ImpersonateNamedPipeClient` after the server has read the client's message.
- Opens the impersonated thread token and captures its user SID/session.
- Requires process-token and impersonated-token SID/session equality.
- Rechecks pipe client PID and process liveness while the process handle is pinned.
- Calls `RevertToSelf` in a finally path. If revert fails, terminates the hosting process rather than continuing under an unknown impersonation context.
- Labels executable path as metadata only; it is not signature or mapped-image proof.

## 2. Security limits

This is an OS observation primitive, not an authorization provider:
- It does not compare the peer to an approved W14 service SID or SCM service identity.
- It does not verify image signature, mapped image file identity, deployment provenance or policy.
- PID + process creation time + pinned handle reduce races but are not by themselves proof of a signed W14 image.
- The test pipe uses a default DACL and a same-process test client; no production pipe ACL or service endpoint is installed.
- No Broker dispatch, token creation, Job Object ownership, Core authority, machine trust or W14 wiring is included.

## 3. Test and CI

`tests/test_w14_r04_windows_pipe_peer_observation.py` creates a local Windows named-pipe pair and verifies:
- OS-reported client PID;
- pinned process creation time and image-path metadata;
- process token versus impersonated thread-token SID/session equality;
- successful impersonation revert.

Workflow: `.github/workflows/work70-task4-pipe-peer-ci.yml` on Windows + Ubuntu.

## 4. Microsoft API references

- GetNamedPipeClientProcessId: https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-getnamedpipeclientprocessid
- ImpersonateNamedPipeClient: https://learn.microsoft.com/en-us/windows/desktop/api/namedpipeapi/nf-namedpipeapi-impersonatenamedpipeclient
- OpenThreadToken: https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-openthreadtoken
- RevertToSelf: https://learn.microsoft.com/en-us/windows/win32/api/securitybaseapi/nf-securitybaseapi-reverttoself

## 5. Gate disposition

OS peer observation mechanics are implemented as a source/test primitive. Production W14 authentication remains NOT IMPLEMENTED until the expected service identity, service token, image provenance and protected Named Pipe DACL are provisioned and verified. Native Win10 build 19045 LocalSystem acceptance remains NOT RUN. W14 HTTP 503 and Execution Gate remain CLOSED.
