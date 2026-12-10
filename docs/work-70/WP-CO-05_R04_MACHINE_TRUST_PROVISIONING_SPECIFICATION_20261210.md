# WP-CO-05 R-04 — Machine Trust Provisioning Specification (B2b.5J)

Date: 2026-12-10  
Version: v0.4 — corrective draft after B2b.5J.3 re-review  
Status: DOCUMENTATION DRAFT / NOT SECURITY PASS  
Target: Windows 10 Pro, build 19045  
Parent: PR #100, branch work/wp-co05-r04-windows-broker-20261209

> Governing rule: not proven means not safe. Documentation PASS and hosted-CI PASS are not native security acceptance.

## 1. Purpose and acceptance layers

This specification turns the R-04 design and source audit into requirements that can be implemented and independently challenged.

| Layer | Objective | Current state | Exit evidence |
|---|---|---|---|
| A — Trust design | Threat model, principal model, trust anchor, key lifecycle, ACL/handle profiles, evidence and recovery protocol | IN PROGRESS | Approved, internally consistent specification and traceability |
| B — Broker build | Authenticated policy, authenticated role tokens, Workspace Lease, evidence sealing and recovery | BLOCKED | Implemented controls plus deterministic tests; no production enablement before provisioning |
| C — Native acceptance | Prove Windows security semantics on build 19045 | NOT RUN | Native evidence with actual process tokens, handles, ACLs and adversarial outcomes |

A PASS at one layer does not imply a PASS at another. Layer B is BLOCKED until owner-controlled trust inputs in §5 are approved and provisioned. Layer C is NOT RUN until a separately authorized acceptance environment is available.

## 2. Scope, non-actions and terminology

### 2.1 In scope

- Worker, W14 and Broker identity separation and authentication.
- Machine policy trust bootstrap and signing-key lifecycle.
- Snapshot sealing, handle-relative access, Workspace Lease acquisition/release ordering and Job Object lifetime.
- Evidence finalization, signature, hash-chain continuity and anti-rollback anchor.
- Crash/reboot recovery and at-most-once dispatch policy.
- Negative tests and evidence requirements for Windows 10 build 19045.

### 2.2 Mandatory non-actions

- No changes to the user's physical PC, accounts, services, privileges, ACLs, registry, keys, TPM state, roots or runtime deployment.
- Do not enable or modify the currently inert privileged acceptance runner.
- Do not open the W14 HTTP 503 R-04 gate or G1.
- No PR merge, branch retarget or production deployment.
- Do not invent a real key, certificate, SID, service identity, volume, path, ACL value or production manifest to fill a placeholder.

### 2.3 Terms

- N: native test on Windows 10 build 19045 using the actual process/token/handle/filesystem objects under test.
- CI: deterministic hosted or local non-privileged test. CI may prove parsing and state-machine logic, not target-OS privilege semantics.
- PASS-DOCUMENTATION: document is complete and traceable; it does not establish runtime safety.
- PASS-CI: named deterministic CI tests actually executed and passed.
- PASS-NATIVE: required native test executed on target build 19045 and its evidence inspected.
- BLOCKED: a required input, implementation, environment or proof is absent.
- UNKNOWN: execution may have occurred, but durable evidence cannot establish whether it completed or produced external side effects.
- HANDLE: an OS handle bound to a kernel object. A path string or caller-supplied integer is not by itself an authenticated capability.
- Trust Anchor: independently provisioned trust material used to authenticate machine policy or signing authority. A policy file cannot authenticate its own signer.

## 3. Threat model

### 3.1 Assets and objectives

| Asset | Required property | Primary control family |
|---|---|---|
| Machine trust policy | Authentic, machine-bound, fresh and non-rollbackable | Independent anchor, signature, protected epoch, revocation |
| Runtime bundle | Exact approved files remain the files executed | Signed inventory, handle-relative verification, protected root |
| Sealed Snapshot | W14/Worker cannot modify, replace or redirect the content W10 executes | Restricted tokens, exact DACL, pinned handles, no-reparse traversal, lease |
| Broker authority | Only authenticated Broker may mint role tokens, acquire leases and use signing key | OS-authenticated process/IPC identity, least privilege, opaque capabilities |
| Core Claim and execution state | No automatic duplicate dispatch after uncertain outcome | Durable claim, reconciliation, fail-closed state machine |
| Evidence | Complete, ordered, tamper-evident and resistant to truncation/rollback | Hash chain, signing key, independent monotonic/witness anchor, protected storage |
| Recovery record | Human-authorized recovery is attributable and auditable | Signed append-only recovery event, role authorization |

### 3.2 Adversary classes

| Adversary | Assumed access/capabilities | Attacks to test | Required containment | Explicit limit |
|---|---|---|---|---|
| Compromised Worker | Arbitrary code in Worker context; can call APIs and use handles granted to it | Write/delete/rename Snapshot; change DACL/owner; create symlink/junction/reparse entries; open alternate handles; forge result; access Evidence; replay request | Per-execution restricted token; read/execute only on sealed Snapshot; write only to dedicated output/cache/temp; no authority to mint tokens, create leases or sign evidence | Does not protect against kernel exploit or compromise of a more privileged Broker/OS |
| Compromised W14 | Arbitrary code in W14 context; can submit malformed, replayed or unauthorized requests | Wrong Grant, wrong SID, replay nonce, alter workspace path/digest, request unauthorized operation, write/replace Snapshot/Evidence, request signing | W14 is authenticated client, not Broker; Core Grant and policy independently validated; W14 has no Snapshot/Evidence mutation or signing rights | A compromised W14 can deny service and misuse any authority legitimately granted to it; Broker must validate every operation |
| Compromised Broker | Arbitrary code executing inside or controlling a process that legitimately holds Broker authority and may invoke token, lease or signing interfaces | Sign false/stale/out-of-order evidence; sign for another run or policy epoch; mint/reuse role tokens; release a live lease; fabricate process/job completion; suppress or reorder events | Minimize Broker privileges; isolate signing authority where provider supports caller/purpose/run binding; require state-bound signing; retain external checkpoints; reconcile Core Claim, Job Object and Evidence independently | A fully compromised authorized Broker cannot be assumed truthful. TPM/HSM non-exportability, service SID and local ACLs do not prevent an authorized process invoking permitted operations. If provider cannot independently enforce purpose/run/state constraints, false signing remains a residual risk and must be externally detected |
| Ordinary Windows user | Standard user token; can invoke reachable local interfaces and manipulate user-writable paths | Call loopback/IPC endpoints, substitute user-writable paths, plant reparse points in untrusted ancestors, replay stale requests | Authenticate IPC peer/token; fixed protected roots; do not trust localhost or path strings; fail closed on identity/ACL mismatch | No protection if misconfiguration grants the user administrative/service capability |
| Compromised Local Administrator | Local administrative control over much of host; may alter services, ACLs, processes, registry, local logs and machine configuration; may interfere with key use or platform state | Stop/replace Broker; change local policy/ACL; tamper local logs; inject into processes subject to OS protections; restore disk images; attempt TPM clear/reprovision where authorized | OUTSIDE current prevention scope. Detect/quarantine using remote append-only checkpoints, signature/epoch mismatch, machine re-enrollment state and external audit | Do not claim resistance to fully compromised Local Administrator. Detection is not prevention. A non-exportable key can still be invoked by a compromised process that retains authorized signing access |

