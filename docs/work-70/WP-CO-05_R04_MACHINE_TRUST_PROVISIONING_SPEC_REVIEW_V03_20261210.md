# WP-CO-05 R-04 — Independent Re-review of Machine Trust Provisioning Specification v0.3 (B2b.5J.3)

Date: 2026-12-10
Review role: Xu / coordinating technical reviewer
Document author role recorded in prior build journal: VI | CODER
Disposition: REVIEW COMPLETE — CORRECTIVE REVISION REQUIRED
Scope: Documentation-only re-review of v0.3 against the current branch readback, source primitives, Task 2/3 contracts, Workspace Lease / Job Object lifecycle, Evidence finalization and anti-truncation requirements.

## 1. Reviewed baseline

- Repository: hqtt2026-thevinhvtqni/room-meeting-ai
- PR: #100 — OPEN / DRAFT / UNMERGED (latest issue metadata readback confirms open and draft).
- Branch: `work/wp-co05-r04-windows-broker-20261209`.
- Specification path: `docs/work-70/WP-CO-05_R04_MACHINE_TRUST_PROVISIONING_SPECIFICATION_20261210.md`.
- Specification blob SHA: `d899fd648037bb84d92e4f5e3ea9ccb91522d60e`.
- Prior v0.2 review blob: `55d8622d6b797edb6f6ac3760dc89c01beef4938`.
- Source readbacks:
  - `execution_host/host.py`: `631e786da2aa6969fe501c81ec1d89736e1cfc92`
  - `execution_host/windows_workspace_acl.py`: `9dbb5e09b4ca84af6a6c0b188031989c151923b7`
  - `execution_host/windows_ancestor_walker.py`: `3d7b831b98aa008738ec00128e68aa1ae4b1b204`
  - `execution_host/windows_handle_namespace.py`: `709041480124d33b46a972ad698827c75cf5c9d9`
  - `execution_host/r04_evidence_root.py`: `afc39e0e270575624163d7f0a6135423017ce69f`
- Source inspection confirms these are primitives, not an integrated Broker/Lease/Job Object capability. The ACL module explicitly says it does not retain a lease or launch a worker; the ancestor walker requires authenticated token provenance from a separate boundary; the evidence root still exposes a raw integer HANDLE property. Generic `ExecutionHost.execute_command` uses `subprocess.Popen` and is not proof of the R-04 protected broker launch path.
- This review does not claim a dedicated CI run for v0.3. The previously reported workflow #221 ran before v0.3. No native Windows 10 build 19045 acceptance is evidenced.

## 2. Overall decision

v0.3 correctly incorporates the four prior review findings at the documentation level:
- Compromised Broker is an explicit adversary class.
- EV-04 distinguishes independently enforced signing constraints from residual risk.
- LEASE-01…LEASE-06 specify pre-claim acquisition, no dispatch without a live bound lease, Job Object lifetime, final evidence ordering, crash handling and stable correlation.
- P-10 and fail-closed trusted-time/checkpoint behavior are now described.
- Owner approval and independent-review records are required.

However, v0.3 is **NOT accepted as PASS-DOCUMENTATION**. Four additional issues require correction before Layer A can close.

## 3. New findings

### FJ-01 — Job Object escape and process-tree containment semantics are incomplete
Severity: HIGH
Disposition: MUST FIX before PASS-DOCUMENTATION.

Evidence:
- §6.3 LEASE-03 requires no release while a Job Object or descendant remains active and rejects PID-only termination assertions.
- §8 says native proof must include Job Object termination and descendant denial.
- The specification does not define the launch/assignment invariant that makes Job Object membership complete, nor explicitly prohibit breakaway behavior.

Risk:
A process can create descendants outside the intended Job Object if the launch contract or Job Object limits permit breakaway, or if the root process is allowed to run before assignment is complete. In that case, Job Object active-process/termination evidence may not cover the entire execution tree. “All descendants” is not established merely by observing that the tracked Job Object is empty unless the creation and escape rules are specified and verified.

