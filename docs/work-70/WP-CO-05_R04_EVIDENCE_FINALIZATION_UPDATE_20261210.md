# WP-CO-05 R-04 — Evidence Root and File Finalization Update

Date: 2026-12-10
Scope: evidence-root preflight hardening and handle-based evidence finalization.
Status: SOURCE ADDED; HOSTED CI #174 SUCCESS ON WINDOWS AND UBUNTU; NATIVE WINDOWS ACCEPTANCE NOT RUN.

## Evidence root hardening

Updated `execution_host/r04_evidence_root.py`:
- `expected_volume_serial` is now mandatory and must be a positive integer; no implicit "any volume" mode remains.
- The volume filesystem is queried and must be NTFS.
- Every opened path component below the volume root must be SYSTEM-owned with a present protected DACL, in addition to existing no-follow handle traversal, volume/file identity checks and W14/worker no-write checks.
- The broker token must pass the existing impersonation-token type/level validation and effective add-file/add-subdirectory access checks; it is also denied FILE_WRITE_EA, FILE_DELETE_CHILD, FILE_WRITE_ATTRIBUTES, DELETE, WRITE_DAC and WRITE_OWNER.
- Invalid root paths are normalized to the public `EvidenceRootError` contract.

Code commits:
- path-error normalization: `7440f4f0eacaf77184642156e463ea54df2737ba`
- NTFS, mandatory volume identity and protected ancestor owner/DACL: `f85df2037d083fe13e77ea668b9b1345c618774b`
- updated tests with mandatory volume identity: `0023ea50d035d9f8d392c1b7e72e34b9ab15e8a5`
- corrected token guard test inputs: `fcb0f034e7e61a6f9754d216cfadb58a991347ed`

A further source hardening commit, `c052cea99a1748796136a1d306e6307d3f2113c5`, added explicit negative AccessCheck assertions for excessive Broker namespace rights and makes the root lease wrapper irreversibly closed even if handle cleanup reports an error. Workflow #177 / run `48457514260` completed SUCCESS on Windows and Ubuntu after this change. Windows also passed the JUnit synthetic-gate checks and runner wiring checks; the native LocalSystem acceptance cases remain skipped.

## Evidence file finalization

Updated `execution_host/r04_evidence_writer.py`:
- Creation now requests FILE_READ_DATA on the same exclusive file HANDLE.
- Added `finalize_evidence_file_handle()`: FlushFileBuffers, query file size and FileIdInfo by HANDLE, read/hash bytes by that same HANDLE, verify SYSTEM owner and protected DACL, restore the file pointer to EOF, and return an `EvidenceFileReceipt` containing volume serial, file ID, size, SHA-256, owner SID and protected-DACL status.
- No file is reopened by path during finalization.

Code commit: `334f7527dd9465bc2aabf7e5d6dbb33246675d91`.
Test commit: `3bc2f424891ff89c64a519e8a5915be0b3a6a251`.

## CI evidence and corrections

- Workflow #169 / run `48456690065` passed on Ubuntu and Windows after the API error normalization. This run predates the later mandatory-volume and file-finalization changes.
- Workflow #170 / run `48456874154` failed because test callers had not yet been updated to pass the newly mandatory expected volume identity. Failure was test-call wiring; no relaxation to the mandatory identity check was made.
- Workflow #174 / run `48457131057` completed SUCCESS on both Windows and Ubuntu for commit `fcb0f034e7e61a6f9754d216cfadb58a991347ed`. Windows pytest: 141 passed, 9 skipped; Ubuntu pytest: 140 passed, 10 skipped. Windows also passed PowerShell parsing, runner/JUnit wiring and all nine synthetic JUnit gate scenarios. The test command included runtime manifest, evidence writer (including finalizer guard tests), and evidence root suites. LocalSystem-only native acceptance tests remained skipped; hosted Windows is not the target LocalSystem Win10 environment.

## Important limitations

- Expected volume serial is still supplied as a function argument. It is not yet bound to an authenticated signed machine policy or hardware/service provisioning.
- SYSTEM owner + protected DACL checks are not equivalent to exact ACE matrix verification. The exact allow/deny ACE profile and effective rights on every ancestor remain to be compared to approved policy.
- Caller-supplied token handles are not authenticated to process identities; token factory, IPC, SID binding and provenance remain absent.
- The writer accepts raw handle integers and security descriptor bytes. No opaque verifier-issued capability links the root verifier to the writer.
- Finalization verifies SYSTEM owner and protected-DACL status, not exact approved ACEs. It does not yet create/atomically finalize a durable signed run manifest or implement crash-recovery semantics.
- No LocalSystem-native NtCreateFile, AccessCheck, FlushFileBuffers or ReadFile acceptance has been executed on target Windows 10 build 19045.
- The LocalSystem runner remains unmodified and must not invoke these new modules yet.

## Gate

- Evidence root verifier: SOURCE HARDENED / NATIVE NOT VERIFIED.
- Evidence writer/finalizer: SOURCE ADDED / NATIVE NOT VERIFIED.
- CI #174: SUCCESS / 141 passed, 9 skipped Windows; 140 passed, 10 skipped Ubuntu.
- CI #177: SUCCESS on Windows and Ubuntu after broker-rights hardening; Windows JUnit/runner wiring checks also SUCCESS. The hosted test suite does not execute native LocalSystem-only tests.
- Trusted machine policy and token provenance: BLOCKED.
- Privileged runner integration: NOT STARTED.
- R-04: BLOCKED / NOT PASS.
- W14 HTTP 503 remains; G1 remains CLOSED.