### 3.3 Local Administrator detection and response

When deployment supports an external witness, security-relevant checkpoints must be retained outside the local machine. On recovery, verify:

1. Machine enrollment identity and trust-anchor identity match the external enrollment record.
2. Policy epoch is not below the last externally witnessed epoch.
3. Evidence checkpoint sequence and head hash match the last external checkpoint.
4. Broker signature validates under the enrolled public key and expected key status.
5. Runtime, Snapshot and Evidence identities/hashes match the signed run manifest.
6. Local security logs are not the only source of truth.

Any mismatch, missing required external checkpoint, unexpected re-enrollment or signature failure places machine/run in UNTRUSTED / BLOCKED pending investigation. No grace period is assumed unless the owner explicitly approves a bounded policy under P-03/P-08. A clean signature alone does not prove a compromised Broker signed truthful events.

## 4. Trust Anchor options — comparison only, no selection

No option is approved by this document. The owner must select and provision a concrete model before Layer B trust bootstrap or signing implementation can be enabled.

| Dimension | TPM-backed non-exportable key | DPAPI Machine Scope | HSM-backed key |
|---|---|---|---|
| Key protection | A TPM key can keep its private component non-exportable through a supported provider. Hardware, firmware, provider and key attributes must be verified on target machine. | DPAPI protects a blob using machine-scoped protection. It is not equivalent to a hardware non-exportable signing key or a per-service identity boundary. File ACL and process controls remain essential. | HSM can keep private key material inside a managed device and expose signing operations under device policy. Capabilities vary by model/provider. |
| Provisioning | Requires TPM capability/health checks, enrollment, key creation policy, custody and recovery plan. | Requires machine enrollment, DPAPI protection context, protected blob storage and machine lifecycle procedures. | Requires device availability, administration domain, client/provider configuration, key ceremony and backup/HA design. |
| Non-exportability | Possible for suitable TPM key type/provider and attributes; must be verified, not assumed from TPM presence. | Do not claim hardware non-exportability. Machine-scope decryption is not a per-service boundary. | Usually supported by suitable HSM key policies; verify key attributes and provider behavior. |
| Rotation/revocation | Create new key, publish key ID/certificate, overlap, retire old key, record revocation and enrollment transition. | Re-protect/replace protected material; define machine migration and recovery handling. | Use HSM lifecycle, versioning, rotation, revocation, dual control and audit. |
| Loss/recovery | TPM clear, motherboard replacement, firmware change or device failure can make key unavailable. Re-enrollment requires external authorization. | Reinstall, system-state loss or protection-context changes can make blobs unavailable. Backup/restore semantics must be tested. | Requires documented HA/backup/restore, quorum/custody and disaster-recovery procedures. |
| Rollback protection | TPM NV counters or other TPM-backed state may contribute a monotonic anchor, but require provisioning, authorization and recovery tests. A TPM key alone does not prevent truncation. | DPAPI alone does not provide a monotonic counter or rollback-resistant log. | Some HSMs support monotonic counters/protected state; otherwise use an independent remote witness. |
| Main limitation | A compromised authorized Broker may still ask TPM to sign false data. TPM does not make application logic trustworthy. | Does not provide strong per-service signing-key isolation or anti-rollback by itself. | A compromised authorized Broker/client may still invoke signing; availability and operational complexity are additional risks. |

### 4.1 Mandatory Trust Anchor decision record

Before Layer B starts, the owner must approve and record:

- Selected technology and exact supported provider/device/version.
- Independent provisioning authority, custody roles and dual-control requirements.
- Key purpose, algorithm, key size/curve, signing format, key ID and public-key distribution.
- Proof/configuration that private-key export is disabled, plus negative export test.
- Who may invoke signing and how Broker process is authenticated to that authority.
- Rotation, overlap, expiry, revocation, compromise and emergency-disable procedures.
- Machine enrollment identity and re-enrollment after TPM/device loss.
- Anti-rollback mechanism and independent recovery/witness.
- Backup/restore and loss-of-key behavior.
- Target Windows 10 build 19045 test plan and expected provider/API results.

**Gate:** if any required decision is missing, all Layer B implementation depending on machine trust, signing, protected monotonic state or authenticated policy is BLOCKED. This specification may only be PASS-DOCUMENTATION; it cannot be PASS-SECURITY.


### 4.2 Trusted time and independent checkpoint behavior

Policy validity, signer validity, revocation freshness and evidence ordering depend on time. A local wall clock is not a trust anchor. Before time-dependent policy decisions are enabled, P-10 must define and provision the trusted time source, authentication method, maximum skew/uncertainty, wall-clock versus monotonic-time behavior, reboot semantics, and response to rollback, large forward jump or time-source outage. If trusted time cannot be established within the approved uncertainty, fail closed for policy expiry, signer validity and revocation freshness. Monotonic time may order events within one boot but must not be assumed persistent across reboot unless the platform property is provisioned and verified. Test rollback, forward jump, stale revocation and restart with changed wall clock.

An external checkpoint is complete only after a verifiable acknowledgment binds machine enrollment ID, policy epoch, run ID, highest sequence, chain-head hash, request ID and witness sequence/time. Verify acknowledgment authenticity, monotonicity and replay resistance before recording CHECKPOINT_ACKNOWLEDGED. No offline grace period is assumed. Until owner approval, witness outage, stale acknowledgment, sequence rollback or mismatch keeps the run CHECKPOINT_PENDING / BLOCKED. Local signed evidence may be retained as prepared evidence but must not be called externally finalized. Any later grace period requires explicit owner approval, a numeric bound, permitted operations, alerting/quarantine behavior and native outage/recovery tests.


### 4.3 Layer A approval and independent review record

Layer A cannot be marked PASS-DOCUMENTATION solely by the document author or by CI. The acceptance record must separately identify (1) owner approval of the threat boundary, provisioning inputs and residual risks, and (2) an independent technical reviewer who did not author the reviewed revision. Record reviewer role, immutable commit SHA, document blob SHA, findings, disposition, unresolved deviations and explicit approval/rejection. If independent review is unavailable or findings remain open, Layer A stays IN PROGRESS.

## 5. Provisioning inputs — owner controlled

