# WP-CO-05 R-04 — Trust Bootstrap Implementation Feasibility Audit (B2b.5K)

Date: 2026-12-10  
Status: FEASIBILITY AUDIT COMPLETE / TRUST BOOTSTRAP NOT IMPLEMENTED  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`  
Reviewed baseline: PR head `6a5d3752a65bf4b19e09de60686d84467d055d92`; Machine Trust Provisioning Specification v0.5 blob `2aebfb83fd9ca9099a67942c69eb67d0c9a6556c`  
Target: Windows 10 Pro build 19045

> Governing rule: a policy that parses is not trusted; a signature that verifies is not proof of truthful execution; a local clock is not a trust anchor.

## 1. Executive decision

**Do not start production trust-bootstrap implementation or enable any privileged runner.** The existing schema validator, runtime manifest verifier, Windows handle primitives and evidence writer are useful components, but there is no independently provisioned trust anchor, authenticated machine binding, protected anti-rollback state, trusted-time provider, revocation authority, authenticated role-token provenance or opaque Broker capability.

The feasibility review finds that a safe implementation is technically possible only as a staged provider architecture. The first executable slice must be deliberately non-authoritative: interface contracts, deterministic fake-provider tests, parser/serialization tests and fail-closed state-machine tests. A real machine bootstrap provider must wait for owner decisions and independent provisioning of P-01…P-10.

No trust technology or production algorithm is selected by this audit. TPM, DPAPI Machine Scope and external/HSM options remain candidates with materially different guarantees.

## 2. Scope and evidence reviewed

Reviewed at PR #100 branch head:
- `WP-CO-05_R04_MACHINE_TRUST_PROVISIONING_SPECIFICATION_20261210.md` (v0.5).
- `WP-CO-05_R04_MACHINE_TRUST_POLICY_CONTRACT_20261210.md`.
- `WP-CO-05_R04_PRIVILEGED_ACCEPTANCE_RUNTIME_TRUST_DESIGN_20261210.md`.
- `WP-CO-05_R04_TRUST_BOOTSTRAP_READINESS_AUDIT_20261210.md`.
- Existing strict schema validator, runtime manifest verifier, ancestor walker, ACL/namespace primitives, evidence root/writer and inert acceptance runner, as recorded in B2b.5I.

This is a source/design feasibility audit. It does not claim native Windows API behavior was exercised.

## 3. P-01…P-10 dependency and evidence map

| Input | Classification | Required dependency / alternatives | Minimum proof before dependent Layer B use |
|---|---|---|---|
| P-01 independent trust anchor and custody | Mandatory root input | TPM-backed key, managed external/HSM signer, or separately provisioned public-key pin with protected update authority. DPAPI alone is not an equivalent independent signer boundary. | Enrollment record; anchor identity; custody/provisioning authority; unauthorized replacement/re-enrollment rejection; recovery and compromise procedure. |
| P-02 cryptographic profile | Mandatory | Exact signature algorithm, key type/size/curve, encoding, envelope, domain separation, key IDs, rotation and revocation semantics. Must match the selected Windows/provider implementation. | Published known-answer vectors; valid/invalid/tampered vectors; cross-implementation verification; malformed encoding and downgrade rejection; rotation/revocation vectors. |
| P-03 machine binding + anti-rollback | Mandatory for policy and evidence rollback claims | Authenticated machine enrollment identity plus protected monotonic epoch/counter or independently retained remote checkpoint. A local file/registry value alone is not an adequate rollback anchor against disk restore/admin. | Lower/equal/stale epoch rejected; disk/image restore test; counter loss/TPM clear/re-enrollment handling; external checkpoint mismatch detected. |
| P-04 role principals | Mandatory | Explicit Broker/W14/Worker identities and exact role SIDs; separate service SID or other owner-approved principal model. | OS-derived TokenUser/group/restricting SID/integrity/privilege/session capture matches approved role profile; wrong-role token rejected. |
| P-05 Broker identity and token lifecycle | Mandatory | Authenticated service/process identity, token minting boundary, handle ownership and IPC peer binding. Candidate service identities remain unapproved. | Process creation identity + token + pipe peer bound; no caller-supplied SID/PID/token accepted as authority; transfer/inheritance/duplication tests. |
| P-06 runtime bundle | Mandatory before trusted launch | Fixed protected root, volume/file identities, dependency closure, signed inventory and handle-pinned files through process lifetime. | Exact runtime inventory; replacement/rename/reparse race rejection; interpreter and dependencies match signed inventory; child process uses verified objects. |
| P-07 evidence root | Mandatory before evidence acceptance | Authenticated root capability, expected volume/file IDs, exact owner/DACL/ACE profile and effective rights. | Handle-based identity and ACL readback; W14/Worker negative rights; Broker positive rights; target-build native tests. |
| P-08 evidence sealing/recovery | Mandatory before durable evidence claims | Writer-right revocation/ownership transition, read-only independent reopen, signed run manifest, chain/checkpoint and recovery semantics. | No writable/reopen handle remains; post-finalization mutation denied; signed manifest verified; tail truncation/rollback detected; crash recovery reconciled. |
| P-09 Win10 native acceptance host | Mandatory for Layer C, not a substitute for P-01…P-08 | Isolated Windows 10 build 19045 with separately authorized test identity and disposable fixtures. | Reproducible native evidence with actual tokens, handles, ACLs, Job Object and adversarial outcomes. |
| P-10 trusted time | Mandatory only for every time-dependent decision; mandatory before those decisions are enabled | Authenticated time authority, freshness challenge, skew/uncertainty bound, monotonic-time semantics and outage policy. Could be supplied by an approved remote authority or enterprise time hierarchy only after its authentication properties are verified. | Replay/stale response rejected; clock rollback/forward-jump and reboot tests; freshness and uncertainty recorded; unavailable source fails closed. |

### 3.1 Mandatory vs alternative inputs

- P-01, P-02, P-03, P-04 and P-05 are foundational; they are not optional implementation conveniences.
- P-06 and P-07 are separate protected-resource provisioning domains. Neither can be inferred from a valid machine policy.
- P-08 is required before calling output immutable/finalized evidence or accepting completion based on that evidence.
- P-09 is the target-native acceptance prerequisite (Layer C); it is not required to write portable parser tests.
- P-10 is conditional by function, not globally bypassable: policy expiry, signer validity, revocation freshness, time-based recovery and checkpoint freshness MUST remain disabled/fail-closed until P-10 is approved and available.
- TPM, DPAPI and HSM are alternatives for particular key/protected-state functions, not interchangeable complete solutions. A hybrid may be needed (for example, local hardware-backed key plus remote witness).

No P-value is selected or fabricated here.

## 4. Windows 10 build 19045 trust-anchor feasibility

### A. TPM-backed key / protected NV state — candidate

Potential use:
- Store a private signing key as non-exportable where the exact TPM/provider/key attributes support it.
- Use TPM-protected NV state only if the selected TPM/provider exposes a suitable monotonic property with understood authorization, endurance, reset and recovery semantics.

Advantages:
- Can reduce private-key extraction risk.
- Can bind key use to machine hardware/provider properties.
- May provide a local protected-state component.

Limitations:
- TPM presence does not prove a key is non-exportable or that the intended provider is active.
- A compromised authorized Broker may still invoke a signing operation and ask it to sign a false event.
- A TPM key alone does not preserve missing event contents or detect every form of log truncation.
- TPM clear, motherboard replacement, firmware/provider change and device failure require an externally authorized re-enrollment/recovery path.
- TPM NV counter availability, authorization policy, rollback semantics and recovery must be verified on the actual target hardware and Windows provider.

Disposition: viable candidate only. Do not inspect, provision, clear, create or modify TPM objects during this task.

### B. DPAPI Machine Scope — candidate for protected local secret material, not sole trust anchor

Potential use:
- Protect a locally stored secret/blob at machine scope where machine lifecycle and ACL controls are defined.

Limitations:
- Machine-scope protection is not a per-service identity boundary and must not be described as hardware non-exportability.
- It does not independently authenticate a policy signer if the protected blob, verifier and accepted identity can all be replaced by an attacker with sufficient machine control.
- It does not provide a monotonic counter or rollback-resistant append-only log.
- Backup, restore, reinstall, machine migration and service identity behavior require explicit tests.

Disposition: may be evaluated as a local secret-protection component only. It cannot, by itself, satisfy P-01 + P-03 or replace an external witness. Do not call DPAPI or create protected blobs during this task.

### C. External signer / HSM — candidate for independently administered authority

Potential use:
- Keep signing key material outside the host and enforce key lifecycle/custody centrally.
- Potentially provide audit, quorum, revocation, versioning and protected state depending on product/provider.

Limitations:
- HSM capabilities vary. Do not assume it supports monotonic counters, semantic policy enforcement, run-bound signing or caller authorization without provider evidence.
- If the HSM authenticates only the Broker client and signs arbitrary supplied bytes, compromised Broker code can still obtain signatures for false assertions.
- Network outage, latency, provider availability, key backup/HA, administrator separation and disaster recovery become explicit dependencies.
- A remote signer is not automatically a semantic witness. It must independently verify the facts it claims to corroborate.

Disposition: strongest separation candidate for independent custody, but not selected. Require provider-specific API and policy proof before relying on advanced enforcement claims.

### 4.1 Comparison conclusion

| Requirement | TPM | DPAPI Machine Scope | External/HSM |
|---|---|---|---|
| Private-key non-exportability | Possible, provider/key attributes must prove it | Not equivalent to hardware non-exportability | Usually possible with suitable key policy; verify provider |
| Per-service authorization | Not automatic | Not supplied by machine scope | Depends on client authentication and HSM policy |
| Local anti-rollback | Possible only with suitable protected NV/state mechanism | No | Provider-specific; otherwise remote witness |
| Survives disk-image rollback | Not by key alone; counter/checkpoint needed | No independent protection | External retained state can detect |
| Detects false Broker assertions | No, not without independent semantic verifier | No | Only if witness independently corroborates facts |
| Offline availability | Local operations may be possible, subject to provider | Usually local | Depends on cached policy; freshness-sensitive functions should fail closed |

## 5. Cryptographic envelope and known-answer test requirements

No production algorithm, key, certificate, thumbprint or signer is selected.

Before implementation, P-02 must specify:
1. A vetted asymmetric signature scheme supported by the chosen Windows/provider stack on build 19045.
2. Exact key type and parameters; no algorithm negotiation from untrusted policy input.
3. One unambiguous signature encoding and envelope version; reject alternate encodings, duplicate fields, trailing bytes and downgrade attempts.
4. Domain separation: machine-policy signatures, runtime-manifest signatures, run-manifest signatures and recovery-decision signatures must not be interchangeable.
5. Signed bytes are exact raw bytes. Verify signature before trusting parsed policy fields; define canonical serialization only where a separate canonical object is signed.
6. Key ID, signer identity, policy epoch, machine enrollment identity, validity window and purpose are bound into the authenticated envelope or its protected context.
7. Rotation overlap, retirement, revocation, emergency disable and unknown-key behavior are explicit.
8. Constant-time/side-channel and error-oracle requirements follow the selected vetted provider/library.

Minimum known-answer test (KAT) set:
- Known valid message/signature accepted by at least two independent implementations.
- One-bit mutation in message, signature, key ID, purpose, epoch and machine binding rejected.
- Wrong key, wrong algorithm, wrong envelope version and downgraded algorithm rejected.
- Malformed/truncated/oversized signature and invalid encoding rejected.
- Duplicate JSON keys and invalid UTF-8 rejected before policy use.
- Signature over parsed/re-serialized JSON rejected when it differs from the exact signed bytes.
- Rotation: old key accepted only within approved overlap; retired/revoked key rejected after effective time/epoch.
- Policy/runtime/run/recovery domain substitution rejected.
- Test vectors published with exact input bytes, public key, signature, expected result, provider/version and vector digest.

Hosted tests can prove deterministic parser and vector behavior. They cannot prove private-key non-exportability, Windows provider security, caller authorization or TPM/HSM policy.

## 6. P-03 anti-rollback and P-10 trusted-time relationship

Treat these as independent axes:

- **P-03 answers:** “Is this machine/policy/evidence state at least as new as the last trusted state?”
- **P-10 answers:** “Is the time information sufficiently authentic, fresh and bounded to evaluate time windows and revocation?”

A signed policy with epoch 12 is still rollbackable if the machine accepts epoch 8 after disk restore. A monotonic counter does not tell the verifier whether a certificate has expired or revocation data is fresh. A trusted clock does not prove a local policy epoch has not been rolled back.

Required ordering:
1. Authenticate machine enrollment and trust-anchor identity.
2. Obtain trusted time/freshness under P-10 before evaluating time-dependent validity or revocation.
3. Read protected anti-rollback state under P-03.
4. Verify exact policy bytes/signature and machine binding.
5. Reject epoch below protected floor; reject stale/replayed revocation status.
6. Atomically advance protected epoch/checkpoint only after all validation and policy acceptance predicates pass; define crash semantics so a partial update cannot silently accept older policy.
7. Retain remote checkpoint where local rollback/admin threat is in scope.

Offline behavior:
- No grace period is assumed.
- If P-10 unavailable, time-dependent policy, signer validity, revocation freshness and witness-freshness decisions are BLOCKED.
- If P-03 unavailable, cannot establish freshness/anti-rollback; policy acceptance and evidence finalization remain BLOCKED.
- Do not substitute wall-clock time, a caller-provided timestamp, a JSON epoch field, file modification time or a cached revocation response without an approved freshness bound.
- Monotonic performance counters can order events within a boot but are not automatically persistent or comparable across reboot.
- Large forward jumps must not silently expire all policy or force re-enrollment; quarantine pending trusted-time reconciliation.
- Reboot with changed wall clock must not reset the trusted epoch or permit stale signer/revocation state.

P-03 and P-10 outage, restore and reboot tests are required separately and in combination.

## 7. Minimum trust-bootstrap provider contract and order

The production design must not accept caller-provided callbacks, signer allowlists, key paths, machine IDs, token handles or “trusted time” values as root authority.

Proposed conceptual provider order (names are not implemented APIs):

1. **MachineEnrollmentProvider** — obtains authenticated enrollment identity and bootstrap policy locator from an independently provisioned machine context.
2. **ProtectedBootstrapRootProvider** — opens the fixed bootstrap root from a trusted volume root; returns an opaque pinned-root capability after no-follow ancestor and identity checks.
3. **PinnedPolicyReader** — reads exact raw bytes through a handle-relative no-follow path; enforces size bounds and stable file identity.
4. **TrustAnchorProvider** — obtains the pinned/managed public verification key and anchor identity from independent provisioning, not from the policy being verified.
5. **SignatureVerifier** — verifies exact raw bytes using a fixed approved algorithm/profile and KAT-backed implementation.
6. **TrustedTimeProvider** — supplies authenticated nonce-bound time, source identity, freshness, uncertainty and monotonic observations; no untrusted wall-clock fallback.
7. **ProtectedStateProvider** — reads and atomically advances machine-bound policy epoch/checkpoint; exposes restore, unavailable and corruption states distinctly.
8. **RevocationProvider** — returns authenticated signer status with issuance/next-update/freshness and explicit unavailable/stale states.
9. **OsIdentityProvider** — derives process/token/IPC peer facts from OS handles and validates TokenUser, groups, restricting SIDs, integrity, privileges, session and process creation identity against P-04/P-05.
10. **PinnedResourceVerifier** — validates runtime, workspace and evidence roots against policy-bound volume/file IDs, exact DACL profiles and authenticated role tokens.
11. **CapabilityIssuer** — only after all prior predicates pass, creates an opaque, process-local, non-transferable `VerifiedMachinePolicy` capability bound to Broker process creation identity, policy epoch, machine enrollment and expiry/freshness state.

Any missing, ambiguous, stale, substituted or unavailable provider result must yield a typed BLOCKED/UNTRUSTED result and no capability. Provider errors must not fall back to caller-supplied values. Capability expiry/revocation and Broker restart must invalidate or revalidate the capability; a Python dataclass or public constructor is not a security boundary.

## 8. Token provenance and IPC peer authentication

Before AccessCheck or lease acquisition:
- Broker obtains the named-pipe client PID using the OS API, opens the process, and binds process creation identity to the pipe session; PID alone is reusable and insufficient.
- Query the actual process primary token and relevant impersonation token. Compare OS-derived TokenUser SID with policy-bound role SID.
- Validate enabled/deny-only group attributes, restricting SIDs, integrity level, enabled privileges, session ID, logon SID and service SID attributes against the exact role profile.
- Bind executable image identity/hash and process creation time where policy requires it; do not accept caller-asserted image paths or SIDs.
- Use a nonce/challenge and Grant/Execution ID/policy epoch binding to prevent stale pipe/session replay.
- Create worker token only inside the authenticated Broker boundary; enforce non-inheritable handles by default and an explicit child handle allowlist.
- Ensure W14 and Worker cannot mint tokens, obtain signing authority, transfer/close lease capabilities or mutate protected namespace/evidence.
- Keep interactive desktop access separate from the privileged Broker service. If needed, use a separately authenticated per-user agent; do not move Broker authority into the interactive session.

A successful AccessCheck proves only what the supplied token could access. It does not authenticate the role represented by that token.

## 9. Smallest safe first implementation slice

**Recommended first slice: B2b.5K-S1 — non-authoritative contract and test harness only.**

Allowed:
- Define typed provider result/state contracts and exact error taxonomy.
- Define fixed policy-envelope parsing and KAT fixture format using synthetic test keys only.
- Add deterministic tests for provider ordering, duplicate/malformed inputs, stale/revoked responses, lower epoch, machine mismatch, time rollback/uncertainty and missing-provider fail-closed behavior.
- Use test-only fake providers injected only by an explicit test harness; production constructors must not accept arbitrary callbacks or mark fake output trusted.
- Test a state machine that can produce only BLOCKED/UNTRUSTED in the absence of a provisioned provider; do not mint a production capability.
- Add static tests that production code has no caller-controlled trust callback/allowlist/path/time/identity escape hatch.

Not allowed in S1:
- Real TPM/DPAPI/HSM access or key creation.
- Real signer/certificate/key, machine enrollment, protected epoch store or trusted-time integration.
- Service installation, service SID/account/privilege/ACL/registry changes.
- Native privileged runner enablement or execution.
- Broker token minting, actual signing, evidence sealing, W14 gate opening or G1 change.

Exit criteria for S1:
- Tests prove the order and failure semantics, not trust in the test providers.
- No API returns a production `VerifiedMachinePolicy` capability.
- All missing real provisioning inputs remain explicit BLOCKED.
- Source review confirms no runtime side effects or machine configuration changes.

## 10. Blockers and gate impact

| Gate | Status after this audit | Reason |
|---|---|---|
| B2b.5K feasibility audit | COMPLETE | Requirements, alternatives, dependencies and safe first slice documented. |
| Trust anchor selection | NOT SELECTED | Owner-controlled P-01/P-02/P-03 decision and provisioning absent. |
| P-10 trusted time | NOT APPROVED | Time-dependent operations must remain fail-closed. |
| Trust bootstrap implementation | NOT STARTED | No independently provisioned providers or capability boundary. |
| Layer A | IN PROGRESS | Separate independent reviewer and owner approval not recorded. |
| Layer B | BLOCKED | P-01…P-08 and P-10 as applicable remain unapproved/unprovisioned; broker controls not integrated. |
| Layer C | NOT RUN | P-09 target Win10 19045 acceptance host unavailable/not authorized. |
| Privileged runner | INERT / EXIT 90 | Remains disabled. |
| W14 R-04 HTTP gate | CLOSED / HTTP 503 | No lease/trust integration proof. |
| G1 | CLOSED | No separate authorization. |
| PR #100 | OPEN / DRAFT / UNMERGED | No merge or base change performed. |

## 11. Next work sequence

1. B2b.5K-S1: implement only typed non-authoritative contracts and deterministic fail-closed tests, after this audit is reviewed.
2. Obtain owner decisions for P-01…P-05; do not infer or generate trust material.
3. Obtain P-06…P-08 provisioning specifications and evidence lifecycle decisions.
4. Decide P-10 authority and outage/freshness policy before enabling time-dependent checks.
5. Build provider-specific KAT and negative test suite for the selected technology.
6. Obtain an independent reviewer for exact immutable spec/report revisions and record owner approval separately.
7. Only after provisioning and review, plan separately authorized native Win10 19045 acceptance.

## 12. Non-actions

No source runtime code, machine, TPM, DPAPI, HSM, key, certificate, account, service, privilege, ACL, registry, protected root, deployment, runner, W14 gate, G1 or PR merge was changed by this audit.

[KÝ: VI | COORDINATOR / FEASIBILITY AUDIT]
