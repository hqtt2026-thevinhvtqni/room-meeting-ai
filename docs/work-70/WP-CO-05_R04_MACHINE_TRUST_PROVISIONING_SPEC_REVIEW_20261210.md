# WP-CO-05 R-04 — Independent Review of Machine Trust Provisioning Specification v0.2 (B2b.5J.1)

Date: 2026-12-10
Review status: REVIEW COMPLETE — CORRECTIVE REVISION REQUIRED
Scope: Documentation-only independent review of B2b.5J v0.2 against the current PR #100 source baseline, Machine Trust Policy Contract, token provenance audit, privileged runner trust design, Workspace Lease / Job Object lifecycle decisions, and Task 3 acceptance boundaries.

## 1. Reviewed baseline and evidence

- Repository: hqtt2026-thevinhvtqni/room-meeting-ai
- PR: #100 — OPEN / DRAFT / UNMERGED
- Branch: `work/wp-co05-r04-windows-broker-20261209`
- Reviewed PR head: `59272fee94658199ce0e8b700857a079ed0e5a2e`
- Specification: `docs/work-70/WP-CO-05_R04_MACHINE_TRUST_PROVISIONING_SPECIFICATION_20261210.md`
- Specification blob: `7407ed54736c1fdaa4684654467d15a4b402c3bf`
- CI workflow run: `48475612718`
  - Ubuntu job: completed SUCCESS
  - Windows job: completed SUCCESS
  - Windows runner parsed the inert privileged runner, exercised synthetic JUnit gate fixtures and fail-closed runner test, and ran the existing R-04 regression suite.
  - Ubuntu ran the existing R-04 regression suite; PowerShell-specific steps were skipped.
- CI scope is not a dedicated semantic test of this Markdown specification and is not native Windows 10 build 19045 acceptance.
- Cross-checks: Machine Trust Policy Contract B2b.5F; Token Provenance and Privileged Runner Blockers audit; Privileged Acceptance Runtime Trust design; B2b.5J journal addendum; Task 3 exclusions and the previously recorded Workspace Lease / Job Object state ordering.

## 2. Overall decision

**B2b.5J v0.2 is directionally sound but NOT accepted as PASS-DOCUMENTATION.**

The specification correctly:
- separates documentation, hosted CI and native acceptance;
- keeps the Trust Anchor and principal identities unselected;
- distinguishes token authorization checks from token provenance;
- identifies raw HANDLE / caller-supplied descriptor weaknesses;
- explains why a hash chain, monotonic counter or non-exportable key alone is insufficient;
- specifies negative Workspace, Evidence, Broker authentication and recovery tests;
- preserves UNKNOWN / IN_DOUBT and no automatic redispatch;
- explicitly excludes Task 3 as proof of Task 4 security properties.

However, two high-priority omissions prevent the requirements from being considered complete and internally consistent: the compromised-Broker threat boundary and executable Workspace Lease / Job Object lifecycle acceptance. Additional medium-priority clarifications are required for trusted time and checkpoint outage policy.

No source code or machine configuration was changed by this review.

## 3. Findings

### F-01 — Compromised Broker is discussed but omitted as an explicit adversary class

Severity: HIGH
Disposition: MUST FIX before PASS-DOCUMENTATION

Evidence:
- §3.2 lists compromised Worker, compromised W14, ordinary Windows user and compromised Local Administrator, but not compromised Broker.
- §3.3 and the Trust Anchor comparison correctly acknowledge that a compromised authorized Broker can invoke a signing operation and can sign false data.
- EV-03 tests an unauthorized Broker process, but this is not the same as a compromised process that legitimately possesses the approved Broker identity and signing authority.

Risk:
The document does not define what a compromised-but-authenticated Broker can do, which controls are expected to constrain it, or which properties are only detectable externally. This leaves a gap between the threat table and the evidence/signing requirements.