| ID | Required input | Why | Current disposition |
|---|---|---|---|
| P-01 | Independent machine trust anchor and custody/provisioning process | Authenticate policy independently of request/policy file | MISSING |
| P-02 | Approved algorithm, signature envelope, test vectors, rotation and revocation policy | Define cryptographic behavior | MISSING |
| P-03 | Machine binding source and protected monotonic anti-rollback store/external witness | Reject copied policy, rollback and evidence truncation | MISSING |
| P-04 | Broker/W14/Worker principal model and exact role SIDs | Bind OS identities to roles | NOT APPROVED |
| P-05 | Broker service identity and token minting/duplication model | Establish token provenance | NOT APPROVED |
| P-06 | Runtime bundle, dependency closure, fixed path, volume and ACL provisioning | Permit trusted interpreter launch | MISSING |
| P-07 | Evidence root, volume/file identity and exact ACL/owner profiles | Secure evidence creation | MISSING |
| P-08 | Evidence sealing transition, signed run manifest, anti-truncation checkpoint and recovery format | Durable evidence integrity | MISSING |
| P-09 | Target Win10 19045 acceptance host and separately authorized isolated identity | Validate target OS semantics | NOT AVAILABLE / NOT RUN |
| P-10 | Trusted time source, monotonic-time assumptions, allowed clock skew and rollback response | Validate policy validity, signer validity, revocation freshness and evidence ordering | NOT APPROVED |

No P-01–P-10 value is inferred from current source code or hosted CI.

## 6. Security requirements and negative tests

### 6.1 Common native evidence envelope

Every N test must record at operation time:

- OS edition, build and architecture.
- Process ID, parent PID, process creation identity/time, executable path and executable file identity/hash.
- Process primary-token User SID; thread impersonation identity separately if present.
- Token type, impersonation level, integrity SID/level, enabled groups and attributes, restricting SIDs, privileges and Enabled/Disabled/Removed state, Session ID and logon SID where relevant.
- Object type, volume serial, file ID, reparse tag/status and path only as diagnostic context.
- HANDLE desired access, share mode, creation/open flags and whether opened relative to pinned parent.
- Owner SID, DACL control flags, exact ACEs (SID/mask/flags/type) and effective-access result for each tested role.
- API/NTSTATUS/Win32 result, expected result, before/after file identity and digest.
- Source commit, test ID, runner identity and raw transcript/JUnit/structured JSON evidence.
- Workspace Lease ID, stable Execution ID/nonce, Core Claim state and timestamped ordering of lease acquisition, claim, dispatch, Job Object assignment, termination, final verification and lease release.

A path-only log, caller-supplied SID string or test skipped by identity guard is not native proof.

### 6.2 Workspace requirements

| ID | Requirement | Preconditions | Negative test | Required evidence / PASS condition | Type | Dependency |
|---|---|---|---|---|---|---|
| WS-01 | W14 cannot create, write, delete or rename entries in sealed Snapshot | Snapshot sealed; W14 primary token authenticated/recorded; untrusted write handles quiesced or rejected | Attempt create, overwrite, truncate, delete and rename at root and nested levels | Each operation denied; API status recorded; inventory, file IDs and SHA-256 unchanged; token and ACL captured | N | Approved role/ACL model and provisioned fixture |
| WS-02 | Worker cannot change Snapshot owner or DACL | Worker token authenticated; Snapshot handle pinned; exact owner/DACL recorded | Request handles with WRITE_DAC and WRITE_OWNER; call SetSecurityInfo/SetNamedSecurityInfo | Open/mutation denied; owner and DACL readback unchanged; effective rights recorded | N | Approved role/ACL model |
| WS-03 | Worker cannot replace Snapshot namespace or redirect W10 | Trusted parent chain pinned; Snapshot and W10 open bound to same file IDs | Rename/delete while handles held; insert junction/symlink/reparse at each ancestor/final component; substitute directory between validation and open | Substitution blocked or open fails; W10 obtains expected volume/file IDs and Snapshot digest through retained handle; no path-only re-resolution | N | Handle-relative Broker and W10 open integration |
| WS-04 | No seal-to-open TOCTOU permits modified content to execute | Snapshot sealed; no writable pre-existing handle; W10 opens only through Broker capability | Race writer against seal/open; mutate, rename, replace or insert reparse in interval; repeat controlled concurrency | Every attempt cannot mutate or is rejected before process creation; executed file identity/digest equals sealed manifest; child-process count zero on failure | N; CI only state/hash logic | WS-03 and runtime process binding |

#### Workspace handle semantics

1. FILE_FLAG_OPEN_REPARSE_POINT affects the final component opened by CreateFile; it does not prove every ancestor was traversed without following a reparse point.
2. For handle-relative native opens, use reviewed NtCreateFile / OBJECT_ATTRIBUTES.RootDirectory traversal with OBJ_DONT_REPARSE and FILE_OPEN_REPARSE_POINT where applicable; inspect each opened handle for reparse status, volume and file identity.
3. Omitting FILE_SHARE_DELETE can prevent later opens requesting delete access while the handle remains open. It does not revoke pre-existing delete/write handles and does not alone prevent data writes.
4. Before declaring Snapshot sealed, Broker must establish no untrusted pre-existing writable handles remain, perform approved owner/DACL transition and verify effective rights by authenticated role tokens.
5. W10 must consume a Broker-owned opaque lease/handle capability, not reopen a caller-provided path after validation.
6. Negative tests must include write attempts through any pre-existing handle created by the fixture; denial of a new open alone is insufficient.

### 6.3 Workspace Lease and Job Object lifecycle requirements

The Workspace Lease is a security lifetime control, not merely a path-validation result. Its required ordering is:

`GRANT_VALIDATED → WORKSPACE_LEASE_ACQUIRED_AND_VERIFIED → CORE_CLAIM_COMMITTED → DISPATCH_INTENT_DURABLE → W10_JOB_ASSIGNED_AND_VERIFIED → JOB_RUNNING → JOB_TERMINATED_WITH_ALL_DESCENDANTS → FINAL_EVIDENCE_VERIFIED → WORKSPACE_LEASE_RELEASED → CORE_COMPLETE_RECONCILED`.

A failure before Core Claim must produce no durable claim, dispatch or child process. A failure after dispatch may have started must enter UNKNOWN / IN_DOUBT; it must not release a lease or redispatch until process/job and evidence state are reconciled. Lease release is performed only by trusted Broker/Host authority, not W14 or Worker. PID disappearance alone is not proof that the Job Object and every descendant have terminated. Use authoritative Job Object active-process/termination evidence and retained handles under the approved policy.

