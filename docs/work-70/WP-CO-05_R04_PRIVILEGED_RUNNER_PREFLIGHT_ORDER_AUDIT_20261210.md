# WP-CO-05 R-04 — Privileged Acceptance Runner Preflight Ordering Audit

Date: 2026-12-10
Scope: source-only audit of `scripts/work70/run_r04_ancestor_acceptance.ps1` on PR #100 branch.
Disposition: SECURITY BLOCKER — no LocalSystem invocation.

## 1. Source reviewed

- PR: #100, OPEN / DRAFT / UNMERGED.
- Branch: `work/wp-co05-r04-windows-broker-20261209`.
- Runner blob reviewed: `99672e7dc2f3e7f41868d94358197cef7fd47be1`.
- JUnit helper blob reviewed: `2ffd05c949f4d5155c01627a24c9dd4b84fb47a8`.
- Runtime/evidence trust design blob reviewed: `803b1dcf35b4f1fec58f579df6d422efdff2ae04`.

This is a source review only. No runner, Python child process, LocalSystem process, ACL mutation, service, or local machine configuration was invoked or changed.

## 2. Additional source-level findings

### F-01 — Evidence path is used before identity and repository guards

The runner currently performs the following sequence near the beginning of its try block:

1. Canonicalizes caller-provided `RepoRoot`, `PythonExe`, and `EvidenceDir`.
2. Executes `New-Item -ItemType Directory -Path $EvidenceDir -Force`.
3. Builds timestamped transcript/metadata/JUnit paths.
4. Calls `Start-Transcript -Path $transcriptPath -Force`.
5. Only afterwards queries the OS and process primary-token SID, checks build 19045, and validates Git root/commit/clean state.

Therefore an invocation under LocalSystem can create/write to an untrusted caller-selected path before establishing that the process identity, source checkout, or output directory is trusted. This is a privileged path-use ordering flaw.

Additionally, `Start-Transcript -Force` and later `Set-Content` are not exclusive-create operations. A same-second name collision or pre-existing file can cause replacement/overwrite rather than a fail-closed collision.

### F-02 — Untrusted Python is executed before runtime authentication

After only a `Test-Path` existence check and before any interpreter signature, manifest, hash, dependency, ACL, or environment validation, the runner executes:

```powershell
$pythonVersion = (& $PythonExe --version 2>&1)
```

This is arbitrary executable invocation, not passive inspection. If the runner is running as LocalSystem, the caller-selected executable receives LocalSystem execution before the proposed Trusted Runtime checks. The later `-m pytest` call is not the first execution of that binary.

The runner also currently accepts `-PythonExe` and `-EvidenceDir` as mandatory caller-controlled parameters, contrary to the proposed fixed machine-policy runtime root and pre-provisioned protected evidence root.

## 3. Required remediation sequence

The implementation must enforce this ordering, not merely add more checks after the existing operations:

1. Parse only non-path policy identifiers/expected commit input; do not create files, start transcript, or launch child processes.
2. Resolve a fixed, independently protected machine policy and verify its trust anchor. No caller-supplied certificate, thumbprint, manifest, digest, runtime path, or evidence path may establish trust.
3. Validate runtime root and every ancestor by no-follow handle traversal; verify owner, DACL/effective rights, volume/file identity, signed manifest, every file hash/size, and exact dependency inventory.
4. Validate the fixed pre-provisioned evidence root and every ancestor by no-follow handle traversal; verify owner, DACL/effective rights, and pinned directory identity. Do not create an arbitrary root.
5. Validate OS build, process primary-token SID, Git root, exact commit, clean worktree, and required source files without executing the candidate Python interpreter.
6. Only after all trust checks pass, create a unique run directory and evidence files with exclusive-create semantics relative to the validated directory handle. Never overwrite; collision means BLOCKED.
7. Launch the already-verified interpreter in isolated mode with a scrubbed, explicit environment and controlled working directory. Record the runtime manifest digest and evidence directory identity in the resulting evidence.
8. On any preflight failure, do not launch Python and do not write to an unvalidated path. If durable BLOCKED reporting is required, use a separately trusted diagnostic channel whose identity and ACL are established independently.

## 4. Required regression tests

- Assert that no `New-Item`, `Start-Transcript`, `Set-Content`, or Python child process occurs before runtime and evidence validation.
- Supply a harmless marker executable as caller-selected Python and prove it is never invoked, including for `--version`.
- Reject caller-controlled runtime/evidence path overrides.
- Reject missing/invalid signature, unknown signer, modified interpreter/package, extra importable file, reparse ancestor, writable ancestor, and runtime replacement.
- Reject missing/untrusted evidence root, reparse ancestor, weak ACL, rename/replacement while pinned, and pre-existing output filename.
- Verify every preflight rejection leaves child-process count zero and does not write to the untrusted evidence path.
- Verify a collision never overwrites existing transcript, metadata, or JUnit output.
- Run deterministic synthetic tests in hosted Windows CI; separately retain native Win10 build 19045 evidence for OS-specific handle/ACL semantics.

## 5. Implementation constraints

- Do not invent or hard-code an unapproved certificate thumbprint, signing key, machine path, or ACL profile.
- Do not accept a caller-supplied trust anchor.
- Do not solve by weakening LocalSystem, build 19045, exact-commit, or clean-worktree guards.
- Do not install a service, create a SYSTEM context, elevate, change account privileges, or mutate local ACLs as part of this task.
- Do not invoke the current runner under LocalSystem.
- No B2b.6 or B3 until the runner trust boundary and native B2b.5 acceptance are independently closed.

## 6. Current status

- F-01 and F-02: SOURCE REVIEW CONFIRMED.
- Trusted runtime policy implementation: NOT STARTED.
- Protected evidence path implementation: NOT STARTED.
- Preflight ordering remediation: NOT STARTED.
- Native B2b.5: BLOCKED / NOT RUN.
- R-04: BLOCKED / NOT PASS.
- W14 HTTP 503 hard gate: CLOSED.
- G1 Execution Gate: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

This audit records newly identified ordering flaws; it does not claim exploitation or runtime acceptance.
