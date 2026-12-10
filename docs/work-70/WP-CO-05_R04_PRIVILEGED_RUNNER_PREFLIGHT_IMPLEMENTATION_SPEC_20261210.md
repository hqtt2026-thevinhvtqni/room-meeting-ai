# WP-CO-05 R-04 — Privileged Runner Preflight Implementation Specification

Date: 2026-12-10
Status: IMPLEMENTATION SPECIFICATION / NO TRUST MATERIAL APPROVED
Scope: acceptance runner hardening only.

## 1. Decision

Do not retrofit ad-hoc signature/hash checks into the current runner while the trust anchor, runtime bundle and evidence root are unspecified. The implementation must be policy-driven, deny-by-default, and must not execute Python or write privileged files until every preflight predicate has passed.

The existing runner is not safe for LocalSystem invocation. Its caller-controlled `-PythonExe` and `-EvidenceDir` inputs, early evidence directory creation/transcript, and pre-authentication `PythonExe --version` execution remain prohibited.

## 2. Required components

### 2.1 Machine trust policy

A machine-provisioned policy object, stored beneath a fixed protected root, must identify:
- policy schema/version and policy ID;
- trusted signer public key/certificate identity and allowed signature algorithm;
- fixed runtime bundle root and signed manifest relative path;
- fixed evidence root;
- approved OS/build and expected runner source identity;
- allowed Python version and exact dependency inventory;
- policy expiry/revocation behavior.

The policy itself must be authenticated by an independently protected trust anchor. A command-line parameter, environment variable, repository file from the candidate checkout, or adjacent unsigned JSON cannot establish trust.

Until a real signer/trust anchor and provisioning procedure are supplied and reviewed, production policy resolution returns BLOCKED. No dummy key, thumbprint, path or test certificate may be accepted by the privileged runner.

### 2.2 Runtime manifest verifier

The verifier should expose a narrow result object, not a boolean alone:
- `policy_id`, `manifest_sha256`, `signer_key_id`;
- runtime root volume/file identity;
- interpreter relative path, SHA-256 and size;
- Python version expected from signed metadata (not discovered by executing an untrusted candidate);
- exact package/dependency inventory digest;
- verified file count and rejected extra-file count.

Validation order:
1. Load machine policy through a protected, no-follow path.
2. Authenticate policy.
3. Open runtime root and all ancestors by handle; reject reparse points, unexpected volume, weak owner/DACL/effective access.
4. Open manifest and signature relative to trusted handles.
5. Verify signature before parsing/trusting manifest fields.
6. Validate schema, canonical relative paths, no traversal/ADS/reserved names, duplicate path rejection.
7. Enumerate runtime tree and compare exact executable/importable-file inventory; reject unmanifested files.
8. Hash and size-check each file through opened handles; reject hardlinks/reparse points as policy requires.
9. Pin runtime root/critical handles or prove a protected immutable-owner/DACL invariant through the full child-process lifetime.
10. Return a sealed verified-runtime descriptor that cannot be caller-constructed.

No call to Python, pip, package managers, or arbitrary child process is permitted during verification.

### 2.3 Evidence root verifier and writer

Evidence root is provisioned outside the runner. Validation must:
- resolve a fixed root from authenticated policy;
- walk volume root and each ancestor with no-follow handle-relative opens;
- verify volume/file IDs, directory type, owner, protected DACL and effective write/delete/ACL rights;
- reject ordinary-user/worker write, delete-child, rename, ACL-write and owner-write rights;
- pin directory handles until all outputs are closed;
- allocate a unique run directory/file names using exclusive create relative to the validated handle;
- reject any collision; never overwrite or reuse prior evidence;
- apply explicit approved security descriptors at creation;
- hash and record all completed evidence files and root identity.

If PowerShell transcript APIs cannot target an already-open validated handle and guarantee exclusive creation, do not use `Start-Transcript` for privileged runs. Use a purpose-built handle-relative evidence writer or a separately trusted logging channel.

### 2.4 Runner orchestration

The runner interface must not accept caller-selected interpreter, runtime root, trust anchor, manifest, or evidence root. It accepts only non-authoritative request metadata such as expected source commit and run label, subject to strict validation.

Required orchestration:
`POLICY_AUTHENTICATED → RUNTIME_VERIFIED → EVIDENCE_ROOT_PINNED → OS_IDENTITY_VERIFIED → SOURCE_VERIFIED → EVIDENCE_RUN_ALLOCATED → PYTHON_STARTED → JUNIT_VERIFIED → EVIDENCE_FINALIZED`.

Any failure before `PYTHON_STARTED`:
- child process count remains zero;
- no writes to untrusted paths;
- status is BLOCKED;
- diagnostics use only an independently trusted channel, otherwise return a nonzero exit and console diagnostic.

A failure after child start is FAIL or IN_DOUBT according to whether process termination and output integrity are known. Never translate uncertain execution into PASS.

## 3. Testable component boundaries

The implementation should separate pure/deterministic policy parsing from OS-native handle validation so hosted CI can test:
- signature accept/reject using synthetic test-only keys in a non-privileged verifier harness;
- schema, path canonicalization, duplicate and extra-file rejection;
- dependency inventory and digest mismatch;
- environment allowlist construction;
- orchestration ordering with spies proving no process launch or evidence write before all validators return verified descriptors;
- exclusive-create collision behavior using unprivileged temporary directories;
- BLOCKED status and zero child invocation for every failed preflight.

Native Win10 acceptance separately validates:
- handle-relative no-follow ancestor walk;
- owner/DACL/effective-access semantics;
- runtime/evidence rename and replacement pinning;
- exclusive file creation and ACL inheritance;
- process primary-token identity and process creation boundary.

Test-only signing keys and temp directories must be impossible to select through the production LocalSystem runner. Hosted tests do not establish LocalSystem correctness.

## 4. Required implementation order

1. Define and review machine policy schema and trust-anchor provisioning procedure.
2. Implement non-privileged deterministic policy/manifest verifier and test-only fixtures.
3. Implement native runtime root handle validation.
4. Implement native evidence root handle validation and exclusive writer.
5. Rewrite runner so no path use, transcript, Python launch or evidence write precedes validation.
6. Add ordering/zero-child regression tests and run hosted Windows/Ubuntu CI.
7. Independent source review of every preflight edge and failure path.
8. Only then consider native Win10 build 19045 acceptance under an already-authorized isolated identity.

## 5. Explicit blockers and scope exclusions

Unresolved external inputs:
- approved signer public key/certificate and rotation/revocation policy;
- signed runtime bundle and dependency inventory;
- fixed machine runtime root and its ACL/owner provisioning;
- fixed evidence root and its ACL/owner provisioning;
- native implementation choice for handle-relative evidence writing.

These cannot be invented by the implementation agent. Until they exist, the correct behavior is BLOCKED and the runner must remain non-invocable under LocalSystem.

This specification does not authorize installation, service creation, account creation, privilege changes, elevation, local ACL mutation, production deployment, gate opening, PR merge, B2b.6 or B3.

## 6. Status

- Preflight ordering audit: DONE.
- Implementation specification: DONE.
- Runtime trust implementation: NOT STARTED.
- Evidence trust implementation: NOT STARTED.
- Runner rewrite: NOT STARTED.
- Native B2b.5: BLOCKED / NOT RUN.
- R-04: BLOCKED / NOT PASS.
- W14 HTTP 503 and G1: CLOSED.