Required correction:
1. Define a suspended-create → assign-to-exact-Job → verify-membership → resume sequence; no worker instruction may execute before successful assignment.
2. Specify the approved Job Object limit flags, including KILL_ON_JOB_CLOSE and explicit prohibition of BREAKAWAY_OK / SILENT_BREAKAWAY unless an independently justified exception is approved.
3. Define nested Job Object policy and Windows 10 build 19045 compatibility behavior.
4. Require child-process creation to inherit the intended Job Object membership; test attempted breakaway and nested-job edge cases.
5. Require release only after authoritative Job Object accounting/termination and independent confirmation that no permitted escape path exists. Record Job handle identity, root process creation identity and membership evidence.
6. Add LEASE-07 or explicit subtests to LEASE-03 with native-only evidence.

Acceptance:
Every execution process is proven to enter the intended Job Object before running; breakaway attempts fail or are contained; release is impossible while any in-scope process remains. A source-level flag assertion is not native acceptance.

### FJ-02 — Lease release, external checkpoint acknowledgment and Core Complete ordering are ambiguous
Severity: HIGH
Disposition: MUST FIX before PASS-DOCUMENTATION.

Evidence:
- §6.3 sequence places FINAL_EVIDENCE_VERIFIED → WORKSPACE_LEASE_RELEASED → CORE_COMPLETE_RECONCILED.
- §6.4 states an execution requiring external checkpointing remains CHECKPOINT_PENDING until a witness acknowledgment is verified.
- LEASE-04 says release follows final evidence verification but does not define whether this means local verification or witness-acknowledged finalization.
- The specification does not say whether the workspace lease is retained during a witness outage or after a Core Complete reconciliation failure.

Risk:
Two implementations could behave differently: one may hold a workspace lease indefinitely during witness outage; another may release after local evidence verification while the run remains CHECKPOINT_PENDING. Also, releasing before Core Complete reconciliation may leave a durable execution whose Core state is incomplete, without a clear recovery rule. This is not necessarily unsafe if the Snapshot is no longer needed, but the invariant must be explicit and testable.

Required correction:
1. Split evidence states into at least LOCAL_EVIDENCE_VERIFIED, CHECKPOINT_PENDING, EXTERNALLY_CHECKPOINTED and FINAL_EVIDENCE_ACCEPTED.
2. Define whether the lease protects only live workspace/process use or also evidence/Core reconciliation. If it protects only execution use, permit release after Job termination plus local evidence verification while keeping evidence/run status CHECKPOINT_PENDING; do not call that final acceptance.
3. Define the exact Core Complete ordering and recovery if Core Complete fails after lease release. Preserve UNKNOWN/IN_DOUBT and prohibit redispatch.
4. Add tests for witness outage before/after local finalization, Core Complete timeout after lease release, and restart/reconciliation at each boundary.
5. State which durable evidence remains pinned/available after the workspace lease is released.

Acceptance:
One unambiguous state diagram and test matrix covers witness ACK, lease release and Core Complete failure. No state is simultaneously described as externally finalized and checkpoint-pending.

### FJ-03 — External checkpoint is described as detecting dishonest records without a mandatory semantic verifier
Severity: HIGH
Disposition: MUST FIX before PASS-DOCUMENTATION.

Evidence:
- §3.2 correctly says a compromised authorized Broker cannot be assumed truthful.
- §6.4 correctly says a hash chain/signature does not prove event truth.
- The same section then says external checkpoints enable detection of “dishonest, missing, reordered or rolled-back records,” but the minimum checkpoint fields are primarily sequence/head hash/epoch/run identifiers.
- No mandatory independent verifier is specified to compare signed claims against independently sourced Core Claim, W10 Job Object, process termination or destination-side facts.

Risk:
A compromised Broker can fabricate a semantically false event, sign it through an authorized signing interface, and submit that false chain head for external checkpointing. A witness that only stores and acknowledges the hash/sequence can preserve the lie; it can detect later truncation/rollback but cannot determine the event was false.

Required correction:
1. Narrow the claim: a hash-only witness detects later head mismatch/truncation/rollback, not semantic dishonesty at checkpoint time.
2. If semantic detection is required, specify an independent verifier that obtains authenticated facts from separate authorities (e.g. Core Claim/Complete records and W10 Job Object/process evidence) and validates legal state transitions before acknowledging.
3. Define which witness checks are cryptographic consistency checks versus semantic corroboration.
4. Add a negative test where a compromised Broker submits a correctly signed but semantically false completion/termination event; hash-only witness must be classified as NOT DETECTED, while a semantic verifier must reject it if independent facts contradict it.
5. Record the residual risk if no independent semantic verifier is provisioned.