Required correction:
1. Add a distinct adversary row for compromised Broker.
2. State explicitly whether this adversary is in scope for prevention, detection, or neither.
3. Do not claim a local ACL, service SID, TPM/HSM non-exportability or process identity check can make a fully compromised authorized Broker truthful.
4. Define independently enforced signing authorization where feasible (purpose, run ID, policy epoch, event sequence, state transition and caller identity), and external witness/checkpoint behavior for detecting missing, rolled-back or inconsistent records.
5. Add negative tests for signing requests outside the allowed run/purpose/state and for an authenticated Broker attempting to sign an inconsistent or stale manifest. If the signing provider cannot enforce these semantics, record the residual risk explicitly.

Acceptance:
The adversary table, EV-03, evidence protocol and residual-risk section agree. No test claims prevention where only external detection is possible.

### F-02 — Workspace Lease and Job Object lifecycle lacks direct requirement/test IDs

Severity: HIGH
Disposition: MUST FIX before PASS-DOCUMENTATION

Evidence:
- §6.2 WS-01…WS-04 test content immutability, token rights, handle-relative open and seal-to-open race.
- §6.5 REC-02 mentions Job/process evidence after a possible dispatch.
- The existing R-04 design decision requires lease acquisition/validation before durable Core Claim/dispatch, and lease retention until the W10 Job Object and all descendants are confirmed terminated; the intended order is JOB_TERMINATED → FINAL_VERIFIED → LEASE_RELEASED.
- v0.2 does not define direct acceptance tests for these ordering and lifetime invariants.

Risk:
A correct snapshot ACL and handle walker do not prove that the lease is acquired before dispatch or retained for the complete execution lifetime. Early release can permit namespace replacement while a process or descendant still uses the workspace. A missing lease could also be detected only after a durable Core Claim unless the ordering is tested.

Required correction:
Add a dedicated Lease/Job lifecycle family, at minimum:
- LEASE-01: lease acquisition and validation precede durable Core Claim and dispatch; lease failure causes BLOCKED with zero claim/dispatch/child creation.
- LEASE-02: lease cannot be released while Job Object is active, any descendant remains, or termination is unconfirmed; test attempted early release and process-tree races.
- LEASE-03: release occurs only after Job Object termination is confirmed and final evidence verification succeeds; record the exact state transition and handle lifetime.
- LEASE-04: Broker/W14 crash or lost Job status retains an UNKNOWN/IN_DOUBT lease state; no automatic redispatch or unsafe lease reclamation.
- LEASE-05: Core Claim/Complete, W14 execution state, W10 Job Object identity and lease ID are correlated by stable execution ID and nonce.
Map these tests into the traceability matrix and specify native-only evidence versus CI state-machine coverage.

Acceptance:
The documented state ordering is explicit and testable; no release or dispatch is inferred from process PID disappearance alone.

### F-03 — Trusted time and clock rollback behavior is underspecified

Severity: MEDIUM
Disposition: SHOULD FIX before provisioning design approval

Evidence:
- The machine policy schema and trust requirements use issued-at, not-before, expiry, signer validity and revocation freshness.
- The evidence manifest records a timestamp source.
- The specification requires policy validity and fresh revocation, but does not define the trusted time source, monotonicity assumptions or behavior after wall-clock rollback/jump.

Risk:
A host clock moved backwards or forwards can make an expired policy appear valid, distort revocation freshness, or reorder recovery/evidence timestamps. A monotonic policy epoch does not automatically provide trusted wall-clock time.

Required correction:
Define the trusted time source and its assurance level; distinguish wall-clock time from monotonic elapsed time; define behavior when time is unavailable, uncertain, rolled back or outside permitted skew. Include tests for clock rollback, large forward jump, stale revocation and restart across clock changes. If no trustworthy time is provisioned, fail closed for time-dependent policy decisions.

### F-04 — External checkpoint outage / grace policy is referenced but not specified

Severity: MEDIUM
Disposition: SHOULD FIX before EV-02 acceptance

Evidence:
- §3.3 says a missing external checkpoint beyond an approved grace period makes the machine/run UNTRUSTED.
- §6.3 describes external checkpoint candidates but does not define the owner-approved maximum lag, acknowledgment semantics, idempotency, witness sequence, or whether finalization can be reported before witness acknowledgment.

