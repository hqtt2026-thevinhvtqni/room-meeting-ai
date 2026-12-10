# WP-CO-05 R-04 — Machine Trust Policy Contract (B2b.5F)

Date: 2026-12-10
Status: DESIGN CONTRACT v0.1 — NOT APPROVED FOR RUNTIME / NO TRUST ANCHOR PROVISIONED
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`
Reviewed base head: `17e06b79b84ad1991bcf0d197c22cd8a0ac7ad85`

## 1. Decision

Define the required machine-policy contract before implementing a policy loader or re-enabling privileged acceptance.

This document does **not** select a signer, cryptographic algorithm, service identity, SID, root path, volume, DACL, runtime bundle, or key location. Those are provisioning/owner inputs. No placeholder value in this document is executable authority.

Current state remains:
- R-04: BLOCKED / NOT PASS.
- Privileged acceptance runner: disabled; exits 90 without filesystem writes or child launch.
- W14 immutable-workspace gate: HTTP 503.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

## 2. Threat boundary

The machine trust policy must be authenticated independently of the process requesting execution. It must not be possible for W14, a worker, a command-line argument, an environment variable, a repository file, or an untrusted IPC caller to choose:
- the trust anchor or accepted signer set;
- Broker, W14, or Worker role SIDs;
- service identity or token handles;
- runtime/evidence roots or expected volume identity;
- DACL/owner profiles or security descriptor bytes;
- runtime bundle, interpreter, dependencies, or manifest;
- evidence destination, signing key, or finalization policy.

A valid signature alone is insufficient if the verifier, public key, accepted signer IDs, or policy path are caller-controlled. The trust anchor must be provisioned through a separately authenticated machine-administration channel and protected from W14/Worker mutation.

## 3. Policy envelope — required fields, values intentionally unassigned

The eventual signed policy document must be a strict, versioned schema. The following groups are mandatory. Unknown keys, duplicate keys, duplicate/case-colliding identifiers, unsupported versions, missing fields, ambiguous paths, and unsupported algorithms must fail closed.

| Group | Required content | Current disposition |
|---|---|---|
| Envelope | schema ID/version, policy ID, policy epoch, issued-at, not-before, expiry, machine binding, canonicalization profile | Not provisioned |
| Trust | trust-anchor reference, signer key ID, signature algorithm, signature bytes outside signed payload, key validity, rotation chain, revocation source/freshness | No anchor / signer selected |
| Roles | Broker, W14, Worker principal type, exact SID, service SID attributes, expected token type, session constraints | No identity approved |
| Token policy | allowed groups/restricting SIDs, disabled privileges, integrity level, logon/session constraints, token minting method, handle ownership/duplication rules | Not implemented |
| Roots | fixed runtime root, broker namespace root, evidence root, volume serial/file identity, filesystem requirement, ancestor identity policy | No paths/volume assigned |
| ACL profiles | versioned object classes, owner SID, protected DACL, exact ACE SIDs/masks/flags, inheritance, broker positive rights, W14/Worker denied rights, SYSTEM recovery | Matrix remains proposal v0.2 |
| Runtime | bundle ID/version, interpreter identity, exact file inventory, sizes, SHA-256, dependency closure, signer binding | Existing manifest validator is non-privileged only |
| Execution | allowed operation IDs, launch flags, restricted-token profile, Job Object limits, timeout policy, environment allowlist, output roots | Not integrated |
| Evidence | run-manifest schema, evidence file ACL transition, signing identity, flush/readback policy, retention and recovery | Writer is raw-handle primitive; immutability not established |
| Revocation | policy epoch floor, signer revocation, emergency disable, cache freshness, rollback behavior | Not implemented |

The schema must use explicit typed values and strict parsing. It must reject duplicate JSON keys before normal object materialization; canonicalize and authenticate the exact raw bytes before trusting policy fields. Policy epoch and revocation freshness must be checked against protected machine state, not a caller-provided timestamp or cache.

## 4. Trust bootstrap and policy verification sequence

Required order:

1. Start only from a fixed, protected machine bootstrap location whose volume and ancestor chain are independently verified.
2. Read policy bytes through a handle bound to the verified file identity; do not follow reparse points.
3. Obtain the trust anchor from protected machine provisioning, not from the policy file itself or caller input.
4. Verify the signature over the exact raw policy bytes using an explicitly approved algorithm and key ID.
5. Check machine binding, policy validity window, monotonic epoch, signer status, revocation freshness, and schema version.
6. Parse with duplicate-key rejection and validate every field against fixed implementation constraints.
7. Resolve each configured principal to an OS SID and verify its attributes against the actual service/process token.
8. Pin configured runtime/evidence roots by handles and compare volume serial + file IDs with the authenticated policy.
9. Only then create opaque in-process policy capabilities. Do not expose raw token/HANDLE/security-descriptor inputs as public caller parameters.

Any failure, stale revocation data, rollback, unavailable trust service, ambiguous identity, or unexpected machine binding must fail closed. No offline fallback may silently accept an older policy.

## 5. Role and token provenance contract

A role is not established by a caller-supplied SID string or by possession of a token HANDLE.

For each Broker/W14/Worker process, the trusted boundary must bind:
- authenticated IPC peer identity and server-side process handle;
- process ID obtained by the OS from the authenticated pipe/session, not supplied as an authority claim;
- process creation identity/time and image file identity/hash from a pinned handle;
- primary token User SID, enabled group SIDs and attributes, restricting SIDs, integrity level, enabled privileges, token type, session ID, and logon SID where applicable;
- role-specific expected service SID and service SID attributes;
- a broker-issued per-execution nonce, grant ID, execution ID, and expiration;
- non-inheritable token handles owned/duplicated only by the broker, with explicit lifetime and close-on-failure behavior.

The broker must query actual TokenUser and relevant token information and compare it to the authenticated role mapping in the verified policy. AccessCheck is an authorization calculation, not identity authentication. Distinct handle values do not prove distinct principals.

Worker tokens must be created or derived only inside the trusted broker boundary, restricted according to policy, stripped of unnecessary privileges, bound to one execution, and never accepted from W14. The exact token creation API and privilege requirements remain a target-Windows-10 build 19045 acceptance item.

## 6. Root, DACL, and handle binding

All configured roots must be fixed by authenticated policy and pinned by handles from the volume root through every ancestor. Validate NTFS, volume serial, file ID, directory type, reparse status, owner, protected DACL, exact ACE set, and effective rights for each authenticated role token.

The policy must define distinct profiles for:
- bootstrap policy root;
- runtime bundle root and files;
- broker namespace and lease directories;
- sealed snapshot parent/tree;
- output/cache/temp;
- evidence root, run directory, and individual evidence files.

For every profile, specify exact owner SID, protected DACL, ACE masks/flags, inheritance, broker positive rights, W14/Worker negative rights, SYSTEM recovery, handle desired access, share modes, and cleanup transition.

Do not pass raw SDDL/descriptor bytes from W14 or Worker. The trusted adapter must construct descriptors from a fixed, versioned profile and validate readback by handle. No profile is approved by this document; the existing v0.2 matrix remains conceptual.

## 7. Runtime bundle contract

The existing `r04_runtime_manifest.py` can validate a manifest when supplied with a verifier and signer allowlist, and can compare a staging inventory by path. It explicitly does not provide a machine trust anchor or race-free privileged inventory verification.

Production runtime acceptance additionally requires:
- runtime bundle ID and immutable version bound to the signed machine policy;
- fixed protected root and authenticated volume/file identity;
- exact interpreter executable and dependency inventory;
- handle-relative, no-follow traversal and file identity/hash checks;
- no writable path in the runtime tree for Broker/W14/Worker during execution;
- retained handles or equivalent enforcement preventing runtime replacement between verification and process creation;
- interpreter launched only from the verified bundle, never from caller input, PATH search, current directory, or environment override.

Until these controls exist, the current manifest verifier is test/staging support only.

## 8. Evidence finalization and immutability contract

The current evidence writer accepts a raw integer parent HANDLE and caller-provided descriptor bytes. The current finalizer produces a point-in-time digest receipt. Neither is an opaque authenticated capability or proof of immutability.

The production contract must:
1. Obtain an evidence-root capability only from the verified root broker component.
2. Create each evidence file exclusively relative to a pinned parent handle, with a policy-generated descriptor attached at creation.
3. Bind the open file handle to volume/file identity, run ID, evidence type, and expected signer/policy epoch.
4. Flush file contents and required metadata; read back through a separate read-only handle and independently recompute size/hash.
5. Revoke writer access through a policy-defined owner/DACL transition that removes Broker/Worker write/reopen rights, then verify the resulting security descriptor and effective rights by handle.
6. Close all writable handles and reject any unexpected duplicate/reopen capability.
7. Produce a canonical signed run manifest containing policy ID/epoch, signer ID, machine binding, execution/grant IDs, snapshot/runtime digests, process/job evidence, evidence file IDs/sizes/hashes, and finalization state.
8. Verify the signed manifest and evidence inventory after finalization and during recovery.

If the selected owner/ACL model cannot prevent the writer role from reopening or mutating a finalized file, immutability is not achieved. SYSTEM recovery remains explicit and must be audited. A digest receipt alone is never described as immutable evidence.

## 9. Revocation, rotation, and recovery

The policy must define:
- signer key activation, overlap, retirement, emergency revocation, and compromise response;
- monotonically increasing policy epochs and protected anti-rollback state;
- revocation source and maximum freshness age;
- behavior when revocation status cannot be fetched;
- machine decommission/re-enrollment and key replacement;
- broker restart at every lease/job/evidence state;
- how to distinguish not-launched from possibly-launched work;
- signed recovery records and append-only audit chain.

A post-resume ambiguous state remains IN_DOUBT. Recovery must not auto-redispatch or infer non-execution from missing process metadata.

## 10. Implementation gates

No policy loader or native privileged runner should be enabled until all are true:

- [ ] Owner provisions a trust anchor through an independent machine channel.
- [ ] Signer, algorithm, key rotation, revocation, expiry, and anti-rollback behavior are approved.
- [ ] Broker/W14/Worker identity model and exact SIDs are approved.
- [ ] Token provenance and broker-only token minting/duplication boundary is implemented.
- [ ] Exact DACL/owner/ACE matrix is approved and natively verified.
- [ ] Fixed roots and volume identities are provisioned and independently verified.
- [ ] Runtime bundle and dependency inventory are signed and handle-verified.
- [ ] Evidence writer is capability-based; finalization revokes write/reopen access and verifies readback.
- [ ] Signed run-manifest and recovery format is implemented.
- [ ] Target Win10 build 19045 native acceptance runs under an already-authorized isolated identity.
- [ ] Hosted CI remains supplemental and explicitly separates skipped native tests from executed tests.

## 11. Next bounded work

Proceed with source-only design and test planning for a strict policy schema validator that has no authority to load trust anchors, create tokens, touch protected roots, or launch processes. Its test fixtures must use clearly synthetic, non-production identities and keys. Keep the privileged runner inert.

The next source implementation may validate shape and reject ambiguity, but it must not call the result "trusted", "verified machine policy", or a production capability until the independent bootstrap verifier and native acceptance exist.

## 12. Explicit non-actions

No trust anchor, certificate, key, SID, account, service, root path, volume serial, ACL, privilege, or runtime bundle is created or changed by this document. No local PC operation, service installation, deployment, merge, or gate change is authorized.