| ID | Requirement | Preconditions | Negative test | Required evidence / PASS condition | Type | Dependency |
|---|---|---|---|---|---|---|
| LEASE-01 | Lease is acquired and verified before durable Core Claim or dispatch | Valid Core Grant; policy-bound Snapshot; authenticated Broker and lease provider | Force lease acquisition failure, expired/mismatched lease, wrong Snapshot ID/digest or volume/file identity | BLOCKED before Core Claim; zero durable claim, dispatch intent, W10 process or child; exact ordering/API result recorded | CI + N integration | P-04/P-05/P-06; Core Claim contract |
| LEASE-02 | No dispatch occurs without a live lease bound to the same Grant, Execution ID, Snapshot and digest | Lease acquired; execution identity and nonce fixed | Omit lease, substitute another execution's lease, replay expired/revoked lease, alter Snapshot binding | Reject before claim/dispatch; no child process; no claim state consumed | CI + N integration | LEASE-01; authenticated IPC/capability |
| LEASE-03 | Lease cannot be released while Job Object or any descendant remains active or termination is unconfirmed | W10 root assigned to exact Job Object; membership verified; lease held | Attempt release while root/child/grandchild remains; race descendant creation against release; submit stale PID-only termination assertion | Release denied; lease remains held; Job Object active-process and descendant evidence recorded | N | Job Object integration; authenticated W10 completion |
| LEASE-04 | Lease release follows confirmed Job termination and final evidence verification | Job Object terminated; all descendants confirmed gone; final evidence independently verified | Attempt release before final verification, after partial evidence, or with mismatched Job/Execution ID | Only JOB_TERMINATED → FINAL_EVIDENCE_VERIFIED → LEASE_RELEASED succeeds; premature release denied; IDs correlate | CI state machine + N | LEASE-03; EV-01; recovery protocol |
| LEASE-05 | Crash or lost status cannot reclaim a possibly-live lease or trigger automatic redispatch | Durable lease/dispatch state; Broker/W14 restart and Job status query path | Kill Broker/W14 after dispatch intent, during RUNNING, after Job close but before finalization; make Job query unavailable | UNKNOWN / IN_DOUBT; no automatic lease reclamation or redispatch; reconcile lease and Job evidence; human decision where ambiguous | CI state machine + N | REC-01…REC-07; Core Claim; Job Object |
| LEASE-06 | Lease, Core Claim, W14 request, W10 Job and Evidence share one stable execution identity | Authenticated Grant, Execution ID, nonce, Lease ID and Job identity | Cross-wire IDs, reuse nonce, mismatch Grant/Execution/Lease/Job, replay stale completion | Reject mismatch; no false Core Complete; audit records stable IDs and correlation result | CI + N integration | Core Claim/Complete; AUTH-05; EV-01 |

### 6.4 Evidence requirements

| ID | Requirement | Preconditions | Negative test | Required evidence / PASS condition | Type | Dependency |
|---|---|---|---|---|---|---|
| EV-01 | Finalized Evidence cannot be modified by W14/Worker and is independently verifiable | Authenticated Evidence root; finalization transition and exact file ACL approved; writer handles tracked | W14/Worker attempt write, truncate, delete, rename, replace, reopen writable and alter parent directory | Operations denied; writable handles closed/revoked; independent read-only reopen matches signed size/hash; signature and ACL/effective-rights readback valid | N | P-01/P-02/P-07/P-08; capability-based writer |
| EV-02 | Detect chain truncation and rollback | Chain format and independent checkpoint anchor provisioned | Delete tail records; restore older chain/manifest; replay stale checkpoint | Verifier rejects sequence/head/epoch mismatch against protected monotonic state or externally witnessed checkpoint; expected/actual counter and checkpoint recorded | CI for verifier logic; N for local anchor; external test for remote witness | P-01/P-02/P-03/P-08 |
| EV-03 | Broker signing private key is non-exportable and signing use is authorized | Real key/provider provisioned; Broker identity and signing policy approved | Non-Broker attempts export/read; W14/Worker attempts sign; unauthorized Broker process attempts sign | Provider denies export and unauthorized signing; key/provider identity and caller token recorded; authorized signature verifies against enrolled public key | N | P-01/P-02/P-04/P-05 |
| EV-04 | Signing authority rejects requests outside the authorized run, purpose, event sequence or policy state | Provider or independently enforced signing authorization binds caller, run ID, purpose, sequence, execution state and policy epoch | Authenticated Broker requests signature for another run, stale epoch, duplicate/out-of-order sequence, invalid state transition or disallowed event type | Independent signing boundary rejects request and records caller/policy/run context; if selected provider cannot enforce these constraints independently of Broker code, record as NOT PREVENTED / RESIDUAL and require external witness detection; never mark prevention PASS | N + external witness test | P-01/P-02/P-03/P-05/P-08 |

#### Evidence format and anti-truncation protocol

The proposed canonical signed run manifest must bind:

- Machine enrollment ID, policy ID and policy epoch.
- Signer key ID and signature algorithm.
- Run ID, Core Grant ID, Execution ID, W14 request ID and replay nonce.
- Snapshot ID, volume/file identity, canonical inventory digest and runtime bundle digest.
- Ordered event sequence, event type, timestamp source, previous-event hash and current-event hash.
- Worker process identity, primary-token evidence, Job Object identity/state and termination result.
- Evidence file IDs, sizes, SHA-256 digests, ACL transition result and finalization status.
- Recovery events and any human authorization for a new execution.

Each event is hash-linked to its predecessor. A final Broker signature authenticates manifest bytes; it does not by itself prevent tail deletion, prove event truth or revoke write handles.

An independent checkpoint must bind at least machine_enrollment_id, policy_epoch, run_id, highest_sequence, chain_head_hash and checkpoint time/authority. It must be stored outside the mutable event chain. Candidate mechanisms include a provisioned TPM NV monotonic counter plus externally retained signed head checkpoint, or a remote append-only witness/WORM service. No mechanism is selected here.

The witness acknowledgment is a separate acceptance artifact. A run requiring external checkpointing remains CHECKPOINT_PENDING until that acknowledgment is verified; local signature and local chain completion do not override this state. The default outage policy is fail closed with no grace period unless the owner approves one in P-03/P-08 and records its exact bound. A monotonic counter alone can detect some rollback/truncation but does not retain missing event contents. A remote checkpoint independently retains the expected head. TPM/HSM non-exportability prevents key extraction under defined conditions; it does not prevent a compromised authorized Broker from invoking a signing operation. The signing service must enforce caller identity, purpose, run binding, execution state, event sequence and policy epoch where the selected provider can enforce these constraints independently of Broker application code. A provider that only authenticates the Broker process but trusts its requested payload does not contain a compromised Broker. External checkpoints enable detection of dishonest, missing, reordered or rolled-back records; they do not guarantee prevention of false statements by an authorized Broker.

### 6.5 Broker authentication requirements

| ID | Requirement | Preconditions | Negative test | Required evidence / PASS condition | Type | Dependency |
|---|---|---|---|---|---|---|
| AUTH-01 | Broker authenticates actual Worker principal, not claimed SID | IPC peer and process handle obtained by OS; role mapping provisioned | Worker connects with TokenUser SID different from Worker role SID | Denied before lease/claim; actual/expected SID, pipe peer PID and process identity recorded | N | P-04/P-05 |
| AUTH-02 | Broker rejects wrong token type/impersonation level | Token contract approved | Supply primary token where impersonation token required, or lower impersonation level | Denied; TokenType and level recorded | N + CI | P-04/P-05 |
| AUTH-03 | Broker rejects missing/extra groups, restricting SID or privileges | Exact token profile approved | Token lacks required restricting SID, has forbidden enabled privilege, wrong integrity level or unexpected enabled group | Denied; TokenGroups attributes, restricting SIDs, privileges and integrity recorded | N + CI | P-04/P-05 |
| AUTH-04 | Caller cannot impersonate another process identity | Authenticated IPC server obtains peer PID/process handle | Process A claims Process B PID/SID or replays stale process identity | Denied; peer-derived PID, creation identity and token do not match claim | N | P-04/P-05 |
| AUTH-05 | Replay of nonce/session cannot create another dispatch | Grant/execution/nonce binding and durable claim available | Replay same request, nonce or expired session after success/UNKNOWN | No second dispatch; durable state and dispatch count recorded | CI + N integration | Core Claim + P-04/P-05 |
| AUTH-06 | W14/Worker cannot mint tokens, acquire privileged lease or sign Evidence | Broker-only capabilities and signing policy implemented | W14/Worker calls token mint, lease acquisition or signing operation directly | Denied; no token/lease/signature created; audit event identifies caller | N | P-01/P-04/P-05 |