Acceptance:
No document statement implies that a remote hash checkpoint proves the truth of the Broker's assertions. Detection claims are mapped to the actual independent evidence available.

### FJ-04 — Lease capability ownership and handle lifecycle are not specified sufficiently
Severity: MEDIUM
Disposition: SHOULD FIX before Layer A approval.

Evidence:
- §6.3 says only trusted Broker/Host may release the lease.
- §6.2 requires W10 to consume an opaque lease/handle capability.
- The source evidence-root bridge still exposes a raw integer HANDLE property; existing source primitives do not authenticate capability ownership or prevent caller transfer/duplication.
- No lifecycle contract specifies which process owns the lease handle, whether it is inheritable/duplicable, and how process exit/handle duplication affects release.

Risk:
An authorization statement alone does not define kernel-handle ownership. An inherited or duplicated handle may outlive the intended Broker, or a caller may close/transfer a capability unexpectedly. This can undermine both lease retention and release authority.

Required correction:
Define a process-local opaque lease capability with non-inheritable handle policy, explicit duplication prohibition/authorization, owner process creation identity, close semantics, broker crash behavior and a test for unauthorized close/duplicate/transfer. Keep raw HANDLE values out of public W14/W10 request surfaces.

Acceptance:
Only the authenticated Broker owns the release authority; W14/Worker cannot close, duplicate or transfer the lease; Broker crash leaves a reconciliable fail-closed state.

## 4. Cross-contract consistency

| Area | Result | Finding |
|---|---|---|
| Prior F-01…F-04 corrections | DOCUMENTED | v0.3 now covers the omissions from v0.2; semantic checkpoint limits still need FJ-03 |
| Workspace Lease / Core Claim | INCOMPLETE | Release, witness acknowledgment and Core Complete boundary ambiguous; FJ-02 |
| Job Object / process creation | INCOMPLETE | No complete no-breakaway/suspended-assignment contract; FJ-01 |
| Evidence / independent witness | INCOMPLETE | Hash checkpoint does not establish semantic truth; FJ-03 |
| Opaque capability / handle ownership | INCOMPLETE | Handle transfer/duplication/close authority unresolved; FJ-04 |
| Source implementation | NOT INTEGRATED | Existing modules remain low-level primitives; no integrated authenticated Broker lease/Job/evidence capability |
| Task 3 | CONSISTENTLY BOUNDED | Still scoped integration only, not native R-04 security acceptance |
| Gates | PRESERVED | Layer B BLOCKED; native acceptance NOT RUN; runner inert; HTTP 503 and G1 closed |

## 5. Required corrective revision checklist

- [ ] FJ-01: Specify suspended launch, Job assignment before resume, breakaway prohibition, nested-job policy and native escape tests.
- [ ] FJ-02: Define local evidence vs witness checkpoint vs final acceptance; resolve lease release and Core Complete ordering/recovery.
- [ ] FJ-03: Narrow hash-witness detection claims; specify independent semantic corroboration or explicitly retain residual risk.
- [ ] FJ-04: Define lease capability owner, handle inheritance/duplication/transfer/close and crash semantics.
- [ ] Update traceability and state diagrams; add test IDs and evidence requirements.
- [ ] Keep Layer A IN PROGRESS until a corrected revision is independently re-reviewed and owner approval is recorded.

## 6. Gate and non-actions

- B2b.5J.3 review: COMPLETE.
- Specification v0.3: REVIEWED / CORRECTIVE REVISION REQUIRED; NOT PASS-DOCUMENTATION.
- Trust Anchor: NOT SELECTED.
- Layer B: BLOCKED.
- Native Windows 10 build 19045 acceptance: NOT RUN.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED at issue metadata readback.
- No source code, local PC, account, service, privilege, ACL, registry, TPM, key, root, deployment or production state changed.

Recommended next step: documentation-only v0.4 addressing FJ-01…FJ-04, followed by a fresh independent consistency review. Do not start Trust Anchor implementation until owner-controlled P-01…P-10 decisions are approved.
