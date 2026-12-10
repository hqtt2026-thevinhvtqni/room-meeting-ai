# WP-CO-05 R-04 — Trust Bootstrap Readiness Audit (B2b.5I)

Date: 2026-12-10  
Status: SOURCE AUDIT COMPLETE / IMPLEMENTATION INPUTS NOT PROVISIONED  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`  
Scope: source-only audit of machine trust bootstrap, runtime, token provenance, evidence and native acceptance readiness.

## 1. Decision

Do not implement or enable a privileged trust bootstrap loader yet. The current repository contains useful validation primitives and design contracts, but no independent machine trust anchor, OS-authenticated role binding, opaque capability boundary, immutable evidence finalization, or target-Windows native acceptance.

The schema validator and runtime manifest verifier remain non-authoritative components. The privileged acceptance runner remains inert. No service, account, key, ACL, privilege, root, local deployment, or gate state is changed by this audit.

## 2. Source evidence reviewed

- `WP-CO-05_R04_MACHINE_TRUST_POLICY_CONTRACT_20261210.md`
- `WP-CO-05_R04_PRIVILEGED_ACCEPTANCE_RUNTIME_TRUST_DESIGN_20261210.md`
- `WP-CO-05_R04_PRIVILEGED_RUNNER_PREFLIGHT_IMPLEMENTATION_SPEC_20261210.md`
- `WP-CO-05_R04_TOKEN_PROVENANCE_AND_RUNNER_BLOCKERS_20261210.md`
- `execution_host/r04_machine_policy_schema.py`
- `execution_host/r04_runtime_manifest.py`
- `execution_host/windows_ancestor_walker.py`
- `execution_host/windows_workspace_acl.py`
- `execution_host/windows_handle_namespace.py`
- `execution_host/r04_evidence_root.py`
- `execution_host/r04_evidence_writer.py`
- `scripts/work70/run_r04_ancestor_acceptance.ps1`
- `scripts/work70/test_r04_runner_fail_closed.ps1`

## 3. Readiness findings

### 3.1 Machine trust anchor and policy authentication — BLOCKED

Present:
- Strict schema-shape validator with duplicate JSON-key rejection, fixed schema keys, typed values and cross-field checks.
- Policy contract specifies exact raw-byte signature verification before trusting policy fields.
- Policy validity, signer validity, rotation labels and candidate epoch floor have structural checks.

Missing:
- Independently provisioned trust anchor/public key/certificate and protected key identity.
- Approved cryptographic algorithm and signature format/test vectors.
- Authenticated no-follow policy file read from a fixed machine-protected root.
- Machine binding comparison against an OS-derived machine identity.
- Protected monotonic epoch store and rollback detection.
- Live signer revocation source, freshness validation and emergency disable.
- Opaque `VerifiedMachinePolicy` capability that cannot be caller-constructed.

Important boundary: `policy_epoch_floor <= policy_epoch` is only an internal shape relation. It does not compare the candidate policy to protected machine state and does not prevent rollback. `machine_id`, fingerprint, signer ID and algorithm remain caller-provided document fields until authenticated by a separate provider.

### 3.2 Runtime bundle and interpreter — BLOCKED

Present:
- Signed-manifest primitive verifies the exact raw manifest bytes through a supplied callback before parsing.
- Runtime inventory helper checks exact files, sizes, hashes, symlinks/reparse-like entries and hardlinks in a staging tree.
- Schema requires interpreter path to be under runtime root and its hash to match an inventory item.

Missing:
- Machine-policy-bound verifier and signer allowlist; current callback/allowlist are supplied to the function.
- Handle-relative, no-follow runtime root/ancestor/file traversal.
- Authenticated volume/file identity and exact ACL/effective-rights verification.
- Prevention of runtime replacement from validation through child process lifetime.
- Exact dependency closure and trusted Python startup/environment construction.
- Broker-owned process creation using the verified runtime descriptor.

The staging inventory helper uses path-based `os.walk` and path opens; its own docstring excludes privileged use and identifies TOCTOU exposure. It cannot serve as the production runtime verifier.

### 3.3 OS identity and token provenance — BLOCKED

Present:
- Ancestor walker can run AccessCheck against supplied token handles.
- It checks impersonation token type/level and evaluates selected mutation rights.
- Current design requires authenticated IPC peer/process identity and broker-minted worker token.

Missing:
- OS-derived TokenUser SID comparison to policy-bound Broker/W14/Worker role SIDs.
- Group attributes, restricting SIDs, integrity level, privileges, session/logon SID and service SID attributes verification.
- Binding of process handle, PID, creation identity, image file identity/hash and authenticated IPC peer.
- Broker-only token minting/duplication boundary, non-inheritable handle ownership and lifecycle.
- Proof that caller-supplied token handles cannot be substituted or replayed.

AccessCheck is an authorization calculation, not role authentication. Three distinct HANDLE values do not prove three distinct principals. Existing LocalSystem guards and SYSTEM-owned DACL assumptions are an implementation baseline, not a proven requirement or approved identity model.

### 3.4 Roots, ACLs and namespace — BLOCKED

Present:
- Handle-relative ancestor traversal, reparse checks, volume/file identity checks and mutation-right checks exist as source primitives.
- Child namespace creation uses handle-relative `NtCreateFile`, fixed internal DACL profiles and post-create handle checks.
- Evidence-root verifier pins ancestor handles and checks NTFS, expected volume serial, owner/protected DACL and broker/W14/worker AccessCheck inputs.

Missing:
- Authenticated machine policy binding for each root, expected volume and exact file IDs.
- Exact approved owner/DACL/ACE masks/flags/inheritance matrix for all object classes.
- Role token provenance before AccessCheck.
- Native validation of effective rights and share/rename/delete behavior on target Win10 19045.
- Trusted initial service-root provisioning and recovery model.
- Opaque handle/capability interface; public Python APIs still expose or accept raw HANDLE integers.

The evidence-root verifier currently checks SYSTEM owner and protected non-null DACL at the leaf, not the complete exact approved ACE matrix. Native handles are valuable primitives but are not yet authenticated capabilities.

### 3.5 Evidence writer and immutability — BLOCKED

Present:
- Exclusive file creation relative to a pinned parent handle.
- Flush/hash/readback receipt through the open file handle.
- File identity and owner/protected-DACL checks.

Missing:
- Authenticated evidence-root capability and policy-generated descriptor object.
- Exact post-create DACL/owner readback against approved profile.
- Writer-right revocation/ownership transition after finalization.
- Independent read-only reopen/readback and durable signed run manifest.
- Proof all writable/duplicate/reopen handles are closed or revoked.
- Crash recovery and tamper-evident audit chain.

The finalizer is a point-in-time digest receipt. It does not prevent later mutation. The writer accepts raw HANDLE and caller-supplied descriptor bytes. Do not call the current output immutable evidence.

### 3.6 Privileged runner — SAFELY DISABLED

Current `run_r04_ancestor_acceptance.ps1`:
- has no parameters;
- performs no filesystem writes;
- starts no child process;
- prints BLOCKED and exits 90.

Its fail-closed regression script checks prohibited input/operation tokens and verifies the exit/diagnostic. This is a safe containment state, not native acceptance.

### 3.7 Target Windows acceptance — NOT RUN

No evidence was found for the required native run under:
- Windows 10 build 19045;
- process primary-token SID LocalSystem (S-1-5-18), if that remains the approved test identity;
- authenticated machine trust policy and trusted runtime;
- provisioned protected roots and exact ACL profiles;
- adversarial reparse, rename, substitution, concurrency and process-lifetime tests.

Hosted Windows CI runs under a hosted runner identity and cannot establish LocalSystem or target-PC semantics. Native tests skipped behind identity guards must remain explicitly NOT RUN.

## 4. Source-only hardening performed during B2b.5I

### 4.1 SID syntax correction

The machine policy SID regular expression previously accepted a revision + identifier authority with no sub-authority (for example, `S-1-5`). It now requires at least one sub-authority. A regression mutation was added for the malformed SID.

- Source commit: `5eedd5b719450dc4a3bdbd08e106d2a1e7afc972`
- Test commit: `73afdf0ff58807c48cc7d8463d98d424b4a5127b`

### 4.2 Runtime manifest strict parser hardening

The non-privileged runtime manifest parser previously:
- accepted duplicate JSON object keys via default `json.loads`;
- accepted boolean `true` as schema version 1 because Python bool is an int subtype;
- did not reject non-ASCII paths despite relying on Windows case-insensitive inventory matching;
- did not trim spaces/dots before checking reserved device names.

It now rejects duplicate keys, bool/non-integer schema versions, non-ASCII paths and ambiguous reserved names. Added regression tests.

- Source commit: `53761cd2361912bb81b5f21e6b0c3cee0b7dc6fc`
- Test commit: `0391a70394d986f1ece2629138fddc13079e9608`

These changes improve deterministic input validation only. They do not fix caller-supplied verifier/allowlist trust, path-based TOCTOU, missing runtime handles, or privileged authority.

## 5. Required provisioning decisions — owner inputs, not implementation guesses

| ID | Required input | Why it is needed | Current status |
|---|---|---|---|
| P-01 | Independent machine trust anchor and custody/provisioning process | Authenticate policy independently of caller | MISSING |
| P-02 | Approved signature algorithm, signature envelope, test vectors and rotation/revocation policy | Define cryptographic verification | MISSING |
| P-03 | Machine binding source and protected anti-rollback store | Reject copied policy and rollback | MISSING |
| P-04 | Broker/W14/Worker principal model and exact role SIDs | Bind OS identities to roles | NOT APPROVED |
| P-05 | Broker service identity and token minting/duplication model | Establish token provenance | NOT APPROVED |
| P-06 | Runtime bundle, dependency closure, fixed path, volume and ACL provisioning | Permit trusted interpreter launch | MISSING |
| P-07 | Evidence root, volume/file identity and exact DACL/owner profiles | Secure evidence creation | MISSING |
| P-08 | Evidence post-write sealing and signed run-manifest/recovery format | Establish durable evidence integrity | MISSING |
| P-09 | Target Win10 19045 native acceptance host and already-authorized isolated identity | Validate OS-specific semantics | NOT AVAILABLE / NOT RUN |

No values are fabricated or inferred in this audit.

## 6. Next implementation sequence

1. Freeze current source-only primitives and retain runner stub.
2. Obtain and review P-01 through P-05 before any bootstrap loader or token code.
3. Implement a machine bootstrap provider that reads trust material only from independently provisioned protected storage; do not accept a key path or signer allowlist from a request.
4. Implement handle-pinned policy read + exact-byte signature verification + machine binding + protected monotonic epoch + revocation freshness.
5. Resolve OS role identities from authenticated process/IPC context; query and bind TokenUser and token restrictions before AccessCheck.
6. Bind runtime and evidence roots to authenticated policy, volume/file IDs and exact ACL profiles.
7. Replace raw HANDLE/descriptor public parameters with opaque, process-local capabilities owned by the trusted broker boundary.
8. Implement evidence sealing and signed manifest recovery; prove no later write/reopen.
9. Run hosted deterministic tests, then separately authorized target Win10 19045 native acceptance.
10. Only after all gates pass, consider integrating the broker with W14/W10. Do not change G1 automatically.

## 7. Status

- B2b.5I source audit: COMPLETE.
- SID schema edge correction: IMPLEMENTED; CI pending on latest branch head.
- Runtime manifest strict parser correction: IMPLEMENTED; CI pending on latest branch head.
- Machine trust bootstrap implementation: NOT STARTED.
- OS token provenance: BLOCKED.
- Exact ACL/owner approval: BLOCKED.
- Runtime/evidence root provisioning: BLOCKED.
- Evidence immutability: NOT ESTABLISHED.
- Native Win10 19045 acceptance: NOT RUN.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 gate: HTTP 503.
- R-04: BLOCKED / NOT PASS.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

[KÝ: VI | CODER]


## 8. CI readback for source-only fixes

Workflow run `48471736582` (run #215) completed SUCCESS on exact code/test HEAD `0391a70394d986f1ece2629138fddc13079e9608`:
- Windows Python 3.12: full R-04 pytest command SUCCESS; PowerShell runner parser, synthetic JUnit gate, and inert-runner fail-closed tests SUCCESS.
- Ubuntu Python 3.12: full R-04 pytest command SUCCESS.
- Hosted Windows is not LocalSystem; identity-gated native acceptance tests remain skipped/not run. This is not target Win10 build 19045 acceptance.

Later commits `b63b6ba2bd8dd3696ec51bd40661b9056a5f0a25` (this audit) and `1fb9263c14f62fd218f95b3a752c347031b87e44` (journal) are documentation-only.

Scoped disposition: SID grammar and runtime-manifest parser hardening = PASS in hosted regression. Trust bootstrap, token provenance, evidence immutability and native broker acceptance remain BLOCKED.