TokenUser SID is necessary but insufficient. Broker must also bind authenticated IPC peer, process creation identity, pinned executable identity/hash, service SID attributes, TokenGroups attributes, restricting SIDs, integrity level, privileges, Session ID and logon SID as required by approved policy. AccessCheck is an authorization calculation, not identity authentication. Distinct HANDLE values do not prove distinct principals.

### 6.6 Crash recovery requirements

| ID | Requirement | Preconditions | Negative test | Required evidence / PASS condition | Type | Dependency |
|---|---|---|---|---|---|---|
| REC-01 | Crash before dispatch cannot produce phantom execution | Durable Core Claim/dispatch protocol defined | Stop Broker after claim but before process creation | Reconciliation proves no child process created; state is safely not-dispatched or UNKNOWN if proof unavailable; no automatic redispatch | CI + N | Core Claim and process creation record |
| REC-02 | Crash after possible dispatch becomes UNKNOWN | Durable dispatch intent and Job/process evidence | Kill Broker after CreateProcess/Job assignment but before Core Complete | Core/W14 reconciliation returns UNKNOWN/IN_DOUBT; no second dispatch | CI + N | Core Claim, Job Object and durable evidence |
| REC-03 | Reboot does not auto-run UNKNOWN execution | Recovery record persisted before dispatch | Reboot during RUNNING or after loss of completion evidence | No automatic child/job restart or redispatch; prior execution remains UNKNOWN pending reconciliation | N | Durable state and startup policy |
| REC-04 | Missing/corrupt manifest cannot be interpreted as success or non-execution | Signed manifest and evidence inventory expected | Delete/corrupt manifest, event tail or Job evidence | Verification fails closed; state UNKNOWN; no automatic retry | CI + N | EV-01/EV-02 |
| REC-05 | Only authorized human decision permits new execution after UNKNOWN | Authenticated recovery authority and policy defined | Ordinary user/W14/Worker requests retry | Denied; no new Execution ID or dispatch | CI + N | P-04 and recovery authorization |
| REC-06 | Recovery decision is attributable and append-only | Evidence checkpoint and signing service available | Recover without actor/reason or alter prior recovery record | Decision includes actor, authority, reason, time, prior state, reconciliation evidence, old/new execution IDs and signature/checkpoint | CI + N | P-01/P-02/P-03/P-08 |
| REC-07 | Unknown external side effect is not repeated without reconciliation/idempotency | External side-effect contract identified | Simulate timeout after side effect but before Complete; request retry | State remains UNKNOWN; no new dispatch unless authorized reconciliation proves safe or destination idempotency contract is verified | CI + N integration | Destination-specific contract |

#### Recovery state machine

    CREATED
      -> CLAIMED
      -> DISPATCH_INTENT_DURABLE
      -> DISPATCHING
      -> RUNNING
      -> COMPLETED | FAILED

    Any ambiguous crash/reboot/evidence loss after dispatch may have started:
      -> UNKNOWN
      -> HUMAN_RECONCILIATION
           -> CONFIRMED_COMPLETED
           -> CONFIRMED_NOT_EXECUTED
           -> AUTHORIZED_NEW_EXECUTION
           -> REMAIN_UNKNOWN

Rules:

1. UNKNOWN must never auto-transition to CREATED, CLAIMED, DISPATCHING or RUNNING.
2. No automatic redispatch is permitted after ambiguous dispatch.
3. A new execution requires an authenticated human decision with actor, authority, reason and evidence. It receives a new Execution ID and links to the prior UNKNOWN execution.
4. At-most-once here means the control plane does not automatically issue a second dispatch for the same execution identity. It does not prove an external side effect occurred at most once.
5. If the destination may have accepted a side effect but no durable confirmation exists, state remains UNKNOWN unless destination reconciliation or independently verified idempotency resolves it.
6. Existing Core/W14 state names such as IN_DOUBT must be mapped explicitly to this specification's UNKNOWN; do not silently rename or alter the existing protocol.

## 7. Task 3 evidence — integration proof and exclusions

Task 3 evidence references:

- PC JUnit: D:\ROOM-HOP-ACCEPTANCE\evidence\TASK3-PC-INTEGRATION-02.xml
- PC transcript: D:\ROOM-HOP-ACCEPTANCE\evidence\TASK3-PC-INTEGRATION-02.txt
- W14 pinned commit: 2912613c052b89262cfc383181efc35ec080f030
- W10 pinned commit: 3c7faa044b52e20776e3074497d2fa27f24d63ec
- Reported result: 1 passed, 0 failed, 0 errors, 0 skipped; host Admin-PC; timestamp 2026-12-09T23:08:35.617002+07:00.

The test exercised the acceptance path Core HTTP → W14 Provider → W10 protected ingress → pytest worker → Core Claim/Complete, including the replay scenario described in the Task 3 acceptance record.

Task 3 does NOT prove:

1. Broker, W14 and Worker run as distinct, approved Windows principals.
2. Actual process primary-token SID, token groups/attributes, restricting SIDs, integrity level, privileges, Session ID or logon SID satisfy approved policy.
3. IPC peer identity is bound to actual process/token and cannot be caller-spoofed.
4. W14 or Worker cannot modify Snapshot content, owner, DACL, directory entries or ancestors.
5. Workspace open is handle-relative through every ancestor and rejects reparse substitution.
6. No pre-existing writable handle or seal-to-open TOCTOU race can alter executed content.
7. Evidence is immutable after finalization, tail-truncation resistant, rollback resistant or signed with a non-exportable Broker key.
8. A compromised Broker cannot misuse signing authority.
9. Crash/reboot produces UNKNOWN and prevents automatic redispatch.
10. The system is deployed as long-running Core/W14/W10 services on ports 8000/8031/8787 or is production-ready.
11. The system resists a compromised Local Administrator.

Task 3 is evidence of scoped integration only. It is not coverage for WS, EV, AUTH or REC native requirements.


## 8. Traceability matrix — authoritative

This is the single authoritative traceability matrix for the specification. §14.5 adds interpretive rules only and does not create a second competing matrix.

