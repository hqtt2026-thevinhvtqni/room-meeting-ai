# WP-CO-05 R-04 — Runtime Manifest Verifier Source Implementation Report

Date: 2026-12-10
Scope: deterministic, non-privileged manifest/inventory verifier and tests.
Status: SOURCE ADDED; EXECUTION/CI EVIDENCE NOT YET AVAILABLE.

## Changes

### `execution_host/r04_runtime_manifest.py`

Added a standard-library-only module with:
- exact raw-byte signature verification callback invoked before JSON parsing;
- allowlisted signer ID enforcement supplied by a trusted policy adapter;
- strict schema and field allowlists;
- canonical relative-path checks (traversal, absolute paths, ADS, ambiguous separators, reserved names, trailing dot/space);
- duplicate case-insensitive path rejection;
- SHA-256/size manifest entry validation;
- exact runtime file inventory comparison;
- path-based staging-tree checks for symlinks/reparse-like entries, non-regular files and hard links;
- streaming SHA-256 and size verification.

Security boundary: this is a deterministic test/staging primitive, NOT a privileged runtime verifier. The callback and signer allowlist are parameters and therefore are not themselves a machine trust anchor. The path-based inventory walk has TOCTOU exposure and does not pin handles. Do not call this module from a LocalSystem runner as proof of runtime trust.

### `tests/test_w14_r04_runtime_manifest.py`

Added tests covering:
- signature callback sees exact raw bytes before malformed JSON is parsed;
- missing trust policy and unapproved signer;
- unsafe paths, duplicate case-folded paths and unknown schema fields;
- exact inventory pass;
- extra/missing/modified file rejection;
- symlink rejection where the test identity supports symlink creation.

## Verification

- Both files were fetched back from the PR branch and their blob IDs verified.
- Implementation commit: `1c5177d9025a9cb465798b5410e1e7c28926b7d0`.
- Test commit: `5d659d3df32b8ebfbe892cb14217c63094023bbf`.
- No workflow runs were returned for the test commit at review time.
- No local pytest execution was performed in this environment.
- Therefore tests are ADDED, not PASS.

## Remaining work

1. Add a trusted machine-policy adapter backed by an independently provisioned trust anchor. No key/certificate/path has been invented.
2. Add signed manifest fixture generation only for non-privileged tests; ensure production runner cannot select test keys or verifier.
3. Add native handle-relative runtime root and file verification, including pinned handles and no-follow traversal.
4. Implement protected evidence root validation and handle-relative exclusive writer.
5. Rewrite runner preflight ordering; no caller-selected Python/evidence paths, no transcript or child process before verification.
6. Run hosted Windows/Ubuntu CI and inspect job logs.
7. Only after independent source review and approved provisioning, consider native Win10 build 19045 acceptance.

## Status

- Deterministic verifier source: ADDED.
- Regression tests: ADDED, NOT RUN.
- Hosted CI: NO RUN EVIDENCE.
- Trusted machine policy / trust anchor: BLOCKED.
- Native handle validation: NOT STARTED.
- Evidence root verifier/writer: NOT STARTED.
- Privileged runner rewrite: NOT STARTED.
- Native B2b.5: BLOCKED / NOT RUN.
- R-04: BLOCKED / NOT PASS.
- W14 HTTP 503 / G1: CLOSED.
