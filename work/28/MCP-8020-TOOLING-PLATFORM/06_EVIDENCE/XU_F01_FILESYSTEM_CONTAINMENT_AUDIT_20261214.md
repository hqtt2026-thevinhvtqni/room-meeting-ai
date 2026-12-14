# Work 28 — F01 filesystem containment audit

- Date: 2026-12-14
- Work status: ACTIVE / INTEGRATION BLOCKED / NOT RELEASED
- Execution Gate: CLOSED
- PR: #78, OPEN / DRAFT / UNMERGED
- Branch: `xu/w28-f02-tests-20261124`
- Audited source blob: `09a8154405beef9dd5cd1174ed27252b6e49addb`

## READ / TRACE

Audited `04_CODE/sandbox_binary_upload_v1.py` at the candidate branch head. The filesystem implementation uses `pathlib.Path` checks followed by later pathname-based operations. The current checks are useful defense-in-depth, but they do not pin the checked directory/file objects for the lifetime of the operation.

Relevant patterns:
- Sandbox root initialization uses `Path(sandbox_root).resolve()`; the configured root is followed/canonicalized rather than opened and retained as a trusted directory handle.
- `work_root()` resolves a Work path, compares its parent with the root, then creates it by pathname.
- `no_symlinks()` walks path components with `Path.is_symlink()`, but returns no directory/file handles and does not make subsequent operations relative to a pinned root handle.
- Begin creates Work/staging directories and the staging file by pathname after checks.
- Chunk reopens the staging pathname with `open(..., "r+b")`.
- Recovery/finalize/abort enumerate, read, truncate, hard-link, and unlink using pathnames after earlier checks.
- The Windows path has no explicit native reparse-point policy or handle-based traversal in this module.

## FINDINGS

### F01-1 — TOCTOU remains (OPEN / HIGH)

A check-then-use sequence exists: inspect path components, then later reopen or mutate through the pathname. A concurrent actor able to replace a checked parent directory can invalidate the earlier containment decision. A second pathname check narrows but does not eliminate the race.

### F01-2 — Windows reparse-point coverage is not established (OPEN / HIGH)

The module relies on `Path.is_symlink()`. No explicit Windows handle inspection of reparse attributes/tags, junction policy, or no-follow directory traversal is implemented here. Therefore Windows containment is not proven for junctions and other reparse points.

### F01-3 — Configured Sandbox root is not pinned (OPEN)

The root is resolved once as a pathname. No retained directory handle/file descriptor anchors later traversal. Replacement or remount/reparse behavior around the configured root is not addressed by this module.

### F01-4 — Persisted paths are trusted as pathnames during recovery (OPEN)

Recovery reads `staging_path` and `final_path` from SQLite and then performs pathname-based checks and I/O. A containment design must validate stored relative identifiers against a pinned Work root, rather than treating persisted absolute path strings as authority.

## DECISION

F01 is **NOT REMEDIATED**. No claim of race-safe filesystem containment or Windows reparse-point safety is made. Do not close F01 based only on the current symlink checks.

## REQUIRED REMEDIATION

1. Replace persisted absolute staging/final paths with validated relative components/opaque IDs; derive locations only beneath a pinned Work root.
2. POSIX: open and retain the Sandbox root and Work directory descriptors; traverse each component relative to the parent descriptor with no-follow semantics; verify object type/device/inode with `fstat`; perform create/open/link/unlink/rename operations relative to pinned descriptors.
3. Windows: implement a native handle-based backend using CreateFileW with explicit reparse-point handling, inspect file attributes/reparse tags from handles, and ensure each child open is anchored to a verified parent handle. Do not claim that pathname checks or `Path.is_junction()` alone close races.
4. If a platform backend cannot provide the required guarantees, fail closed for upload operations on that platform until it is implemented and independently verified.
5. Add adversarial tests for Sandbox-root links, Work-root links, nested symlinks/junctions, reparse points, cross-Work traversal, persisted-path tampering, parent replacement races, and no-replace promotion under concurrent mutation.
6. Execute the full component suite and native Windows/Linux adversarial suites on the exact candidate SHA; obtain independent security review.

## VERIFY / LIMITATIONS

- This is a source audit and remediation specification, not an implementation or acceptance report.
- No tests were executed as part of this audit.
- F01 remains OPEN / BLOCKED.
- F02, F03 and F04 remain open as recorded in the candidate PR.
- Candidate branch remains divergent from its base; no merge, registration, deployment, live upload, or release is authorized.