| Requirement family | Test IDs | Minimum evidence artifact | CI / integration may establish | Native / external-only proof |
|---|---|---|---|---|
| Workspace | WS-01…WS-04 | Token capture, ACL/owner readback, handle metadata, file IDs, before/after hashes, API status, race transcript | State logic, parser, deterministic hash comparisons | Win10 handle/share/reparse/ACL/effective-access and race behavior |
| Evidence finalization and integrity | EV-01…EV-04 | Signed manifest, signature verification, key/provider attributes, ACL transition, read-only reopen, checkpoint comparison | Canonical serialization, hash-chain and truncation logic, policy decision logic | Key non-exportability/provider behavior, actual ACL/handle denial, protected monotonic store and signing caller boundary |
| Witness semantics | EV-05…EV-06 | Witness request/ack, signed event, independent Core and W10 facts, verifier decision and rejection transcript | Hash-only witness behavior and semantic verifier logic with authenticated test fixtures | External witness persistence/authentication and independently sourced semantic corroboration |
| Broker authentication | AUTH-01…AUTH-06 | Peer PID/process identity, token evidence, role mapping, nonce/claim ledger, denied-operation transcript | Decision logic with synthetic token descriptions and replay state machine | Actual token and IPC peer binding, access checks and Broker-only privilege boundary |
| Workspace Lease / Job Object | LEASE-01…LEASE-06 | Lease ID, Grant/Execution/nonce, Core Claim ordering, Job Object identity/active-process state, descendant termination, final evidence and release transcript | Ordering/state-machine logic, mismatched IDs, failure-before-claim and simulated crash states | Actual lease handle lifetime, Job Object termination, descendant denial, restart/recovery and release ordering on target OS |
| Job Object launch and escape resistance | LEASE-07…LEASE-09 | Process creation flags, Job identity/limits, assignment/membership, worker-entry marker, breakaway attempts and descendant accounting | Contract/state-machine tests and negative API decision logic | Native Win10 19045 suspended launch, membership-before-resume, breakaway/nested-job behavior and KILL_ON_JOB_CLOSE |
| Witness / Core / lease recovery | LEASE-10…LEASE-12 | State transition log, witness request/ack, lease state, Core readback, durable state snapshots and evidence references | State-machine and Core/W14 integration, failure/restart simulation | External witness integration and native restart/recovery behavior where required |
| Lease capability / handle ownership | LEASE-13…LEASE-14 | Actual process/token identities, handle inheritance/duplication result, Broker identity, durable lease/Job state and recovery transcript | Capability decision logic and simulated stale-handle/PID-reuse cases | Native Win10 19045 handle inheritance/duplication/close behavior, Broker crash and process identity binding |
| Recovery | REC-01…REC-07 | Durable state snapshots, process/Job evidence, reboot/crash transcript, human decision signature | State-machine transitions and malformed/missing evidence handling | Actual process termination, restart/reboot, Job Object and target OS recovery semantics |

Every test report must include requirement ID, source/test commit, environment, preconditions, attack attempt, expected/actual result, evidence filenames and hashes, status, reviewer and deviations. A skipped test is NOT RUN, never PASS. CI PASS for one family does not imply native or external PASS for another family.

## 9. PASS / BLOCKED rules

| Status | Allowed meaning | Forbidden interpretation |
|---|---|---|
| PASS-DOCUMENTATION | Requirements, threat boundaries, provisioning inputs, negative tests and traceability are complete and internally consistent | Not security or implementation pass |
| PASS-CI | Named CI tests actually executed and passed on recorded commit | Does not prove Windows 10 build 19045 native behavior |
| PASS-NATIVE | Required native tests executed on build 19045 with actual process tokens, ACLs, handles and evidence inspected | Does not imply resistance to Local Administrator or untested threat classes |
| BLOCKED | Missing provisioning, implementation, environment or evidence prevents acceptance | Must not be upgraded based on design intent or skipped tests |
| NOT RUN | Test has not executed | Must not be reported as PASS or PASS-CI |

### 9.1 Current gates

- Layer A: IN PROGRESS; requires owner approval and independent review recorded against an immutable commit.
- Layer B: BLOCKED until P-01…P-08 and P-10 are approved/provisioned as applicable. P-10 is mandatory for every enabled function that depends on policy validity, signer validity, revocation freshness, evidence ordering or checkpoint freshness. If P-10 is unavailable or not approved, those time-dependent functions MUST remain fail-closed and cannot be used to claim Layer B acceptance. P-09 is the separate native-host prerequisite for Layer C.
- Layer C: NOT RUN until P-09 is available and native acceptance is separately authorized.
- EV-02: BLOCKED until anti-truncation anchor/checkpoint authority are selected and provisioned.
- EV-03: BLOCKED until non-exportable key/provider and authorized-use boundary are selected and tested.
- AUTH: BLOCKED until principal model, IPC peer binding and token provenance are implemented.
- LEASE: LEASE-01…LEASE-06 specified; implementation and native lease/Job lifecycle acceptance NOT RUN.
- REC: design specified; implementation and native crash/reboot tests NOT RUN.
- Trusted time: P-10 NOT APPROVED; time-dependent policy decisions fail closed if trusted time/freshness cannot be established.
- External checkpoint: no grace period assumed until owner approval; finalization remains CHECKPOINT_PENDING until required witness acknowledgment is verified.
- W14 R-04 HTTP 503 gate remains closed.
- G1 remains CLOSED.
- Privileged acceptance runner remains inert/fail-closed.

## 10. Implementation sequence after provisioning

1. Obtain owner decisions P-01–P-05; do not infer identities or cryptographic configuration.
2. Approve exact DACL/owner/ACE and handle/share-mode profiles for every object class.
3. Implement authenticated machine bootstrap and handle-pinned policy read; verify exact raw bytes before parsing.
4. Implement protected anti-rollback state and revocation freshness; fail closed on unavailable/stale state.
5. Implement authenticated IPC peer/process/token provenance and Broker-only token minting.
6. Replace caller-supplied raw HANDLE/descriptor APIs with opaque process-local capabilities.
7. Implement handle-bound runtime verification and process creation from verified bundle.
8. Implement Snapshot seal, lease lifetime and Job Object termination coupling.
9. Implement Evidence finalization, writer-right revocation, independent read-only verification, signed manifest and external checkpoint.
10. Implement UNKNOWN recovery and human-authorized reconciliation.
11. Run deterministic CI; report PASS-CI only for executed tests.
12. After separate authorization and provisioning, run native Win10 build 19045 negative tests. Do not enable privileged runner merely because CI is green.
13. Independently review evidence and deviations. Any failure or skipped required native test keeps the relevant gate BLOCKED.
14. G1 may only be reconsidered through its own authorization and gate review; no automatic opening follows from this document.

## 11. Source baseline and implementation gaps

These repository components are useful primitives, not complete security controls:

