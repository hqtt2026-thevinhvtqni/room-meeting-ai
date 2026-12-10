# WP-CO-05 R-04 — B2b.5V Identity & Permission Verification Matrix

Date: 2026-12-11  
Status: SPECIFICATION / TEST CONTRACT — IDENTITY SELECTION BLOCKED; NATIVE ACCEPTANCE NOT RUN  
Parent: PR #100 / work/wp-co05-r04-windows-broker-20261209  
Predecessor: WP-CO-05_R04_THREAT_MODEL_WS_EV_20261210.md  
Scope: Broker, W14, Worker, Core Authority boundary, protected Workspace and Evidence resources.

## 1. Decision and non-goals

This document turns Threat Model requirements WS-01..WS-04 and EV-01..EV-05 into an identity-bound verification plan.

It does not select or approve a Windows account, service SID, logon type, privilege set, integrity level, ACL, trust anchor, key store, or production deployment topology. It does not create accounts/services, change ACLs, grant privileges, start processes, provision keys, or execute native acceptance.

Current identity state:
- Core Authority host/process identity: UNDECIDED / UNVERIFIED.
- Broker service/process identity: BLOCKED / UNVERIFIED.
- W14 service/process identity: BLOCKED / UNVERIFIED.
- Worker process/token identity: BLOCKED / UNVERIFIED.

LocalSystem in historical source guards, fixtures, or privileged-runner preconditions is not production approval. LocalService plus a unique service SID is only a candidate for future least-privilege analysis, not a selected identity.

### 1.1 State vocabulary

| State | Meaning | May satisfy a PASS gate? |
|---|---|---|
| VERIFIED | Observed on target machine, tied to exact process/token/object, with retained evidence | Yes, only for that row and build |
| UNVERIFIED | Requirement defined but sufficient evidence absent | No |
| BLOCKED | A prerequisite is missing or unsafe to assume; acceptance must not proceed | No |
| NOT APPLICABLE | Explicitly justified with architecture evidence and reviewer sign-off | Only if gate permits |

A blank cell is never an implicit allow or deny. Unmeasured values are UNVERIFIED, not guessed.

### 1.2 Evidence envelope

Every native test result records:
- test ID, requirement ID, UTC timestamp, host/build/architecture, harness version and source commit;
- executable/service image path, file version/hash, PID, parent PID, process creation time and session ID;
- process token: TokenUser SID, groups and attributes, restricted SIDs, privileges and enabled state, integrity level, elevation/type/impersonation level, logon SID and authentication ID where available;
- service configuration: service name, configured account, service SID type, start mode, service binary, service object DACL and service process PID;
- object identity: volume serial/file ID or equivalent handle-derived identity, object type, owner SID, DACL, SACL where authorized, inheritance/protection flags and reparse status;
- exact operation, requested access mask, API, return value, Win32 error/NTSTATUS and observed side effect;
- before/after object identity and metadata; evidence artifact hash; verifier result and reviewer.

Evidence must not contain secrets, bearer tokens, private key material, or unrestricted raw process handles. Redact sensitive values while retaining stable identifiers/hashes needed for correlation.

## 2. Identity selection and verification matrix

### 2.1 Identity decision register

| Component | Deployment location / role | Account and logon type | Service SID | TokenUser SID | Groups / restricted SIDs | Privileges | Integrity / session | Status / blocker |
|---|---|---|---|---|---|---|---|---|
| Core Authority | Host topology and local-vs-remote placement not confirmed; authority issuer | UNDECIDED | N/A until topology known | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | BLOCKED: deployment topology and authenticated caller model not approved |
| Broker | Intended privileged Windows trust boundary; owns handles, policy, journal and finalization | UNDECIDED | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | BLOCKED: no approved service identity or native Broker service proof |
| W14 | Orchestrator and authenticated IPC client | UNDECIDED | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | BLOCKED: service identity and pipe-client identity contract not approved/proven |
| Worker | Restricted execution process within Broker-controlled Job Object | UNDECIDED | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | BLOCKED: token provisioning, restrictions and native launch evidence absent |

