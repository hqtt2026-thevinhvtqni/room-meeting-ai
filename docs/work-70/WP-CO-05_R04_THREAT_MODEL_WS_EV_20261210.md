# WP-CO-05 R-04 — Threat Model for Workspace and Evidence (WS/EV)

Date: 2026-12-10
Task: 4
Version: 0.1 — Threat model baseline; implementation identities unverified
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`
Status: THREAT MODEL DRAFT RECORDED / WINDOWS IDENTITY ASSUMPTIONS BLOCKED

## 1. Purpose

This threat model defines the adversaries and security claims that Workspace (WS), Snapshot (SNAP), and Evidence (EV) requirements must satisfy. It is a security-boundary definition, not proof that the current implementation enforces these controls.

The model distinguishes:
- prevention: an adversary cannot perform the prohibited operation under the defined trust boundary;
- detection: an event may be identified after it occurs, subject to an independent trust anchor;
- availability: denial of service (DoS) is not prevented by this model;
- evidence integrity: evidence can be protected against unauthorized alteration, but cannot prove that a compromised Worker produced a truthful or correct execution result.

## 2. System roles and trust assumptions

| Component | Intended role | Current identity evidence |
|---|---|---|
| Core / W37 | Authoritative Work Grant, policy and execution authorization | Core candidate exists on a separate open PR; R-04 integration not proven |
| Broker | Separate Windows trust boundary; owns protected namespace, handles, lease, Job Object and evidence finalization | Broker implementation not present; service identity not approved |
| W14 | Orchestrator; requests Broker operations and verifies receipts | Runtime service identity and authenticated IPC not proven |
| W10 / Worker | Restricted execution client | Exact runtime account/token and native containment not proven |
| Ordinary Windows user | Non-privileged local user outside the protected execution boundary | Actual inherited parent ACLs not natively tested |
| Local Administrator | Host-level administrator; outside the prevention boundary | Explicitly not treated as a contained adversary |

No component identity is inferred from a design label. In particular, LocalSystem appearing in source guards or test fixtures does not establish the approved production identity for Broker, W14, or Worker.

## 3. Threat model

### 3.1 Worker compromised

**Attacker capability**
- Execute arbitrary code under the Worker process token.
- Read and write only the execution/output area intentionally granted to that Worker, subject to the actual Windows token, ACL and handle set.

**Required prevention**
- Worker cannot modify the sealed Snapshot or its namespace.
- Worker cannot change owner, DACL/ACL, reparse-point topology, parent/ancestor directory, or substitute the pinned Workspace root.
- Worker cannot write, rename, replace, truncate, or delete Broker-owned Evidence files or the Evidence root.
- Worker cannot obtain or duplicate Broker-only handles, signing keys, journal write authority, or lease-management capability.
- Worker descendants inherit the same or stricter containment and remain within the assigned Job Object.

**Explicit limitation**
- A compromised Worker can corrupt, omit, or falsify its own execution outputs before they are sealed. The system cannot prove semantic truth of code execution merely by hashing the resulting bytes.
- The security claim is limited to preventing unauthorized post-seal evidence alteration and detecting integrity violations; it does not certify that the Worker behaved honestly while executing.

**Required evidence**
- Native token and effective-access checks for Worker identity against Snapshot, Workspace ancestors, Evidence root and Evidence files.
- Handle-relative/reparse-safe namespace tests.
- Job Object descendant containment and breakaway-denial tests.
- Post-seal mutation attempts by Worker and descendants, with retained OS error/result evidence.

### 3.2 W14 compromised

**Attacker capability**
- Control orchestration requests and responses, invoke the Broker IPC surface, and access or influence Workspace content before the Broker seals it, within W14's actual token and granted filesystem access.

**Required prevention**
- W14 cannot mint or self-approve a Core Grant, Machine enrollment, policy epoch, lease generation, or Broker capability.
- Broker independently authenticates the W14 pipe client from the OS token and process identity; caller-supplied SID/PID/path/boolean fields are not authority.
- W14 cannot alter Snapshot, sealed Workspace, Evidence root, signing key, or Broker-owned journal after seal.
- W14 cannot sign or rewrite Broker evidence, nor cause a receipt to be accepted without independent verification.
- W14 cannot dispatch a request classified as `UNKNOWN`, retry an uncertain side effect, or create a replacement lease to bypass reconciliation.
- Broker independently enforces operation-specific Core Grant, machine, policy, lease and lifecycle checks before side effects.

**Explicit limitation**
- A compromised W14 can deny service, delay requests, withhold responses, or submit malicious pre-seal input within the authority that Core and Broker deliberately grant. DoS is not prevented.
- Broker must treat lost responses as uncertain and reconcile; it must not infer that an operation did not occur.

**Required evidence**
- Negative tests proving W14 cannot self-authorize, self-select generation, mutate sealed paths, or invoke worker dispatch on UNKNOWN.
- Authenticated Named Pipe client identity from OS APIs, not request payload.
- Broker-side Core Grant validation and durable idempotency/reconciliation tests.
- Evidence signing and journal ownership tests showing W14 has no write authority.

### 3.3 Ordinary Windows user compromised

**Attacker capability**
- Execute code as a non-administrative interactive user and access resources granted by effective Windows ACLs, inherited permissions, share permissions, and any exposed handles.

**Required prevention**
- Ordinary users cannot read or write protected Workspace, Snapshot, Evidence root/files, Broker journal, or signing-key material.
- Ordinary users cannot create, rename, delete, replace or reparse protected ancestors or their children.
- No inherited ACE from a parent directory may grant write/modify/delete/ownership/DACL rights that bypass the leaf DACL.
- No broad group ACE (for example, Users, Authenticated Users, or Everyone) may silently grant access beyond the explicit policy.

**Explicit limitation**
- This claim cannot be established from a leaf DACL alone. Effective access depends on every ancestor, owner, inheritance flags, token groups/privileges, share permissions, and open handles.
- Until tested on the target Windows 10 build, the claim remains an unverified requirement, not a PASS.

**Required evidence**
- Native Windows 10 build 19045 AccessCheck/effective-token tests for the ordinary-user token.
- Parent-to-leaf ancestor walk and inherited ACE inspection.
- Positive and negative create/read/write/rename/delete/replace/reparse tests against every protected path.
- Evidence showing the actual token SID, group SIDs, privileges, owner, DACL, inheritance/protection flags, and operation result.

### 3.4 Local Administrator compromised

**Attacker capability**
- Exercise host-level administrative control, stop or replace services, inspect process memory, alter local files and ACLs, and replace software or locally stored keys unless separately hardware-protected.

**Security position**
- Local Administrator is outside the prevention boundary. The design does not claim to stop a determined local administrator from modifying the host or reading process memory.
- The design may claim post-event detection only when integrity measurements are anchored outside the administrator's unilateral control.

**Required detection**
- Broker evidence signatures must validate against a trust anchor that the local administrator cannot silently replace.
- Sequence counters, lease generations and event-chain heads must be anchored in an independent system or hardware-backed monotonic mechanism; a counter stored only on the same writable disk is rollbackable.
- Truncation, rollback, signature mismatch, signer/key change, missing sequence, and unexpected service binary/configuration changes must be detectable by an independent verifier.
- Key rotation/revocation and machine re-enrollment must produce externally verifiable audit records.

**Explicit limitation**
- If the signing key, public-key pin, counter and event log are all stored only on the same machine under administrator control, a sufficiently privileged attacker may replace or roll back all of them. In that configuration, post-event detection is NOT guaranteed.
- TPM/HSM or remote append-only anchoring is a design option to evaluate, not an existing implementation claim.

**Required evidence**
- Demonstrated key custody and trust-anchor provisioning.
- Independent verification after simulated local log truncation, counter rollback, key replacement and service-binary substitution.
- Proof that the verifier's expected key/counter cannot be rewritten by the same Local Administrator.

## 4. Runtime identity and privilege status — BLOCKED

The actual execution identities for all three components are not finalized or verified:

| Component | Account / service identity | Status | Consequence |
|---|---|---|---|
| Broker | Unknown: service account / virtual account / LocalSystem / other | BLOCKED — no Broker implementation or approved service identity | Cannot establish its effective privileges, token groups, service SID, logon type, or ACL owner |
| W14 | Unknown: service account / virtual account / LocalSystem / interactive user | BLOCKED — service identity and authenticated IPC not approved/proven | Cannot establish which client SID the Broker must authenticate or which rights W14 actually has |
| Worker | Unknown: dedicated restricted account / virtual account / restricted token derived from service / other | BLOCKED — runtime token provisioning and native acceptance not proven | Cannot establish effective access, privilege removal, logon SID, integrity level, or descendant identity |

Historical design artifacts mention LocalSystem as a source guard/test-fixture precondition and LocalService with a unique service SID as a candidate. Neither is an approved production identity. The Worker must not be assumed to run as the interactive user or as the same identity as W14.

**Decision:** keep all three identities `UNDECIDED / UNVERIFIED`. Do not choose an identity merely to make the threat model appear complete. Identity selection requires a separate least-privilege design decision followed by native verification on Windows 10 build 19045.

## 5. WS/EV requirements derived from this model

| ID | Requirement | Primary adversary | Verification gate |
|---|---|---|---|
| WS-01 | Broker owns and pins Snapshot root/ancestor handles; no path substitution or reparse traversal | Worker, W14, ordinary user | Native handle-relative namespace tests |
| WS-02 | Worker receives write access only to its designated output area; no Snapshot/ancestor mutation | Worker | Effective-token AccessCheck + mutation tests |
| WS-03 | W14 has request-only IPC authority; no raw HANDLE, journal-write, seal, or signing capability | W14 | Named Pipe peer-auth and capability-negative tests |
| WS-04 | Every request is checked against Core Grant, machine enrollment, policy epoch and lease generation by Broker | W14 | Core/Broker integration tests; fail closed on mismatch |
| EV-01 | Evidence root and ancestors are protected against Worker, W14 and ordinary-user read/write/replace | Worker, W14, ordinary user | Native effective-access and ancestor ACL tests |
| EV-02 | Evidence finalization hashes and identifies the file through the same pinned HANDLE; no path reopen | Worker, W14 | Handle-based finalization tests |
| EV-03 | Only Broker-owned signer can issue final evidence attestation; W14/Worker cannot sign or rewrite | W14, Worker | Key custody and signer-access tests |
| EV-04 | Receipt/lease event sequence is durable, replay-safe and reconciled; UNKNOWN never redispatches | W14, Worker | Journal corruption, replay and lost-response tests |
| EV-05 | Local Administrator tampering is detectable only through an independent trust anchor/counter | Local Administrator | Independent verifier / tamper simulation |

## 6. Acceptance rule

A source-level test or hosted CI result is not proof of Windows token, service identity, inherited ACL, Job Object, or LocalSystem behavior. The following must remain separate:
- source and pure-contract CI;
- Windows-hosted CI and script parsing;
- native Windows 10 build 19045 acceptance under each actual identity;
- independent evidence verification.

No PASS may be declared for a WS/EV requirement until its stated adversary, actual OS identity, operation, expected denial/allow result, and retained evidence are all explicit.

## 7. Current disposition

- Threat-model baseline: RECORDED.
- Worker/W14/ordinary-user prevention claims: REQUIRE NATIVE IDENTITY-BOUND VERIFICATION.
- Local Administrator: OUTSIDE PREVENTION BOUNDARY; DETECTION CONDITIONAL ON INDEPENDENT ANCHOR.
- Broker identity: BLOCKED / UNVERIFIED.
- W14 identity: BLOCKED / UNVERIFIED.
- Worker identity: BLOCKED / UNVERIFIED.
- ACL inheritance: NOT PROVEN.
- WS/EV implementation acceptance: NOT AUTHORIZED / NOT PASS.
- W14 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No account, service, ACL, privilege, key, or process was changed. No native Windows acceptance was run.

[KÝ: XU | COORDINATOR]