Risk:
Without an explicit fail-closed default and checkpoint acknowledgment contract, different implementations may treat unavailable witness service inconsistently or report evidence finalized before an independent checkpoint exists.

Required correction:
Specify that no grace period is assumed until owner approval; define checkpoint request/acknowledgment identity, monotonic sequence, replay handling, durable acknowledgment evidence, outage behavior and the exact point at which finalization may be declared. A locally signed event without required witness acknowledgment must remain locally prepared / checkpoint-pending, not externally finalized.

### F-05 — Layer A exit criteria and review independence need a clearer acceptance record

Severity: LOW
Disposition: SHOULD FIX

Evidence:
- §1 defines Layer A exit as approved, internally consistent specification and traceability.
- §9.1 records Layer A IN PROGRESS.
- The document does not define who approves the threat model and how independent review is recorded.

Required correction:
Record owner approval for trust/provisioning decisions separately from technical review; record reviewer identity/role, reviewed commit, findings, disposition and explicit approval state. A self-authored review or CI run is not independent approval.

## 4. Cross-contract consistency checks

| Area | Review result | Notes |
|---|---|---|
| Machine Trust Policy Contract | CONSISTENT WITH GAPS | v0.2 preserves independent trust anchor, exact-byte signature, anti-rollback and opaque capability requirements. F-01/F-03/F-04 need additions. |
| Token provenance audit | CONSISTENT | v0.2 correctly states TokenUser/peer/process binding requirements and does not treat raw token HANDLEs as authority. |
| Privileged runner trust design | CONSISTENT | Runtime/evidence root and no-caller-selected interpreter requirements are preserved; runner remains inert. |
| Workspace Lease / Job Object | INCOMPLETE | The critical acquisition/claim/dispatch and termination/finalization/release ordering is not directly covered by test IDs; F-02. |
| Core Claim / IN_DOUBT semantics | MOSTLY CONSISTENT | v0.2 correctly maps UNKNOWN explicitly and forbids automatic redispatch. Add stable Lease/Job correlation under F-02. |
| Evidence finalization | CONSISTENT WITH GAPS | Point-in-time hash is not called immutable; post-write revocation and independent checkpoint are required. Checkpoint outage semantics need F-04. |
| Task 3 acceptance | CONSISTENT | Correctly limited to scoped integration; does not claim native security proof. |
| PR/CI/gates | CONSISTENT | CI success is scoped; native acceptance NOT RUN; runner inert; HTTP 503 and G1 remain closed. |

## 5. Required v0.3 correction checklist

- [ ] Add compromised Broker to the adversary model and explicitly state prevention/detection/residual boundaries.
- [ ] Add Broker signing misuse tests and define provider-enforced purpose/run/state binding or record the unpreventable residual.
- [ ] Add LEASE-01…LEASE-05 covering pre-claim acquisition, no-dispatch-on-failure, Job Object/descendant lifetime, final verification before release, crash recovery and stable correlation.
- [ ] Add Lease/Job lifecycle rows to the traceability matrix and native evidence envelope.
- [ ] Define trusted time, monotonic time, skew/rollback behavior and fail-closed rules.
- [ ] Define independent checkpoint acknowledgment, outage behavior, approved grace (default none), and checkpoint-pending versus finalized state.
- [ ] Record approval and independent-review metadata for Layer A.

## 6. Gate and non-actions

- B2b.5J.1 review: COMPLETE.
- Specification v0.2: REVIEWED / CORRECTIVE REVISION REQUIRED; not PASS-DOCUMENTATION.
- Trust Anchor: NOT SELECTED.
- Layer B: BLOCKED.
- Native Windows 10 build 19045 acceptance: NOT RUN.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.
- No source code, local PC, account, service, privilege, ACL, registry, TPM, key, root, deployment or production state changed.

Recommended next step: create a documentation-only v0.3 correcting F-01…F-04, then re-run the independent consistency review before marking Layer A complete.