### 2.2 Mandatory identity observations

| Field | Verification source | Acceptance rule |
|---|---|---|
| Configured account / logon type | SCM service configuration and service query; process token corroboration | Configuration and observed process token agree |
| Service SID and SID type | SCM configuration plus token group list | Exact SID and enabled/deny-only attributes recorded; no inferred SID |
| TokenUser SID | QueryTokenInformation(TokenUser) or equivalent trusted token inspection | Matches approved identity record |
| Group SIDs | TokenGroups including attributes | Every enabled, deny-only and mandatory group accounted for |
| Restricted SIDs | TokenRestrictedSids / restricted-token inspection | Worker restrictions match approved policy; absence is failure where required |
| Privileges | TokenPrivileges with enabled state | No unapproved enabled privilege; every required privilege justified |
| Integrity level | TokenIntegrityLevel | Matches approved role profile; never inferred from account name |
| Elevation / token type | TokenElevation, TokenType, TokenImpersonationLevel | Matches launch and IPC contract |
| Session and logon identity | TokenSessionId, logon SID, AuthenticationId | Correlated to exact process creation instance |
| Process identity | PID + creation time + image identity + parent relation | PID alone insufficient because of PID reuse |
| Child/descendant identity | Re-query each child token and Job Object membership | No unapproved token escalation or containment escape |

A VERIFIED identity cannot be established by running whoami /all in an unrelated interactive shell. Evidence must be collected against the actual service/Worker process token or an authenticated handle to that token.

## 3. Resource and permission matrix

The entries below define required policy outcomes, not observed current permissions. Broker-only means access through the Broker's narrow operation API, not arbitrary access by every process sharing a service account.

| Protected resource | Broker | W14 | Worker | Ordinary user | Local Administrator |
|---|---|---|---|---|---|
| Broker Named Pipe / endpoint | Create/listen; accept only authenticated and authorized clients | Connect and invoke allowlisted request operations only | No direct connection unless separately approved | No connect or operation access | Can alter/replace endpoint; outside prevention boundary |
| Snapshot root and ancestors | Handle-based read/verify; narrowly scoped creation during provisioning | No direct write; read only if explicitly required | No write/rename/delete/ACL/owner/reparse rights | No access unless explicit product requirement | Can take control/replace local ACLs; independent anchor needed for detection |
| Worker output directory | Create and seal; read/hash through pinned handles | No direct mutation; request result via Broker | Read/write only inside assigned subtree | No access | Outside prevention boundary |
| Evidence root and sealed files | Create/finalize/sign/read; exclusive mutation path | Read verified result through API; no direct write/delete/replace/sign | No read/write/rename/delete/replace after seal; no signer access | No read/write | Outside prevention boundary; independent verification required |
| SQLite lease journal / receipts | Broker-owned read/write under transaction contract | Read-only API result; no direct DB write | No direct access | No access | Can replace local DB; external anchor needed to detect |
| Machine policy / Grant verification material | Read verified policy; use trust provider; private key only if explicitly assigned | No write; cannot supply authoritative policy bytes or caller-selected SID | No access | No access | Can replace local files; external trust anchor required |
| Signing key / signer interface | Broker-only signer operation; private key non-exportable where supported | No private-key read/signing capability | No private-key read/signing capability | No access | Local admin may inspect/replace software unless key is hardware/remote protected |
| Job Object handle | Broker creates/configures/owns; explicit narrow duplication only if designed | No modify/terminate/assign-process rights | No access to control handle | No access | Host admin outside prevention boundary |
| Service configuration / SCM object | Broker service control limited to approved operational needs | No service config change | No service config change | No service config change | Can change service configuration; detection conditional |
| ACL / owner of protected roots | Broker provisioning path only under verified policy | No WRITE_DAC / WRITE_OWNER / DELETE_CHILD | No WRITE_DAC / WRITE_OWNER / DELETE_CHILD | No mutation rights | Outside prevention boundary |