| Component | Existing capability | Remaining gap |
|---|---|---|
| r04_machine_policy_schema.py | Strict JSON/schema-shape validation, duplicate-key rejection and cross-field checks | Returns a shape, not trusted policy; no anchor, signature, machine binding, protected epoch or revocation |
| r04_runtime_manifest.py | Exact-byte signature callback interface and staging inventory checks | Callback/allowlist caller-supplied; path-based inventory has TOCTOU; no authenticated runtime capability |
| windows_ancestor_walker.py | Handle-relative ancestor traversal, no-reparse checks and AccessCheck against supplied tokens | Supplied token handles/role SIDs are not authenticated to IPC peers/process identities |
| windows_workspace_acl.py | Windows ACL construction and readback primitives under current LocalSystem assumptions | No approved service identity model or target Win10 effective-rights acceptance |
| windows_handle_namespace.py | Handle-relative child directory creation with fixed profiles | Requires privileged identity; hosted CI does not execute LocalSystem native path |
| r04_evidence_root.py | Pins evidence-root ancestor and writer handles and checks selected properties | Raw token/HANDLE inputs; leaf check is not full exact ACL policy; no opaque authenticated capability |
| r04_evidence_writer.py | Exclusive handle-relative file creation primitive | Accepts raw HANDLE and caller descriptor bytes; no production capability boundary |
| Evidence finalizer | Flush/hash receipt through open handle | Point-in-time receipt only; does not revoke later write/reopen capability |
| Privileged acceptance runner | Inert fail-closed stub | Native acceptance has not run; do not re-enable without approved trust bootstrap |

The source audit in WP-CO-05_R04_TRUST_BOOTSTRAP_READINESS_AUDIT_20261210.md remains the readiness baseline. No source capability above should be described as completed Broker integration.

## 12. Decision log

| ID | Decision/question | Current decision |
|---|---|---|
| DEC-01 | Is Local Administrator in prevention threat model? | No; explicitly outside scope, with external detection/quarantine requirements |
| DEC-02 | Is a Trust Anchor selected? | No; owner decision required |
| DEC-03 | Is TPM, DPAPI or HSM approved? | No; comparison only |
| DEC-04 | Is Broker identity LocalSystem? | Not approved. LocalSystem is an implementation baseline, not a proven OS requirement |
| DEC-05 | Are W14 and Worker role SIDs approved? | No |
| DEC-06 | Is hash chain alone sufficient for Evidence? | No; independent anti-truncation/rollback checkpoint required |
| DEC-07 | Does non-exportable key alone make Evidence immutable/truthful? | No; authorized-use boundary, storage ACL/handle transition and independent checkpoint also required |
| DEC-08 | Does Task 3 satisfy Task 4? | No; Task 3 proves scoped integration only |
| DEC-09 | Does at-most-once prove an external side effect happened once? | No; destination reconciliation/idempotency is required |
| DEC-10 | Can runner/HTTP 503/G1 change as part of B2b.5J? | No |

## 13. Current disposition — superseding v0.5 summary

- Reviewed specification baseline: v0.5 corrective draft; exact blob SHA is recorded in the append-only build journal and PR commit history. This document is NOT PASS-DOCUMENTATION.
- B2b.5J requirements: WS-01…WS-04; LEASE-01…LEASE-14; EV-01…EV-06; AUTH-01…AUTH-06; REC-01…REC-07 are specified at design level only. New native/external test IDs remain NOT RUN.
- CI: Workflow #232 / run 48477176498 passed Ubuntu and Windows for the existing R-04 HTTP gate regression suite only. This is not CI evidence for the newly added LEASE-07…LEASE-14 or EV-05…EV-06 requirements.
- Trust Anchor: NOT SELECTED. P-01…P-10 remain owner-controlled and not fully approved/provisioned.
- Layer A: IN PROGRESS; coordinator consistency audit is not a separate independent reviewer approval. Independent reviewer approval: NOT RECORDED. Owner approval: NOT RECORDED.
- Layer B: BLOCKED; no integrated authenticated Broker, Lease, Job Object and Evidence capability has been proven.
- Layer C: NOT RUN; native Windows 10 build 19045 acceptance has not occurred.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED at last repository metadata readback.

No key, certificate, SID, account, service, ACL, privilege, protected root, TPM state or local machine configuration was created or changed by this specification.

## 14. v0.4 corrective requirements — superseding clarifications from B2b.5J.3

This section is normative and supersedes any less-specific wording in §§6.2–6.4, §8 and §9 where they conflict. It addresses review findings FJ-01…FJ-04. This remains a documentation draft; it does not implement or prove these controls.

### 14.1 Job Object containment and launch ordering (FJ-01)

The Broker launch contract MUST enforce this order:

`PROCESS_CREATED_SUSPENDED → ASSIGNED_TO_APPROVED_JOB → JOB_MEMBERSHIP_VERIFIED → RESUME_ALLOWED`.

No Worker instruction may execute before assignment and membership verification succeed. If any step fails, terminate the suspended process, verify it is no longer active, retain the lease until cleanup is confirmed, and do not dispatch or report execution success.

The approved Job Object profile MUST:
- Require `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`.
- Prohibit `JOB_OBJECT_LIMIT_BREAKAWAY_OK` and `JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK`; no exception is implied by this specification.
- Define whether nested jobs are prohibited or which exact parent/child job hierarchy is permitted on Windows 10 build 19045. Until that compatibility and policy are proven, fail closed on unexpected nested-job assignment or membership.
- Prevent the Worker from receiving handles or rights that permit it to close, replace, or reconfigure the controlling Job Object.
- Bind the Job Object handle, root process creation identity, execution ID, lease ID and Core Grant to one opaque Broker-owned execution capability.

All descendants MUST remain in the approved Job Object. The Broker must verify the platform's child-process job inheritance behavior and test attempts to create breakaway processes, use silent breakaway, assign to another job, or exploit nested-job behavior. A zero active-process count is meaningful only after the launch contract proves no permitted escape path exists. PID disappearance alone is never sufficient.

Add the following native test IDs under LEASE:
- **LEASE-07:** suspended process is assigned to the exact approved Job Object and membership is verified before resume; instrument the worker entry point to prove it did not execute earlier.
- **LEASE-08:** breakaway and silent-breakaway attempts are denied; attempted nested-job changes are denied or follow the explicitly approved hierarchy; all created descendants remain accounted for by the approved Job Object.
- **LEASE-09:** Job Object close/termination and KILL_ON_JOB_CLOSE behavior are verified on Win10 build 19045; no Worker/W14 handle can close or alter the controlling Job Object.

Required evidence includes Job Object limit flags read back from the actual handle, process creation flags, root process identity, assignment result, membership/accounting data, child-process tree observations, and API status. Synthetic CI state-machine tests cannot establish these native properties.

### 14.2 Evidence, witness, lease release and Core Complete ordering (FJ-02)

The following states are distinct and MUST NOT be collapsed:
1. `LOCAL_EVIDENCE_VERIFIED`: evidence files are flushed, independently reopened read-only, and local manifest/signature/inventory checks pass.
2. `CHECKPOINT_PENDING`: local evidence is retained, but a required independent witness acknowledgment has not been verified.
3. `EXTERNALLY_CHECKPOINTED`: the witness acknowledgment is authenticated and binds the machine enrollment, policy epoch, run ID, highest sequence, chain head, request ID and witness sequence/time.
4. `FINAL_EVIDENCE_ACCEPTED`: all required local and external checks have passed under the approved policy.

The Workspace Lease protects the live Snapshot and execution lifetime. It MUST remain held while the Job Object may still contain a process or while process termination is unconfirmed. Once the Job Object is authoritatively terminated and `LOCAL_EVIDENCE_VERIFIED` is complete, the lease MAY be released even if the evidence state remains `CHECKPOINT_PENDING`, but only if the signed/local evidence and all required reconciliation metadata have been durably moved to a separately protected Evidence root that does not depend on the leased Snapshot. This release does not mean the run is externally finalized or accepted.

