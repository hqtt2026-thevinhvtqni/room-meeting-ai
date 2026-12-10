# WP-CO-05 R-04 — Task 4 WS/EV Traceability & Identity Decision Matrix

Date: 2026-12-10
Workstream: W70 / WP-CO05 / Task 4 / R-04
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`
Baseline HEAD reviewed: `c3a99698b1c19e47487c39609a81a07fcf1056d5`
Status: DOCUMENTATION ALIGNMENT / OWNER DECISIONS AND NATIVE ACCEPTANCE BLOCKED

## 1. Purpose and scope

This addendum reconciles the Task 4 WS/EV threat-model identifiers in
`WP-CO-05_R04_THREAT_MODEL_WS_EV_20261210.md` with the earlier consolidated
Machine Trust Provisioning Specification v0.5, whose authoritative matrix is
§8 and whose evidence requirements are §6.4.

It also records the three Broker identity candidates for an owner decision and
the independent Trust Anchor governance dependencies.

This is a documentation-only decision aid. It does not select an identity,
Trust Anchor, SID, key, algorithm, root path, DACL, or provisioning mechanism.
It does not implement or prove any WS/EV control.

## 2. Identifier crosswalk — Threat Model to specification

The two documents use different EV numbering and granularity. Identical
identifier text must not be interpreted as identical semantics.

| Task 4 Threat Model ID | Threat Model meaning | Earlier specification mapping | Relationship / required interpretation |
|---|---|---|---|
| TM-EV-01 | Evidence root and ancestors protected from Worker, W14 and ordinary-user read/write/replace | Spec EV-01 precondition; P-07; WS-01/WS-02; AUTH-01/AUTH-03 | Supporting namespace and effective-access boundary. Not equivalent to final-file immutability by itself. |
| TM-EV-02 | Evidence finalization hashes/identifies the file through the same pinned HANDLE; no path reopen | Spec EV-01 | Direct implementation refinement of the finalization and independent read-only verification requirement. Requires writer-handle revocation/closure and readback; a digest receipt alone is insufficient. |
| TM-EV-03 | Only Broker-owned signer issues final attestation; W14/Worker cannot sign or rewrite | Spec EV-03 and EV-04 | EV-03 covers non-exportable key and authorized signing use. EV-04 adds run, purpose, sequence, execution-state and policy-epoch constraints. TM-EV-03 must not be read as satisfying all EV-04 constraints unless they are explicitly enforced. |
| TM-EV-04 | Receipt/lease event sequence is durable, replay-safe and reconciled; UNKNOWN never redispatches | Spec LEASE-01…LEASE-14 and REC-01…REC-07; related journal/receipt contracts | Cross-domain lifecycle requirement, not a one-to-one member of the earlier EV family. Preserve the LEASE/REC identifiers as the authoritative detailed test families. |
| TM-EV-05 | Local Administrator tampering detectable only through an independent trust anchor/counter | Spec EV-02, EV-05 and EV-06; P-01/P-02/P-03/P-08 | EV-02 is anti-truncation/rollback. EV-05 states hash-only witness cannot detect semantic falsehood. EV-06 requires independent semantic corroboration. A counter/checkpoint does not prove event truth. |

## 3. Reverse crosswalk — specification to Threat Model

| Earlier specification requirement | Threat Model coverage | Alignment result |
|---|---|---|
| Spec EV-01 — finalized evidence cannot be modified by W14/Worker and is independently verifiable | TM-EV-01 + TM-EV-02 | COVERED across two Threat Model requirements; do not collapse them into one control. |
| Spec EV-02 — detect chain truncation and rollback | TM-EV-05 | COVERED only when a provisioned independent checkpoint/monotonic anchor exists. Currently BLOCKED. |
| Spec EV-03 — Broker signing key non-exportable and signing use authorized | TM-EV-03 | PARTIAL until actual key/provider and caller authorization are implemented and tested. |
| Spec EV-04 — signing authority restricts run/purpose/sequence/state/epoch | TM-EV-03 | PARTIAL / GAP: Threat Model wording does not fully enumerate or prove all EV-04 constraints. Keep EV-04 as a separate acceptance obligation. |
| Spec EV-05 — hash-only witness semantic limitation | TM-EV-05 | COVERED as an explicit limitation: hash-only checkpoint does not establish semantic truth. |
| Spec EV-06 — independent semantic corroboration | TM-EV-05 | PARTIAL / NOT IMPLEMENTED unless independent Core/W10 facts and verifier authority are provisioned. If unavailable, record residual risk; do not claim prevention or detection. |

### Required reconciliation rule

The Threat Model IDs are threat-facing summaries. The Machine Trust Provisioning Specification §8 remains the authoritative
test-ID/environment traceability matrix for WS, LEASE, EV, AUTH and REC
families. Do not renumber the earlier specification's EV-01…EV-06 to match
the Threat Model's EV-01…EV-05. In implementation reports, qualify identifiers
as `TM-EV-xx` or `SPEC-EV-xx` to avoid ambiguity.

### Open mapping gap

TM-EV-03 must explicitly retain the stronger Spec EV-04 signing-authorization
conditions: authenticated caller, run ID, purpose, event sequence, execution
state and policy epoch. If the selected signing provider cannot independently
enforce these conditions against a compromised authorized Broker, classify
the remaining exposure as NOT PREVENTED / RESIDUAL and require the applicable
external witness/semantic-verifier controls. Do not silently treat a Broker
process identity check as sufficient.

## 4. Broker identity decision matrix — decision aid only

No production identity is approved. The three candidates below are alternatives,
not implementation instructions. LocalSystem appearing in current source guards
or test fixtures remains an implementation/test baseline only and is not an
approved production identity or proven Windows API requirement.

| Candidate | Advantages | Costs / risks / unresolved questions | Decision owner | Deadline / gate |
|---|---|---|---|---|
| A. LocalService + unique service SID | Built-in low-privilege service account; no dedicated password lifecycle; unique service SID can distinguish the Broker in ACLs while retaining SYSTEM recovery as a separately controlled principal. | LocalService base identity is shared; exact service-SID attributes and token membership must be verified. Current SYSTEM-owned DACL builders are not compatible by assumption. Define owner semantics, minimum positive Broker rights, W14/Worker denials, service configuration, token minting and Session 0/interactive-agent boundary. | Product Owner (Anh Vinh) decides; designated Windows/service administrator provisions after approval. Xu supplies technical comparison; Vi implements only after decision. | Owner date NOT ASSIGNED. Decision required before native Broker identity provisioning and Layer B admission. |
| B. Virtual service account (`NT SERVICE\<ServiceName>`) | Per-service Windows-managed identity; no manually managed password; service-specific principal can be used in ACLs and service isolation; avoids a shared LocalService user identity. | Verify target Windows 10 build 19045 service-token contents, service SID enablement/owner behavior, logon and resource access, service restart/recovery and network-resource behavior. Requires service configuration and exact ACL profile designed for this principal; does not solve W14/Worker token separation or Session 0 desktop interaction. | Product Owner (Anh Vinh) decides; designated Windows/service administrator provisions after approval. Xu supplies technical comparison; Vi implements only after decision. | Owner date NOT ASSIGNED. Decision required before native Broker identity provisioning and Layer B admission. |
| C. Dedicated service user (local or domain-managed; gMSA only if an approved AD environment supports it) | Explicitly separate account lifecycle and principal; can be tailored to minimum local rights and resource access; domain-managed service identity may avoid a manually stored password where supported. | Account provisioning, password/managed-account lifecycle, service-logon rights, rotation/revocation, recovery and machine/domain dependencies. Local account has separate secret management; domain account availability cannot be assumed. Verify exact token privileges/groups and ACL owner behavior. | Product Owner (Anh Vinh) decides; designated Windows/identity administrator provisions after approval. Xu supplies technical comparison; Vi implements only after decision. | Owner date NOT ASSIGNED. Decision required before native Broker identity provisioning and Layer B admission. |

### Decision constraints

1. Choose only after the Broker process/IPC composition and W10 session/desktop
   requirements are defined. A service in Session 0 must not be assumed to
   provide interactive desktop control.
2. The selected Broker identity must be distinct in authority from W14 and
   Worker. W14 is an authenticated request client, not a namespace owner or
   evidence signer. Worker receives only the execution-specific rights.
3. The DACL/owner profile must be versioned for the chosen identity. Do not
   change the current LocalSystem guards or ACL builders merely to make a
   candidate appear supported.
4. No SID, service SID attribute, token group, integrity level, privilege set,
   logon SID or actual effective-access result is measured or asserted in this
   decision document.
5. Do not create accounts, configure services, adjust privileges, change ACLs
   or run a privileged test to resolve this design decision.

### Measurement boundary

Before the Broker implementation and its service/IPC boundary are accepted,
there is no production Broker token to measure. Real TokenUser SID, service
SID attributes, TokenGroups/restricting SIDs, integrity level, enabled
privileges, token type, session/logon SID and effective AccessCheck evidence
move to Layer C, after the owner selects an identity and the Broker
implementation is accepted for isolated native testing. Synthetic test
tokens remain test fixtures and must not be reported as production identity
evidence.

## 5. Independent Trust Anchor — governance and dependency status

**Trust Anchor: NOT SELECTED. Provisioning authority and custodian: NOT ASSIGNED.**

The independent anchor is a new trust dependency, not a free property of the
existing Broker design. Selecting a technology is insufficient: the owner
must also designate who provisions it, who holds custody, who authorizes
rotation/revocation/re-enrollment, and which independent verifier consumes
the checkpoint.

| Candidate mechanism | What it can contribute | Required authority / custody decision | Limitation that must remain explicit |
|---|---|---|---|
| TPM-backed key / NV counter | Hardware-backed key protection and, where supported and provisioned, monotonic state | Machine enrollment authority provisions and binds the key/counter; named custodian controls recovery/re-enrollment; independent verifier retains/validates expected checkpoint | TPM non-exportability does not stop a compromised authorized Broker from requesting a signature. TPM NV alone does not retain deleted event contents. |
| HSM-backed signing | Key custody and signing operations governed by HSM/provider policy | Named HSM/security administrator provisions key and caller policy; key custodian owns rotation/revocation; independent verifier owns trust configuration | HSM caller authentication alone may still sign semantically false Broker payloads unless run/purpose/sequence/state policy is enforced independently. |
| Remote append-only witness / WORM log | Independently retained event-chain head/checkpoint and stronger detection of truncation/rollback | Service owner provisions the tenant/endpoint and retention policy; security owner controls credentials/access; independent verifier validates acknowledgments and outage behavior | Remote checkpoint detects missing/reordered/rolled-back records only within its protocol; it does not by itself prove the truth of a signed event. |
| DPAPI Machine Scope (comparison only) | Machine-scoped protection for local secret material | Machine administrator provisions machine protection and ACLs; owner must separately define independent verifier/checkpoint | Not equivalent to a hardware non-exportable key or an independent remote anchor against a determined Local Administrator controlling the host. |

### Mandatory owner/provisioning record

Before any EV claim that depends on independent anchoring can move out of
BLOCKED, record all of the following:

- Anchor mechanism and exact provider/device/service identity.
- Decision owner and approval record.
- Provisioning authority and authorized provisioning procedure.
- Key/counter/checkpoint custodian and separation from Broker runtime authority.
- Independent verifier owner, trust bootstrap and expected-key/checkpoint source.
- Machine enrollment binding and anti-rollback semantics.
- Key rotation, revocation, compromise response and machine re-enrollment.
- Trusted-time source/freshness policy (P-10) wherever expiry, revocation or
  checkpoint freshness is evaluated.
- Outage behavior, retention, recovery and evidence export/verification path.
- Native/external acceptance evidence and explicit residual risks.

Until that record exists:
- TM-EV-05 and Spec EV-02 remain BLOCKED.
- Spec EV-05/EV-06 witness and semantic-verification claims remain NOT RUN /
  BLOCKED according to their external dependencies.
- No post-event Local Administrator detection guarantee may be claimed.
- A local hash chain, local signature, local counter or hosted CI result is
  not a substitute for the independent anchor.

## 6. Current gate disposition

| Area | Status | Reason |
|---|---|---|
| Threat Model / specification EV crosswalk | DOCUMENTED IN THIS ADDENDUM | Identifier mapping and semantic gaps are explicit; this is not security acceptance. |
| Broker identity choice | BLOCKED / OWNER DECISION REQUIRED | Three candidates remain unselected. |
| Trust Anchor selection and provisioning | BLOCKED / OWNER DECISION REQUIRED | No anchor, provisioning authority, custodian or independent verifier is assigned. |
| TM-EV-01 / TM-EV-02 implementation acceptance | NOT PASS | Requires selected identities, protected roots, native handle/ACL/effective-access and finalization evidence. |
| TM-EV-03 signing acceptance | NOT PASS | Requires Broker boundary, selected signer/provider and Spec EV-03/EV-04 enforcement. |
| TM-EV-04 lifecycle acceptance | NOT PASS | Requires integrated Broker/IPC/Core/Job Object path and native crash/recovery evidence. |
| TM-EV-05 independent detection | BLOCKED | Requires selected/provisioned independent anchor and verifier; semantic truth additionally requires independent corroboration. |
| Layer A | IN PROGRESS | Documentation alignment does not equal approved specification or owner approval. |
| Layer B | BLOCKED | Owner-controlled P-01…P-08 and P-10 decisions/provisioning remain incomplete as applicable. |
| Layer C | NOT RUN | P-09 target Win10 19045 acceptance host and separately authorized isolated identity are not available/evidenced. |
| W14 HTTP 503 / G1 | CLOSED | No gate transition authorized. |
| PR #100 | OPEN / DRAFT / UNMERGED | No merge or release action. |

## 7. Non-actions and next sequence

No source runtime code, tests, Windows account, service, privilege, ACL, registry,
TPM, HSM, DPAPI material, key, certificate, protected root, process, deployment,
W14 gate or G1 state was changed. No native acceptance runner was invoked.

Next sequence:
1. Owner records the Broker identity decision and assigns a Windows/service
   provisioning authority.
2. Owner selects the Trust Anchor model and assigns provisioning, custody and
   independent-verifier roles; resolve P-01/P-02/P-03/P-08 and P-10.
3. Update the authoritative specification and versioned ACL/owner profile to
   reflect the approved identity and anchor. Preserve unresolved residuals.
4. Only after Broker implementation acceptance, prepare Layer C native
   identity/token/ACL/handle/Job Object/evidence measurements in an isolated
   Windows 10 build 19045 environment.
5. Keep all WS/EV claims BLOCKED or NOT RUN until the exact evidence and
   acceptance conditions in the authoritative traceability matrix are met.

**Identifier note:** repository records already use B2b.5V for typed
lost-response reconciliation. This identity decision matrix is therefore
recorded as a Task 4 WS/EV addendum, not mislabeled as B2b.5V.


## 4A. Owner decision record — Broker identity

**Decision status: OWNER APPROVED — OPTION A.**

- Decision owner: Product Owner (Anh Vinh).
- Decision: **A — LocalService + unique Service SID** for the Windows Workspace Broker.
- Decision record: explicit Owner instruction in the W70 conversation on 2026-12-10; no additional conditions or notes supplied.
- Option B (Virtual Service Account) and Option C (Dedicated Service User): NOT SELECTED.
- Scope: architecture/identity selection only. This approval does **not** authorize account/service provisioning, service installation or reconfiguration, privilege assignment, ACL/DACL changes, registry changes, native privileged execution, deployment, merge, or gate transition.

### Approved target identity — requirements to implement and verify

1. Run the Broker under the built-in `NT AUTHORITY\\LOCAL SERVICE` account, with its **unique service SID** enabled for the exact Broker service name.
2. Treat the shared LocalService base SID and the unique service SID as distinct principals. Resource ACLs must grant Broker-only rights to the unique service SID, not broadly to every LocalService process.
3. Do not retain SYSTEM-only ownership or access assumptions by silently broadening permissions. Produce a versioned owner/DACL profile for the approved identity and prove exact owner, protected-DACL state, ACE SID/mask/flags, inheritance behavior and effective access on the target filesystem.
4. Keep W14 and Worker authority separate. W14 remains a request client; Worker receives only execution-specific rights. Neither may inherit Broker namespace, signer, or evidence-finalization authority.
5. Prove OS-derived Broker process identity and named-pipe peer authentication against the actual service token. Caller-supplied PID/SID claims or fixture tokens are not proof.
6. Verify service SID type/attributes and actual token membership, TokenUser, TokenGroups/restricting SIDs, integrity level, enabled privileges, token type, session/logon SID, service configuration and restart behavior in the approved isolated native environment.
7. Reassess Session 0 and W10 interactive-agent separation. This identity decision does not grant the Broker an interactive desktop or justify moving UI automation into the service process.

### Ownership and gate

- Product Owner: approves the identity choice (completed).
- Designated Windows/service administrator: **NOT YET ASSIGNED**; must be named before provisioning.
- Xu: technical comparison and independent review of the resulting identity/ACL design.
- Vi: implement the approved design only within the existing PR branch and non-privileged scope; no host provisioning or privileged execution.
- Native token/ACL measurements remain Layer C work and cannot be claimed until Broker implementation is accepted and the authorized Windows 10 build 19045 test environment is available.
- Trust Anchor remains **NOT SELECTED**; provisioning authority, custodian and independent verifier remain **NOT ASSIGNED**. This decision does not unblock TM-EV-05 or Spec EV-02/EV-05/EV-06.
- Layer A remains IN PROGRESS; Layer B remains BLOCKED pending the required design/provisioning authority and implementation evidence; Layer C remains NOT RUN.
- PR #100 remains OPEN / DRAFT / UNMERGED. W14 HTTP 503 and G1 remain CLOSED.

### Next permitted work

Proceed with a non-privileged design/code audit for LocalService + unique Service SID compatibility: inventory current LocalSystem guards, service/IPC assumptions, owner/DACL builders, pipe peer authentication and test fixtures; produce a minimal-diff implementation plan and tests that do not provision accounts/services or alter host security. Any required Windows administrator action must be separately proposed for Owner approval before execution.


[KÝ: VI | CODER / BUILD OWNER]