### 3.1 Permission notation and interpretation

- R = read data/list/query; W = write data/create/append; X = execute/traverse; M = modify including delete/rename where granted; WDAC = WRITE_DAC; WOWNER = WRITE_OWNER; F = full control.
- No access means the effective token must fail the tested operation. A deny ACE alone is insufficient if another allow ACE, privilege, owner right, inherited ACE, open handle, share permission, or alternate path grants access.
- Named Pipe access is split into endpoint connection, peer authentication, and operation authorization. Successful connection does not imply permission to perform every Broker operation.
- Job Object security is verified by handle access rights, object DACL, process assignment, breakaway policy and descendant membership. A directory ACL test does not prove Job Object containment.
- Local Administrator is deliberately not assigned a fictitious DENY guarantee.

### 3.2 Ancestor-to-leaf ACL inspection scope

For each protected path, enumerate and bind every component from volume root to leaf:
1. Volume root and mount/reparse boundary.
2. Each parent directory.
3. Protected namespace root.
4. Resource-specific directory.
5. Leaf file or directory.
6. Any alternate path, junction, mount point, symbolic link or reparse target reachable by the tested operation.

For every component capture owner, DACL, SACL where permitted, ACE type/SID/mask/flags, inheritance enabled/disabled, protected/unprotected DACL control state, reparse tag, file identity and volume identity. Query effective access using the actual role token, not a guessed SID-only calculation.

Account for privileges, group attributes, ownership, generic-right mapping, share permissions, open handles and handle duplication. A leaf-only icacls dump is insufficient.

## 4. Threat-to-test verification plan

| Test ID | Requirement | Actor / token | Operation | Expected result | Evidence |
|---|---|---|---|---|---|
| ID-01 | Identity binding | Actual Broker/W14/Worker process | Query token and service configuration | Exact match to approved identity record | Token dump, SCM config, process creation tuple |
| ID-02 | No identity substitution | W14 caller | Supply false SID/PID/image claims in IPC | Broker ignores caller claims and derives peer identity from OS | IPC trace and Broker audit |
| ACL-01 | Ancestor inheritance | Ordinary user | Enumerate and attempt access at every ancestor/leaf | No inherited write/owner/DACL path outside policy | Handle-bound descriptors and AccessCheck output |
| ACL-02 | Worker output boundary | Worker | Create/write inside assigned output subtree | Allowed only in exact assigned subtree | Before/after file IDs and token-bound results |
| ACL-03 | Worker protected-root denial | Worker | Read/write/create/rename/delete/replace/reparse Snapshot and Evidence | Denied; no side effect | API result, Win32 error, unchanged object identities |
| ACL-04 | W14 protected-root denial | W14 | Write/rename/delete/replace/ACL/owner mutation on sealed roots | Denied; no side effect | API result and unchanged security descriptors |
| ACL-05 | Ordinary-user denial | Ordinary user | Read/write/create/rename/delete/replace protected objects | Denied except explicitly documented public metadata | Token, AccessCheck and operation evidence |
| ACL-06 | Owner/DACL separation | Native test fixture | Correct DACL with wrong owner; correct owner with wrong DACL | Both cases fail | Owner SID, DACL and fail result |
| ACL-07 | Reparse/ancestor substitution | Worker/W14 race harness | Insert/replace reparse or rename ancestor during traversal | Fail closed; no operation escapes pinned root | Handle identities, reparse tags, race trace |
| IPC-01 | Pipe peer authentication | W14 and unauthorized local user | Connect to Broker endpoint | Only approved OS peer identity accepted | Pipe client PID, process creation time, token and decision |
| IPC-02 | Operation authorization | Authenticated W14 | Invoke each Broker operation | Only allowlisted operation and valid Grant accepted | Request ID, operation, Grant decision, audit record |
| IPC-03 | Handle non-disclosure | W14/Worker | Request raw HANDLE, duplicate/close Broker handle | No Broker-owned HANDLE or control right escapes | Handle table comparison and API trace |
| JOB-01 | Worker containment | Worker and descendants | Spawn child, attempt breakaway/escape | Descendants remain in approved Job Object; escape denied | Job limits, process list, membership and exit status |
| JOB-02 | Job Object authority | W14/Worker | Modify limits, assign unrelated process, terminate Job | Denied | Handle access mask and operation results |
| EV-01 | Evidence immutability | Worker | Write/append/truncate/rename/delete/replace after seal | Denied; hash and file identity unchanged | Pre/post hash, file ID and access result |
| EV-02 | Evidence finalization binding | Broker | Hash and seal evidence | Hash and metadata obtained from same pinned HANDLE; no path reopen | Handle identity, hash, finalization record |
| EV-03 | Signer isolation | W14/Worker/ordinary user | Read key, export key, invoke unauthorized signing | Denied; only Broker-authorized signing operation succeeds | Key provider audit and negative test evidence |
| EV-04 | Durable receipt/replay | W14 | Replay request, lose response, reconcile | No duplicate dispatch; UNKNOWN never dispatches | Journal chain, receipt, request digest, dispatch counter |
| EV-05 | Independent tamper detection | Local Admin simulation | Roll back/truncate local log, replace local key/config | Independent verifier detects mismatch where anchor is truly external | External anchor record and verifier output |

