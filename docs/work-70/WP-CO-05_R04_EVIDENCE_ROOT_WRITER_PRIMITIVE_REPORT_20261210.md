# WP-CO-05 R-04 — Evidence Root Writer Primitive Report

Date: 2026-12-10
Status: SOURCE ADDED; NOT INTEGRATED; NOT ACCEPTANCE-PASSED.

## Added

- `execution_host/r04_evidence_writer.py`
- `tests/test_w14_r04_evidence_writer.py`

The primitive accepts an already-pinned parent directory HANDLE, one canonical leaf name, and a security descriptor supplied by a trusted policy adapter. It calls native `NtCreateFile` with:
- `OBJECT_ATTRIBUTES.RootDirectory` set to the parent HANDLE;
- `OBJ_DONT_REPARSE`;
- `FILE_CREATE` (create-new semantics; existing names are not replaced);
- `FILE_NON_DIRECTORY_FILE`;
- an explicit security descriptor at object creation;
- a restricted share mode that does not grant delete sharing.

The helper rejects non-canonical leaf names, missing parent handles and missing security descriptors. The tests cover those contracts and the non-Windows fail-closed path.

## Critical security boundary

This is a low-level creation primitive, not an Evidence Root Verifier. It does not prove that:
- the supplied HANDLE is a real directory, belongs to the approved volume, or is rooted beneath a trusted ancestor chain;
- the HANDLE's owner/DACL/effective access is acceptable;
- the security descriptor came from authenticated machine policy or encodes the approved DACL;
- the caller is the approved broker process;
- the file handle is correctly finalized, flushed, hashed, and included in a signed evidence manifest.

The module's public Python API cannot itself prevent an untrusted caller from passing a forged integer handle or untrusted descriptor. Production integration MUST only accept opaque descriptors returned by a native verifier in a trusted process boundary, and must retain the pinned root handle until all evidence handles are closed and finalized.

The use of `NtCreateFile` and the supplied security descriptor has not been exercised on Windows in this turn. No LocalSystem execution is authorized or implied.

## Commits

- Runtime manifest module: `1c5177d9025a9cb465798b5410e1e7c28926b7d0`
- Runtime manifest tests: `5d659d3df32b8ebfbe892cb14217c63094023bbf`
- Evidence writer module: `fb64ed201fea193a3ac2edc063992632b38eeeb5`
- Evidence writer tests: `11f72b0539ccd9ed9541cf83ffe1212f54852ff4`

Files were written to PR #100 branch. CI workflow evidence has not been returned for these commits; tests are ADDED, NOT RUN.

## Next required implementation

1. Implement native Evidence Root Verifier: open volume root and each ancestor by HANDLE, reject reparse points, verify volume/file IDs, owner, protected DACL and effective rights for broker/W14/worker.
2. Return a verifier-owned pinned-root descriptor, not a caller-provided path or raw handle integer.
3. Bind exclusive file creation to that descriptor and a machine-policy-derived security descriptor; validate created file owner/DACL by handle.
4. Add finalization: flush, close, hash by handle, record file ID/size/hash, then finalize the run manifest.
5. Rework privileged runner so no directory creation, transcript, caller-selected interpreter, or child process occurs before machine policy, runtime, evidence root, OS identity and source preflight all pass.
6. Run hosted CI and inspect actual job results; then separately run guarded native tests on isolated Win10 build 19045 under an already-authorized LocalSystem process.

## Gate

R-04 remains BLOCKED. W14 remains HTTP 503. G1 remains CLOSED.