If policy explicitly requires witness acknowledgment before lease release, that policy must be separately approved and must define bounded availability/recovery behavior; no indefinite lease retention may be inferred from this draft.

Core Complete is a separate durable reconciliation step. The implementation MUST record whether Core Complete occurred before or after lease release and support restart reconciliation at both boundaries. If Core Complete times out or fails after lease release:
- retain the durable execution identity and evidence references;
- set Core/W14 state to `UNKNOWN` / `IN_DOUBT` unless an authoritative read proves completion;
- do not redispatch;
- do not reopen or mutate the sealed Snapshot;
- reconcile Core Claim/Complete against the signed evidence and witness state;
- allow only an authenticated reconciliation operation to update the existing execution record.

The canonical sequence is therefore:

`GRANT_VALIDATED → WORKSPACE_LEASE_ACQUIRED_AND_VERIFIED → CORE_CLAIM_COMMITTED → DISPATCH_INTENT_DURABLE → JOB_ASSIGNED_AND_VERIFIED → JOB_RUNNING → JOB_TERMINATED_WITH_ALL_DESCENDANTS → LOCAL_EVIDENCE_VERIFIED → WORKSPACE_LEASE_RELEASED → CHECKPOINT_PENDING | EXTERNALLY_CHECKPOINTED → CORE_COMPLETE_RECONCILED → FINAL_EVIDENCE_ACCEPTED`.

Where the owner-approved policy requires witness acknowledgment before lease release, the transition is instead explicitly `LOCAL_EVIDENCE_VERIFIED → EXTERNALLY_CHECKPOINTED → WORKSPACE_LEASE_RELEASED`. No implementation may silently choose between these policies.

Add tests:
- **LEASE-10:** witness unavailable before and after local evidence verification; assert correct checkpoint state and approved lease behavior.
- **LEASE-11:** Core Complete timeout/failure after lease release; assert UNKNOWN/IN_DOUBT, no redispatch, and successful reconciliation of the same execution identity only.
- **LEASE-12:** restart at each boundary (local verification, checkpoint pending, lease released, Core Complete pending); assert no false FINAL_EVIDENCE_ACCEPTED and no loss of evidence references.

### 14.3 Independent witness semantics and compromised-Broker residual (FJ-03)

A hash-only external witness that stores and acknowledges a chain head can detect later truncation, rollback or head mismatch against its retained checkpoint. It MUST NOT be described as proving that the Broker's event assertions were true when submitted.

A witness acknowledgment is **cryptographic checkpointing only** unless the witness independently verifies event semantics against authenticated facts from separate authorities. Semantic verification requires a documented verifier that:
- obtains Core Claim/Complete state from the Core authority, not from Broker-supplied copies;
- obtains W10 Job Object/process termination facts from an independently authenticated execution authority or evidence source;
- validates allowed event ordering and state transitions;
- binds each corroborated fact to the same Grant, Execution ID, nonce, Job Object identity and policy epoch;
- rejects contradictory, missing, stale or replayed facts before issuing a semantic acknowledgment.

Add:
- **EV-05:** submit a correctly signed but semantically false completion/termination event to a hash-only witness; expected result is explicitly `NOT DETECTED BY HASH-ONLY CHECKPOINT`, not PASS for semantic truth.
- **EV-06:** submit the same false event to an independently corroborating semantic verifier; it must reject when Core or W10 facts contradict the assertion. If no such verifier is provisioned, classify semantic truth as an explicit residual risk and do not claim it is prevented or detected.

The threat model must distinguish (a) cryptographic integrity/checkpointing, (b) independent semantic corroboration, and (c) residual truthfulness risk from a compromised authorized Broker. A signed, checkpointed false assertion remains possible where no independent source corroborates it.

### 14.4 Lease capability ownership and HANDLE lifecycle (FJ-04)

The production interface MUST expose an opaque, process-local Lease capability, not a raw integer HANDLE, path, caller-provided SID or caller-selected security descriptor. The capability contract must specify:
- authenticated Broker process creation identity as the sole lease owner;
- non-inheritable handle creation and explicit handle-inheritance list for child launch;
- no duplication/transfer to W14 or Worker; any internal duplication must be Broker-authorized, purpose-limited, recorded and closed deterministically;
- W14/Worker cannot close, replace, duplicate or release the lease;
- only the owning Broker capability can request release after the required state predicates pass;
- Broker crash/handle closure behavior is fail-closed and reconciled against Job Object and durable lease state; handle closure alone must not imply safe release while a Job may still be active;
- capability invalidation, stale-handle rejection, process-reuse/PID-reuse resistance and cleanup failure handling.

Add:
- **LEASE-13:** W14/Worker attempts to inherit, duplicate, transfer, close or release the Lease capability; all unauthorized operations fail and the Broker-held lease remains valid.
- **LEASE-14:** Broker crash, duplicated/stale handle and PID reuse scenarios cannot cause premature release or bind a new process to an old lease; recovery enters UNKNOWN where state cannot be proven.

### 14.5 Updated traceability and gate rules

Section 8 is the single authoritative traceability matrix for all test IDs. The IDs introduced by this corrective section are LEASE-07…LEASE-14 and EV-05…EV-06; their required environments and evidence are fully mapped in §8. This section does not replace or duplicate the matrix.

The implementation/review record MUST distinguish:
- CI-only state-machine and malformed-input tests;
- integration tests for Core/W14/W10 stable-ID correlation;
- native Win10 19045 Job Object, handle inheritance, duplication and process-token tests;
- external witness cryptographic checkpoint tests;
- independent semantic-corroboration tests.

No new ID is PASS merely because it is specified. Until its required environment and evidence exist, its status is NOT RUN or BLOCKED. Layer A remains IN PROGRESS pending a separate independent reviewer and owner approval. Layer B remains BLOCKED; Layer C remains NOT RUN; privileged runner remains inert; W14 HTTP 503 and G1 remain closed.

### 14.6 Superseding status matrix

| Area | Current status | Exit evidence still required |
|---|---|---|
| Layer A | IN PROGRESS | Independent review of exact v0.4 commit/blob and owner approval |
| Layer B | BLOCKED | Approved/provisioned P-01…P-10 as applicable; integrated Broker controls and deterministic tests |
| Layer C | NOT RUN | Separately authorized native Windows 10 build 19045 acceptance |
| LEASE-07…LEASE-14 | SPECIFIED / NOT RUN | Native launch, Job Object, handle and recovery evidence |
| EV-05…EV-06 | SPECIFIED / NOT RUN | External witness and independent semantic verifier evidence |
| Trust Anchor | NOT SELECTED | Owner decision and independent provisioning record |
| Privileged runner | INERT / EXIT 90 | Separate approved trust-bootstrap and runner security review |
| W14 R-04 HTTP 503 | CLOSED | Independent gate review and separate authorization |
| G1 | CLOSED | Separate G1 authorization and evidence review |