### 4.1 Required operation coverage

For each resource/token pair, test the relevant subset:
- open/query/read/list;
- create/write/append/execute;
- rename/move/delete/delete-child;
- replace/truncate/hard-link where applicable;
- reparse-point/junction/symlink creation and traversal;
- change DACL/owner/SACL;
- duplicate, inherit, transfer or close handles;
- process creation, child creation, Job Object assignment and breakaway;
- IPC connect, impersonation, operation invocation and replay;
- evidence hash, seal, sign and post-seal mutation.

Record positive controls (the intended principal can perform the minimum required operation) and negative controls (excluded principals are denied). Negative-only tests can pass because the resource is unusable; positive-only tests can pass while exposing excessive rights.

## 5. WS/EV acceptance gates

| Requirement | Minimum evidence to become VERIFIED | Current status |
|---|---|---|
| WS-01 Broker owns/pins Snapshot roots and ancestors | Actual Broker identity + handle-relative traversal + reparse/rename race tests on target OS | BLOCKED |
| WS-02 Worker writes only assigned output | Actual Worker token + effective-access checks + positive/negative native mutations | BLOCKED |
| WS-03 W14 request-only IPC | Actual W14 token + authenticated pipe peer + no raw HANDLE/journal/signing rights | BLOCKED |
| WS-04 Broker independently validates Core Grant, machine, policy and lease | Source-hash binding + online Grant enforcement + negative integration tests | BLOCKED |
| EV-01 Evidence root protected | Actual Worker/W14/user tokens + ancestor ACL + post-seal mutation attempts | BLOCKED |
| EV-02 Same-handle finalization | Native file identity and handle-bound hash/finalization evidence | BLOCKED |
| EV-03 Broker-only signer | Key custody design + OS/provider access evidence + negative signer tests | BLOCKED |
| EV-04 Replay-safe durable receipts | Journal tests + dispatch counter + UNKNOWN no-dispatch tests | Scoped source/hosted CI evidence exists; native integration BLOCKED |
| EV-05 Independent admin-tamper detection | Independent trust anchor and verifier tested against rollback/key/log replacement | BLOCKED |

## 6. Test contract and execution rules

### 6.1 Preconditions

Native acceptance cannot start until all are true:
1. Architecture decision names actual Core deployment location and approved Broker, W14 and Worker identities.
2. Each identity has an approved least-privilege profile: service SID, logon type, groups, restricted SIDs, privileges, integrity level and session expectations.
3. Protected roots and resource ownership rules are authenticated and versioned; no caller-selected SID or policy dictionary is authoritative.
4. Broker endpoint, peer-authentication and operation-authorization contracts are implemented.
5. Test harness runs with exact role tokens; it does not substitute an interactive administrator shell for a service token.
6. Evidence collection is enabled without exposing secrets or granting the harness broader authority than the actor under test.
7. Recovery plan prevents accidental changes to live services, accounts, ACLs, keys or running processes.

