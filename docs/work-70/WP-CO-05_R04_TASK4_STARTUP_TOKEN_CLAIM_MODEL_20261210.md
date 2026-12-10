# WP-CO-05 R-04 — Task 4 Broker Startup Token Claim Model

Date: 2026-12-10
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`
Owner decision: A — LocalService + unique Service SID
Status: **PURE MODEL + HOSTED REGRESSION PASS / NOT OS IDENTITY EVIDENCE**

## 1. Objective

Extend the identity profile contract with a fail-closed shape check for the minimum Broker startup token/process facts that a future native Windows adapter must collect. The purpose is to make missing, mismatched or malformed claims visible in tests before any privileged/native integration.

## 2. Added contract

In `execution_host/r04_broker_identity_contract.py`:

- `BrokerStartupTokenObservation`: declared service name, TokenUser SID, unique service SID, enabled/deny-only flags, PID, process creation time, image file identity, session ID, token type, integrity SID, typed TOKEN_GROUPS entries (SID + enabled + deny-only), explicit restricting-SID tuple (including a captured empty tuple), and typed privilege entries (including a captured empty tuple).
- `TokenPrivilegeObservation`: privilege name and enabled state.
- `assess_broker_startup_token_claims()`: compares the synthetic observation with the approved LocalService profile and returns BLOCKED or READY_FOR_REVIEW.

Fail-closed checks include:
- service name and service SID match the selected profile;
- TokenUser equals LocalService SID;
- unique service SID is present/enabled and not deny-only;
- PID and process creation time are positive strict integers;
- image file identity is non-empty, bounded and control-character-free;
- service process session is 0;
- token type is explicitly PRIMARY;
- integrity SID has the mandatory-label SID shape;
- the unique service SID occurs exactly once in TOKEN_GROUPS, is enabled and is not deny-only;
- TOKEN_GROUPS entries have valid unique SIDs and strict boolean attributes;
- restricting SIDs are a typed tuple of valid unique SIDs (empty is distinct from missing);
- privilege entries are a typed tuple with unique names and strict boolean enabled state (empty is distinct from missing);
- the profile itself must already pass its own completeness assessment.

## 3. Security limitations

Every field is ordinary Python input. The module does not call SCM, GetTokenInformation, QueryServiceConfig, OpenProcess, GetProcessTimes, QueryFullProcessImageName, GetSecurityInfo or any Windows API. It does not prove that the observation came from the running service, that the SID belongs to the configured service name, that the process image is trusted, or that privilege values are acceptable.

The typed group/restricting-SID/privilege tuples are still caller-supplied claims, not authenticated token evidence. Exact allowed privilege policy remains unresolved. The service SID type (UNRESTRICTED vs RESTRICTED) remains unresolved pending Xu review; the model deliberately does not select it or infer its Windows semantics.

The result READY_FOR_REVIEW is not an authorization, capability, native proof, Layer B PASS, or gate transition.

## 4. Regression and correction history

- Workflow #405 exposed a missing local size constant in the new model; corrected in commit `d6de8d21fffc3dfd51b8aeda18e3c2455f121393`.
- Workflow #406 exposed an over-escaped integrity SID regex; corrected in commit `ea63dc350fdb8bae1377fd1b2291c6d93a64e35c`.
- Final workflow #407 / run `48534335118`, on corrected source head `ea63dc350fdb8bae1377fd1b2291c6d93a64e35c`:
  - Ubuntu Python 3.12: **429 passed, 10 skipped**.
  - Windows Python 3.12: **430 passed, 9 skipped**.
  - Both hosted jobs SUCCESS.
  - Windows PowerShell runner parse, synthetic JUnit gate checks and privileged-runner fail-closed checks also succeeded.

These are hosted regression results. Hosted Windows is not the authorized Windows 10 build 19045 native acceptance environment and did not run a provisioned LocalService Broker, real token inspection, DACL/AccessCheck, named-pipe peer authentication, restricted Worker, or Job Object acceptance.

A follow-up tightened the model to carry typed token-group and restricting-SID arrays instead of boolean capture markers. The service SID must appear exactly once as an enabled, non-deny-only group; group and restricting SIDs must be valid and unique. Workflow #412 / run `48534943668`, corrected source/test head `8c062c9cbea3635591d7c46d2a2272d64a1dcb64`: Ubuntu **430 passed, 10 skipped**; Windows **431 passed, 9 skipped**; both jobs SUCCESS.

## 5. Remaining gaps / next safe work

1. Replace boolean capture markers with typed token-group and restricting-SID observations and validate uniqueness/attributes without pretending the values are authenticated.
2. Specify exact allowed/required privilege policy only after API requirements and Xu review.
3. Define the SCM service-name-to-process binding and race-resistant PID + creation-time + image identity acquisition sequence.
4. Keep service SID type unresolved until independent review compares UNRESTRICTED and RESTRICTED on the actual target build.
5. Define the OS-derived Named Pipe peer authentication sequence separately; this startup model does not authenticate W14.
6. Do not modify the LocalSystem guards, SDDL profiles, service configuration, account, privileges or ACLs before design review and an approved implementation plan.

## 6. Gate status and non-actions

- Identity option A: OWNER APPROVED.
- Startup token claim model: PURE CONTRACT / HOSTED REGRESSION PASS.
- Real SCM/token provider: NOT IMPLEMENTED.
- Service SID type: UNRESOLVED.
- Exact DACL/ACE and privilege policy: UNRESOLVED.
- Trust Anchor: NOT SELECTED.
- Layer A: IN PROGRESS; Layer B: BLOCKED; Layer C: NOT RUN.
- W14 HTTP 503 and G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No service/account provisioning, service configuration, token API, named-pipe API, privilege/ACL/DACL/registry change, privileged runner, native acceptance, deployment, merge or gate transition was performed.

[KÝ: VI | CODER / BUILD OWNER]


## 2026-12-10 follow-up — SCM/process continuity claim model

Added to `execution_host/r04_broker_identity_contract.py`:
- `ScmProcessSnapshot`: typed caller claims for service name/state, PID, process creation time, configuration fingerprint and liveness.
- `ScmProcessBindingObservation`: before/after snapshots for one proposed collection interval.
- `assess_scm_process_binding_claims()`: checks RUNNING state, strict positive PID/time, bounded configuration fingerprint, liveness, stable PID/creation time/configuration across the interval, and equality with the startup token claim's PID/creation time.

Added regression cases for stopped service, malformed/zero PID and creation time, missing configuration fingerprint, unconfirmed liveness, service stop/restart, PID change, creation-time change, configuration-generation change, and SCM/token PID or creation-time mismatch.

This is a pure synthetic consistency model. It does not call SCM, pin a process HANDLE, query process creation time, detect PID reuse, query token data, or prove process liveness. A consistent result is only READY_FOR_REVIEW and must not be treated as native identity evidence. The actual race-resistant binding still requires a native provider implementing the design addendum.

Source SHA: `7bd3231918abe72ea7e8cca9d0b1bb2f9abfae19`
Test SHA: `365cebb1cdcba13b2ff4b87d7a0ee6ee079c36bd`
Commit containing test update: `9b853206664362de55b4412191233824f60495ba`
Hosted workflow run: `48536931393` — pending final Windows/Ubuntu result at journal time.


## 2026-12-10 follow-up — Named Pipe peer claim consistency model

Added `NamedPipePeerClaim`, `NamedPipePeerAssessment`, and `assess_named_pipe_peer_claims()` to the pure identity contract. The synthetic model checks:
- pipe-reported client PID equals the process PID claim;
- pipe client session, process session and token session agree;
- positive strict process PID and creation time;
- explicit connected, impersonation-succeeded and impersonation-reverted booleans;
- bounded image-file identity, syntactically valid token user SID, token AuthenticationId and pipe-instance identifier.

Negative tests cover PID mismatch, malformed process identity, session mismatch, disconnected pipe, failed impersonation, failed revert, missing image identity, malformed token SID, missing AuthenticationId and missing pipe instance identifier.

The model does not call any Named Pipe or Windows token API. It cannot prove that the PID/session came from the connected pipe handle, cannot pin the process, cannot authenticate the impersonation token, and cannot establish that the executable is trusted. A successful result remains READY_FOR_REVIEW only. The W14 SID/role allowlist and image provenance policy remain unresolved.

Source SHA: `a7f5792285d88babb74a81ff41f762903a08bf71`
Test SHA: `3a6ecf802749bae0e995cda2cc38bf67b66402b0`
Hosted workflow run: `48537255367` — queued at journal update time.
