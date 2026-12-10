# WP-CO-05 R-04 — Token Provenance and Privileged Runner Blockers

Date: 2026-12-10
Status: SOURCE AUDIT COMPLETE; RUNNER DISABLED FAIL-CLOSED; TRUST BOUNDARY NOT IMPLEMENTED.

## 1. Token API source audit

Reviewed:
- `execution_host/windows_ancestor_walker.py`
- `execution_host/r04_evidence_root.py`
- `execution_host/r04_evidence_writer.py`

Observed implementation:
- `_require_impersonation_token()` checks TokenType == TokenImpersonation and TokenImpersonationLevel >= SecurityImpersonation.
- `open_trusted_ancestor_chain()` receives W14 and Worker token HANDLE values from its caller. It also receives `worker_sid` as a caller-supplied string and uses that SID to construct/check the broker namespace DACL profile.
- `open_verified_evidence_root()` receives three distinct caller-supplied token HANDLE values (Broker, W14, Worker). It checks token type/level through AccessCheck paths and checks effective rights against the selected DACL.
- The reviewed functions do not query TokenUser and compare the actual SID of each token to a machine-policy-bound Broker/W14/Worker SID. They do not bind a token HANDLE to an authenticated IPC peer or process creation record.
- They do not establish token provenance, restricting SID membership, group attributes, integrity level, privileges, session ID, or whether the token was minted by the trusted broker.
- Distinct HANDLE values do not establish distinct principals or trusted roles. AccessCheck answers what a supplied token can access; it does not prove that the token represents the claimed W14 or Worker process.

Conclusion: current token checks are access-check input validation, not identity authentication or role provenance. No token handle may be treated as a production capability.

## 2. Evidence writer boundary

- `VerifiedEvidenceRoot.directory_handle` still exposes a raw integer HANDLE. The new create-capable HANDLE is identity-matched to the verified leaf at open time, but a Python caller can copy or misuse the integer.
- `create_exclusive_evidence_file()` accepts raw HANDLE and caller-supplied security descriptor bytes. No authenticated machine-policy descriptor object or opaque capability currently binds these inputs.
- `finalize_evidence_file_handle()` flushes and hashes through the same HANDLE and checks SYSTEM owner + protected DACL. It does not perform a policy-approved writer-rights revocation or immutable ownership/DACL transition. A receipt is a point-in-time digest, not a proof that the file cannot later change.

## 3. Privileged runner containment

The previous LocalSystem acceptance runner accepted caller-controlled interpreter and evidence paths, wrote transcript/metadata before full trust checks, and executed the selected interpreter before trust was established.

To remove this unsafe invocation path, `scripts/work70/run_r04_ancestor_acceptance.ps1` was replaced with an inert fail-closed stub:
- accepts no caller parameters;
- performs no filesystem writes;
- launches no child process;
- emits an explicit BLOCKED diagnostic and exits 90.

Commit: `bfd97c868bf8a04c44154cb7efe881a7ae8a6537`.

Added `scripts/work70/test_r04_runner_fail_closed.ps1` to inspect the runner for prohibited operations/inputs and invoke it in a child PowerShell process to verify exit 90 and the BLOCKED diagnostic. Commit: `3f4c267ea286e06cf5b428ad771ed0553e04323b`.

Separated the JUnit fixture tests from the former runner-wiring assertions. The JUnit parser remains independently tested; runner fail-closed behavior has its own test. Commit: `46c1a2219ccfd3beb4183a95879d4905fa0098ea`.

## 4. CI

- Workflow #185 / run `48458797616` failed on Windows because the legacy JUnit test script still required the old privileged runner to load the JUnit validator. Ubuntu passed. This was a stale test coupling, not a native Windows failure.
- Workflow #186 / run `48458936705` completed SUCCESS on Windows and Ubuntu after the test separation. Windows: 142 passed, 9 skipped; Ubuntu: 141 passed, 10 skipped. The fail-closed runner test passed, the synthetic JUnit cases passed, and the runner parser passed. The skipped tests remain the privileged native acceptance cases.

CI status for the current runner containment/test separation: SUCCESS / run `48458936705`.

## 5. Required inputs before implementation can resume

These are owner/provisioning decisions, not values an implementation agent may invent:
1. Authenticated machine-policy trust anchor, signer identity, algorithm, expiry, rotation and revocation behavior.
2. Approved Broker, W14 and Worker identity model and exact SID/role mapping.
3. Trusted token-minting boundary: how the broker obtains/duplicates/restricts tokens, binds them to authenticated process identities, and prevents token HANDLE substitution or duplication.
4. Approved exact DACL/owner/ACE matrix for volume ancestors, evidence root, run directory and evidence files.
5. Approved post-finalization mutation denial/immutability mechanism and durable signed run-manifest format.
6. Provisioned runtime bundle and dependency inventory, fixed protected runtime root, fixed protected evidence root, and volume identity.

## 6. Gate

- Token provenance: BLOCKED / NOT IMPLEMENTED.
- Opaque evidence capability and authenticated descriptor: BLOCKED.
- Evidence immutability: NOT ESTABLISHED.
- Privileged runner: SAFELY DISABLED / BLOCKED.
- Native Win10 19045 LocalSystem acceptance: NOT RUN.
- R-04: BLOCKED / NOT PASS.
- W14 HTTP 503 and G1: CLOSED.