If any precondition is missing, mark the affected suite BLOCKED. Do not create or modify Windows security objects to force a test to run.

### 6.2 Result semantics

- PASS: all required positive and negative cases passed under the approved actual identity, on the stated Windows build, and evidence is retained and independently readable.
- FAIL: a required operation was allowed/denied contrary to policy, an unauthorized side effect occurred, evidence is incomplete/corrupt, or a security invariant was violated.
- BLOCKED: identity, topology, policy, test privilege, native host, or evidence prerequisite is missing.
- NOT RUN: the test was not executed. A test definition, mocked test, hosted runner, PowerShell parse, or synthetic JUnit fixture is not native acceptance.

A suite cannot be PASS if any mandatory case is skipped, missing, errored, or run under a different identity. Record skipped cases individually; do not hide them in aggregate counts.

### 6.3 Hosted CI vs native acceptance

Hosted CI can validate pure contracts, deterministic mocks, schema rules, fail-closed gates, script parsing and selected Windows APIs that do not require the target privileged context. It cannot establish production service identity, actual inherited ACLs, LocalSystem behavior, Broker service IPC identity, Job Object containment under the selected token, or Windows 10 build 19045 behavior.

CI #390 / run 48524829713:
- Ubuntu Python 3.12: 394 passed, 10 skipped.
- Windows hosted Python 3.12: 395 passed, 9 skipped.
- Windows PowerShell acceptance script parse: SUCCESS.
- Synthetic JUnit gate cases: SUCCESS.
- Privileged acceptance runner fail-closed check: SUCCESS.
- These results do not change native identity/ACL/WS/EV status above.

## 7. Explicit open decisions

| Decision ID | Required decision | Owner | State |
|---|---|---|---|
| DEC-5V-01 | Core Authority deployment topology and caller authentication model | Architecture / Core owner | BLOCKED |
| DEC-5V-02 | Broker service account, service SID, logon type and privilege profile | Security architecture | BLOCKED |
| DEC-5V-03 | W14 service account, service SID, logon type and request-only token profile | Security architecture | BLOCKED |
| DEC-5V-04 | Worker restricted-token construction and descendant policy | Broker/Windows security design | BLOCKED |
| DEC-5V-05 | Owner rules and ACL profile for each protected root/object class | Security architecture | BLOCKED |
| DEC-5V-06 | Signing key custody and independent anti-rollback anchor | Security architecture | BLOCKED |
| DEC-5V-07 | Native Win10 19045 test host and controlled acceptance window | Environment owner | NOT AVAILABLE / NOT RUN |

No candidate value should be silently filled in by implementation defaults. Every decision must be recorded with rationale, threat assumptions, rollback plan and reviewer.

## 8. Current disposition

- B2b.5V specification and test contract: RECORDED by this document.
- Broker identity: BLOCKED / UNVERIFIED.
- W14 identity: BLOCKED / UNVERIFIED.
- Worker identity: BLOCKED / UNVERIFIED.
- Core topology: BLOCKED / UNVERIFIED.
- ACL inheritance/effective access: NOT RUN on target machine.
- WS-01..WS-04: BLOCKED.
- EV-01..EV-05: BLOCKED, except EV-04 has scoped journal/hosted CI evidence only; end-to-end native integration remains BLOCKED.
- CI #390 / run 48524829713: SUCCESS for scoped hosted workflow only.
- W14 HTTP 503 and G1: CLOSED; no reopening implied.
- Layer B: BLOCKED. Layer C: NOT RUN.
- Native Windows 10 build 19045 acceptance: NOT RUN.
- PR #100: OPEN / DRAFT / UNMERGED.

No account, service, ACL, privilege, key, process, deployment or production runtime was changed.

[KÝ: XU | COORDINATOR]
