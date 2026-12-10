# WP-CO-05 R-04 — Privileged Acceptance Runtime and Evidence Trust Design

Status: DESIGN DECISION / IMPLEMENTATION NOT STARTED
Date: 2026-12-10
Scope: native acceptance runner only; production broker architecture is unchanged.

## 1. Security objective

The native acceptance runner must not execute caller-selected code or write privileged evidence through an untrusted path while running under LocalSystem (SID S-1-5-18). A pinned Git commit authenticates repository content only; it does not authenticate Python, Python startup hooks, installed packages, environment variables, or the evidence directory.

Until both trust boundaries are implemented and tested, the runner MUST NOT be invoked under LocalSystem.

## 2. Trusted runtime contract

The runtime must be a separately provisioned, immutable bundle. The runner must not accept an arbitrary interpreter path and execute it based only on Test-Path.

Required bundle:
- exact Python interpreter executable;
- isolated virtual environment with exact test dependencies;
- machine-readable manifest listing relative paths, SHA-256 digests, file sizes, Python version, package names and exact versions;
- detached signature over the manifest.

Trust anchor:
- manifest signature validates against a public-key/certificate pinned in reviewed source or independently protected machine policy;
- signer identity and key rotation/revocation procedure are documented;
- caller-supplied manifest or digest is NOT a trust anchor.

Before execution:
1. Resolve runtime root and every component without following reparse points; require fixed local NTFS location.
2. Require trusted ownership and protected ACLs on runtime root, interpreter, venv, packages and all ancestors; reject write access by worker, ordinary users or untrusted groups.
3. Verify manifest signature before trusting its fields.
4. Verify every manifested file SHA-256 and size; reject missing/extra executable or importable files, reparse points, disallowed hard links and path traversal.
5. Require interpreter and dependencies to match the signed manifest; reject caller-supplied module paths, PYTHONPATH, user site-packages and ambient environment injection.
6. Launch only the verified interpreter with isolated mode (-I) and pinned venv. Control working directory and environment. -I is defense in depth, not a substitute for manifest and ACL validation.
7. Revalidate runtime identity immediately before process creation and prevent replacement for the full execution interval using pinned handles or a documented immutable ACL/owner invariant.

Any failure must stop execution before Python starts. No fallback interpreter, hash override, allow-unverified mode or bypass parameter.

## 3. Protected evidence-directory contract

Evidence output must be provisioned before the privileged run. The runner must NOT create an arbitrary caller-supplied directory with New-Item -Force.

Required behavior:
- accept only a path under a fixed, pre-provisioned local NTFS evidence root;
- validate each ancestor and final directory without following reparse points;
- require expected owner and protected DACL; ordinary users and worker identities cannot create, rename, replace, delete or change ACLs on the directory or ancestors;
- reject UNC/device paths, ADS, traversal, reparse points, unexpected hard links and writable ancestors;
- pin validated directory/ancestor handles against rename or replacement for the duration of evidence creation;
- create output files exclusively with restrictive ACL inheritance; never overwrite existing evidence;
- record evidence root identity, volume/file IDs, owner, DACL profile and file hashes.

If handle-relative file creation cannot be guaranteed for every output, document the protected-parent invariant and prove it with adversarial native tests.

## 4. Runner interface

Proposed:
- remove caller-controlled -PythonExe;
- select a fixed, machine-provisioned runtime root through reviewed machine policy, not an arbitrary invocation path;
- remove arbitrary caller-controlled -EvidenceDir; use a fixed protected evidence root and runner-generated unique run directory;
- retain -ExpectedCommit, Win10 build 19045, process primary-token SID S-1-5-18, exact Git root and clean-worktree guards;
- record signer thumbprint/key ID, manifest digest, interpreter digest, dependency manifest digest, runtime/evidence root file identities and ACL profiles.

No trust anchor, certificate thumbprint, signing key or machine path is approved yet. Do not invent these values or use a placeholder that can accidentally pass.

## 5. Required regression tests

Runtime:
1. Valid signed manifest/runtime accepted.
2. Missing or invalid signature rejected.
3. Unknown signer rejected.
4. Modified interpreter or package digest rejected.
5. Extra importable file rejected.
6. Reparse point at runtime root or ancestor rejected.
7. Writable runtime ancestor rejected.
8. Caller override of interpreter/runtime path rejected.
9. Environment injection (PYTHONPATH, user site, startup hook) rejected or rendered ineffective.
10. Runtime replacement after validation blocked for full execution interval.
11. Every validation error occurs before child process creation.

Evidence:
1. Pre-provisioned trusted root accepted.
2. Missing directory rejected; runner does not create it.
3. Reparse point at each ancestor/final directory rejected.
4. Writable/untrusted ancestor rejected.
5. Rename/delete/replacement while pinned blocked.
6. Existing output filename never overwritten.
7. Evidence files inherit only approved restrictive ACL.
8. Metadata binds files to root identity and hashes.
9. Failure occurs before privileged output is written.

Runner integration:
- Synthetic manifests and evidence fixtures exercise the same production validation functions.
- All security failures leave Python child-process count at zero.
- All security failures produce BLOCKED, never PASS.
- Hosted CI validates parser and deterministic logic; it does not replace native Win10 19045 acceptance.

## 6. Implementation order and gates

1. Approve real runtime provisioning/signing process; obtain actual trust anchor and bundle layout.
2. Implement signed-manifest verification and runtime path/ACL validation.
3. Implement protected evidence-root validation and handle pinning.
4. Add deterministic PowerShell tests for signature, hash, path, ACL and fail-before-launch behavior.
5. Add Windows hosted CI and inspect logs.
6. Run separate native Win10 build 19045 non-privileged filesystem/reparse fixtures where possible.
7. Only after security review, use an already-authorized isolated LocalSystem context for guarded native acceptance.
8. B2b.6 remains blocked until B2b.5 passes; B3 remains blocked until B2b.6–B2b.8 and integration gates independently pass.

## 7. Current disposition

- Caller-controlled Python execution and evidence directory are confirmed source-level trust gaps.
- Current runner must not be invoked under LocalSystem.
- No signing trust anchor, runtime bundle, fixed runtime path or evidence root is approved.
- Runtime trust implementation: NOT STARTED.
- Evidence trust implementation: NOT STARTED.
- Native B2b.5: BLOCKED / NOT RUN.
- R-04: BLOCKED / NOT PASS; W14 HTTP 503 and G1 remain CLOSED.
