# WP-CO-05 — R-04 Immutable Workspace Enforcement Design

Status: DESIGN DECISION — IMPLEMENTATION NOT YET VERIFIED  
Date: 2026-12-08  
Base: W14 candidate `238436f836a70e8502102c2ca3c96ae68fd1464d`  
Branch: `work/wp-co05-r04-handle-enforcement-design-20261208`

## 1. Decision

Do not treat a pre-dispatch SHA-256 check, `Path.resolve()`, Python read-only flags, or a held file handle by itself as closure of R-04.

The execution input must be a **sealed, content-addressed source snapshot** whose identity is bound to the Core Grant. Execution must run under a Windows identity that has read access to the sealed input but no write/delete/ownership/ACL-changing capability over it. Build products, temporary files, logs, caches, and collected artifacts must be redirected to a separate writable output/evidence area.

The source snapshot must remain sealed for the entire lifetime of every process in the execution job. The W14 supervisor must retain the relevant directory/file handles and the W10 ProcessSupervisor/Windows Job Object must own descendant-process lifetime. A lease is released only after the job is confirmed terminated and handles are closed.

## 2. Why the current digest is insufficient

The current `execution_host/source_digest.py` computes a deterministic manifest and checks file identity/size/mtime while hashing. This detects many races **during hashing**, but the check ends before the child process opens and consumes the files. A writer can alter, replace, rename, or add entries after the digest returns.

The current `execution_host/security.py::validate_context` resolves paths and checks containment. Path canonicalization is not an access-control boundary and does not pin the object later opened by a child process.

Therefore the existing digest remains a valuable integrity preflight, not a complete TOCTOU defense.

## 3. Required execution layout

Use three distinct areas:

- **Input snapshot (sealed):** materialized from the authorized source revision; content digest must equal the Core Grant's `source_sha256`.
- **Output workspace (writable):** build/test outputs only; never part of the authorized source digest.
- **Evidence area (W14-owned):** ledger receipts, stdout/stderr, final result, and collected artifacts. The untrusted child process must not be able to rewrite authoritative W14 receipts.

Do not execute directly from a mutable developer checkout or a shared source directory.

## 4. Windows enforcement requirements

The implementation must:

1. Create the snapshot in a W14-controlled staging root, using safe file creation and no-follow/reparse-point traversal.
2. Verify the staged snapshot digest after materialization and before sealing.
3. Apply a dedicated execution identity / restricted token and explicit ACLs. The child identity must not own the snapshot and must not have write, delete, WRITE_DAC, WRITE_OWNER, or privilege-escalation rights over the snapshot or its parent.
4. Keep directory and file handles open for the full execution lease. Open with restrictive sharing where compatible; fail closed if the required handle semantics cannot be obtained.
5. Prevent mutation of the snapshot namespace, not merely mutation of files already enumerated. New file creation, rename, deletion, hard-link/reparse-point insertion and parent-directory replacement must be denied by the security boundary.
6. Redirect TEMP/TMP, HOME/cache, compiler output, test output, and generated artifacts to the writable output area. Explicitly reject or normalize tool options that write into the sealed input.
7. Launch the process inside a Windows Job Object configured for kill-on-job-close; do not release the lease until all descendants are confirmed terminated.
8. Revalidate snapshot identity/digest before final receipt and record the snapshot ID, digest, ACL/identity profile, lease ID, and job ID in evidence.
9. Treat any inability to establish or retain the lease as BLOCKED before process launch. Never silently fall back to digest-only mode in production/integrated mode.

### Important handle semantics

A handle opened with restrictive share flags can prevent conflicting opens/renames for the object represented by that handle, but a collection of file handles alone does not prove that the directory namespace cannot gain new entries. Directory-handle behavior and sharing semantics must be verified on the target Windows version. ACL/restricted-token isolation and a protected parent namespace are mandatory; handles are defense-in-depth and object-lifetime pins, not a substitute for access control.

## 5. State machine

`SOURCE_SELECTED -> SNAPSHOT_MATERIALIZED -> SNAPSHOT_VERIFIED -> SNAPSHOT_SEALED -> LEASE_HELD -> JOB_RUNNING -> JOB_TERMINATED -> FINAL_VERIFIED -> LEASE_RELEASED`

Any failure before `JOB_RUNNING`: `BLOCKED`, no child process launched.

Any crash or uncertain descendant termination after launch: retain/recover lease where possible, mark dispatch outcome `UNKNOWN_OUTCOME` / `IN_DOUBT`, and do not automatically redispatch.

## 6. Required tests before R-04 can be PASS

### Unit / API contract
- Digest mismatch after snapshot materialization blocks before process launch.
- Missing or invalid execution identity blocks before process launch.
- Writable output path is outside sealed input and evidence authority.
- Snapshot lease acquisition failure blocks before process launch.
- Final digest/identity mismatch prevents PASS.

