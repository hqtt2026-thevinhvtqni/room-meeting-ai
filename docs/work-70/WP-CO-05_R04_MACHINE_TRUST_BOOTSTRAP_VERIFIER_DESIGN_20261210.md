# WP-CO-05 R-04 — Machine Trust Bootstrap Verifier Design (B2b.5H)

Date: 2026-12-10  
Status: SOURCE-ONLY DESIGN — NOT IMPLEMENTED / NOT AUTHORIZED FOR RUNTIME  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`

## 1. Purpose

Define the trust boundary that must exist before a schema-valid machine policy can influence Windows identities, protected roots, ACLs, tokens, runtime selection, or execution.

B2b.5G validates only JSON/schema shape. B2b.5H defines the independent bootstrap and verification sequence. It does not select production trust material or implement privileged operations.

## 2. Non-goals and explicit prohibitions

This design does not:
- select a signer, signature algorithm, certificate, key, SID, service identity, root path, volume, ACL, or runtime bundle;
- read trust material from a repository, command-line argument, environment variable, W14 request, worker, or policy document;
- implement a Windows service, install a service, change accounts/groups/privileges/ACLs, or create a trust anchor;
- accept caller-supplied token/HANDLE values or security descriptor bytes as authority;
- enable the privileged acceptance runner, policy loader, W14 lease integration, or execution gate.

No caller-visible input may choose the trust anchor or weaken the verifier's fixed implementation constraints.

## 3. Required trust domains

The eventual implementation must distinguish these domains:

1. **Machine bootstrap domain** — independently provisioned and protected by machine administration. It supplies the trust anchor reference/material, approved verifier configuration, fixed bootstrap path policy, and protected monotonic state location.
2. **Policy content domain** — untrusted bytes read from a machine-provisioned fixed location. The policy cannot define its own trust anchor or verifier.
3. **Process identity domain** — OS-authenticated Broker, W14, and Worker process/token identities. Text SIDs in policy are expectations to compare against OS-observed identity, never proof of identity.
4. **Filesystem identity domain** — handles and OS-returned volume/file identities for policy, runtime, namespace, snapshot, and evidence roots.
5. **Execution authority domain** — an opaque in-process capability minted only after every required verification stage succeeds.

Compromise of a lower-trust domain must not allow it to choose or mutate a higher-trust domain.

## 4. Verification pipeline

The implementation must enforce this order; callers cannot invoke later stages independently:

1. Obtain bootstrap configuration only from the independently provisioned machine bootstrap provider.
2. Open the fixed policy location from a verified ancestor chain using no-follow, handle-relative operations.
3. Read exact policy bytes from the opened file handle; retain file identity and handle until verification completes.
4. Verify signature over the exact raw bytes before interpreting policy fields. Reject unknown key IDs, unapproved algorithms, invalid key windows, invalid signatures, and malformed signature envelopes.
5. Parse strict UTF-8 JSON with duplicate-key rejection and validate schema v1 using B2b.5G.
6. Verify machine binding against independently observed machine identity.
7. Verify issued/not-before/expiry windows against trusted system time and bounded clock policy.
8. Compare policy epoch with protected monotonic anti-rollback state; reject rollback, stale policy, or unavailable state.
9. Obtain signer revocation status from the bootstrap-configured source; reject revoked, unknown, stale, or unavailable status. No stale/offline accept path.
10. Resolve role identities from authenticated OS process/service handles; compare actual token User SID, service SID attributes, groups, restricting SIDs, integrity, privileges, token type, session/logon identity, and process image identity with policy expectations.
11. Open and pin configured roots by handle; validate filesystem, volume serial, file IDs, ancestors, reparse status, owner, exact DACL, and effective rights against authenticated role tokens.
12. Validate runtime bundle and dependency closure by handle-relative traversal and exact file identity/hash checks.
13. Only then construct an opaque verified-policy capability and hand it to the broker's internal lease coordinator.

Any failure aborts the pipeline and yields a non-authoritative failure result. A partially completed pipeline must never produce an object that downstream code can mistake for verified authority.

## 5. Interface boundary (conceptual, not implementation)

The future API should be shaped around trusted providers rather than caller-supplied authority values:

- `MachineBootstrapProvider.load()` — obtains protected bootstrap configuration; no path/key/signer arguments from W14 or Worker.
- `PinnedPolicyReader.open_and_read(bootstrap)` — returns exact bytes plus a retained file-identity lease.
- `PolicySignatureVerifier.verify(raw_bytes, signature_envelope, bootstrap)` — verifies exact bytes using only bootstrap-approved key/algorithm material.
- `MachineStateStore.read_epoch_and_commit(new_epoch)` — protected monotonic anti-rollback state; update only after all validation succeeds and use atomic compare-and-swap semantics.
- `RevocationProvider.check(signer_id, bootstrap)` — returns fresh authenticated status or fails closed.
- `OsIdentityProvider.observe_authenticated_peer(peer_handle)` — obtains process and token identity from OS-authenticated IPC/process handles, never from caller-provided PID/SID/HANDLE claims.
- `PinnedRootVerifier.verify(policy, observed_roles)` — returns internal root leases bound to native handles and exact file identities.
- `VerifiedMachinePolicy` — opaque, non-serializable, process-local capability with no public constructor, no caller-settable fields, and explicit close/revoke lifetime.

These names describe boundaries only. No concrete implementation or callable API is introduced by this document.

## 6. Capability invariants

A future verified-policy capability must be:
- minted only by the complete verifier pipeline;
- bound to policy raw-byte SHA-256, signer identity, policy ID/epoch, machine binding, observed process-role identities, root handle/file identities, runtime manifest digest, and expiry;
- unforgeable through ordinary public constructors, JSON, Python dictionaries, raw integers, environment variables, or IPC payloads;
- process-local and non-transferable unless a separate authenticated broker protocol explicitly re-establishes the receiving peer's identity;
- revocable/closable, with all dependent root and file leases closed on failure or expiry;
- unusable after policy epoch rollback, revocation, machine identity change, root identity mismatch, or broker restart until full verification is repeated.

A hash, dataclass, token HANDLE, file path, or successful schema validation is not itself a capability.

## 7. Failure and recovery semantics

- Missing bootstrap material, unknown signer, signature failure, unsupported algorithm, expired policy, machine mismatch, stale revocation, rollback, unavailable anti-rollback store, role mismatch, ACL mismatch, or root replacement: fail closed.
- No policy fallback to repository content, environment variables, W14-supplied bytes, or a prior cached policy after revocation freshness expires.
- No partial success or "degraded trusted" state.
- Broker restart invalidates process-local capabilities and root leases. Reverification is mandatory.
- If an execution may have started before broker failure, preserve IN_DOUBT; do not auto-redispatch.
- Evidence recovery must use separately verified evidence-root and signing authority; never infer immutability from a digest receipt.

## 8. Required acceptance evidence before implementation can be enabled

- Independent machine-administration provisioning record for trust anchor and bootstrap location.
- Cryptographic test vectors for approved signer/algorithm/key rotation and revocation behavior.
- Anti-rollback tests including concurrent updates, crash during commit, stale clock, and unavailable protected state.
- Target Windows 10 build 19045 tests for file/ancestor handle pinning and machine identity.
- Token provenance tests proving role identity from OS-authenticated process handles, not caller-supplied token handles.
- Root/DACL/effective-rights tests for every role and every object class.
- Runtime bundle TOCTOU and interpreter substitution tests.
- Capability forgery, serialization, cross-process transfer, expiry, revocation, and close-lifetime tests.
- Recovery tests across broker crash at every verification/lease/job/evidence state.
- Hosted CI must report skipped native tests separately; hosted success cannot substitute for target-machine acceptance.

## 9. Current disposition

- B2b.5G schema validator: implemented; latest root-separation regression suite is under CI verification.
- B2b.5H: design only; no loader, verifier, provider, capability, or bootstrap code implemented.
- Trust anchor and production policy values: NOT PROVISIONED.
- Privileged runner: inert fail-closed stub.
- W14 R-04 gate: HTTP 503.
- G1: CLOSED.
- R-04: BLOCKED / NOT PASS.
- PR #100: OPEN / DRAFT / UNMERGED.

No PC operation, service installation, privilege/account/ACL change, deployment, merge, or gate transition is performed by this design.