### Windows integration (must run on Windows 10 build 19045 and supported Windows CI)
- Attempt in-place write to an existing source file from child identity: denied.
- Attempt delete/rename/replacement of an existing source file: denied.
- Attempt creation of a new file or directory under every sealed directory: denied.
- Attempt parent-directory rename/replacement: denied.
- Attempt symlink/junction/reparse-point and hard-link insertion: denied or rejected before launch.
- Attempt ACL/owner change and privilege escalation: denied.
- Confirm output/evidence writes still work in their designated areas.
- Spawn descendants, terminate parent, and verify Job Object kills descendants before lease release.
- Inject crash between seal, job creation, process launch, result persistence and lease release; recover to a fail-closed state.
- Race tests continuously mutate source and directory namespace while snapshot/seal/launch occurs; no altered content may be executed under the original grant.

Tests must record Windows build, account/token identity, ACLs, handle access/share flags, job configuration, and observed OS error codes. A passing mock or Linux test is not sufficient for Windows enforcement acceptance.

## 7. Integration points

- Core Grant binds the expected source digest and policy revision.
- W14 materializes and seals the exact source snapshot before committing the dispatch claim or before any irreversible child handoff; ordering must be finalized so failed sealing consumes no dispatch slot.
- W14 dispatch ledger remains the single-send authority. A committed dispatch followed by an ambiguous crash remains IN_DOUBT; no automatic retry.
- W10 receives only the W14-authenticated execution envelope over the authenticated local IPC boundary. W10 does not receive Core authority.
- W10 ProcessSupervisor / Windows Job Object owns the child process tree. W14 owns the source lease lifecycle and authoritative dispatch receipt.
- W10 source revision mismatch must be reconciled before implementing the adapter. Do not modify the dirty local W10 checkout or target the older GitHub handoff snapshot.

## 8. Acceptance gate

R-04 remains **BLOCKED / NOT PASS** until the Windows enforcement implementation and race/fault-injection tests pass on the exact target Windows 10 build 19045, and the integrated Core -> W14 -> W10 runtime path proves that the launched process consumed only the grant-bound sealed snapshot.

This document is an implementation decision and test contract. It is not evidence that enforcement has already been implemented or runtime-verified.


## 9. Implementation progress — 2026-12-08

A first code contract has been added:

- `execution_host/workspace_lease.py` defines the typed `SealedWorkspace` receipt and `WorkspaceLeaseProvider` interface.
- The default `UnavailableWorkspaceLeaseProvider` raises `immutable_workspace_broker_not_configured`; it does not emulate a security boundary with read-only flags or digest checks.
- Receipt validation binds the sealed snapshot digest to the expected grant digest, requires a lease ID and attestation ID, requires the reviewed Windows enforcement profile name, and requires a separate absolute output root.
- `tests/test_w14_workspace_lease_contract.py` covers fail-closed default behavior, digest mismatch, missing attestation, and output/input separation.

**Explicit limitation:** this is a contract/scaffold only. No Windows broker, ACL/restricted-token implementation, snapshot materializer, handle lease, Job Object integration, or process-launch integration has been implemented. The receipt shape is not itself cryptographic proof; the attestation issuer and verification mechanism remain to be designed and reviewed. R-04 remains BLOCKED / NOT PASS.


## 10. Dispatch hard gate added — 2026-12-08

A fail-closed gate now runs in W14 `/execute` after Core grant and source-digest preflight but **before** the durable dispatch ledger claim:

- `require_workspace_lease_integration()` raises `immutable_workspace_lease_not_integrated`.
- W14 maps this to HTTP 503 / BLOCKED with reason `immutable_workspace_lease_not_integrated`.
- No dispatch slot is claimed and no child process is launched while the real Windows broker and process-lifetime lease integration are absent.
- There is no environment-variable or caller-controlled override.
- A focused unit test asserts that the gate blocks.

This intentionally makes the candidate W14 execution endpoint unavailable until R-04 is implemented. It closes the unsafe path rather than leaving digest-only execution enabled. It does **not** implement the broker or prove Windows enforcement. The source-level gate must still be tested through the HTTP handler and CI.

Current status: R-04 remains BLOCKED / NOT PASS; Windows broker, W10 Job Object lifetime coupling, and Windows 10 build 19045 race tests remain outstanding.


## 11. Snapshot materializer implementation progress — 2026-12-09

A conservative, digest-bound unsealed staging materializer was added in `execution_host/snapshot_materializer.py`:

- Requires a separate existing staging parent and a new destination directory.
- Checks the source against the Core-grant expected SHA-256 using the existing canonical `workspace_source_sha256` manifest.
- Rejects symlink/reparse-point roots and entries, non-regular files, and hard-linked source files.
- Checks opened file identity and metadata during copy; re-hashes both source and staged copy after materialization.
- Removes a partial snapshot on failure.
- Tests cover digest binding, destination separation, hard-link rejection, symlink-root rejection, and successful copy.

Validation: GitHub Actions run `48349352392` completed SUCCESS on Ubuntu and Windows; each job ran 12 tests successfully.

**Security boundary:** this component is explicitly unsealed staging only. It does not establish protected parent ACLs, a restricted execution token, race-free handle-relative traversal, namespace immutability, a verifiable broker attestation, a retained execution lease, or W10 Job Object lifetime coupling. It MUST NOT be used to authorize process launch. The W14 `UnavailableWorkspaceLeaseProvider` and HTTP 503 hard gate remain in force. This is not Windows 10 build 19045 acceptance and does not change R-04 status: BLOCKED / NOT PASS.
