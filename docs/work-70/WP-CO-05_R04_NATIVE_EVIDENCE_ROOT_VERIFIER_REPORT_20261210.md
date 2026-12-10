# WP-CO-05 R-04 — Native Evidence Root Verifier Source Report

Date: 2026-12-10
Status: SOURCE ADDED; NATIVE EXECUTION NOT RUN; R-04 BLOCKED.

## Added source

- `execution_host/r04_evidence_root.py`
- `tests/test_w14_r04_evidence_root.py`

The verifier:
1. Requires three distinct broker, W14 and worker impersonation-token handles.
2. Parses a fixed local-drive path using the existing strict path parser.
3. Opens the volume root and each path component relative to the previous directory HANDLE, with no-follow/reparse protections inherited from the ancestor-walker primitives.
4. Verifies directory type, non-reparse status, stable volume serial and non-empty file identity.
5. Runs effective-access checks to deny W14 and worker namespace mutation rights on the volume root and every descendant ancestor.
6. Requires the evidence-root leaf owner to be SYSTEM, a non-null DACL and a protected DACL.
7. Requires the broker impersonation token to have add-file and add-subdirectory rights on the evidence-root leaf.
8. Returns a `VerifiedEvidenceRoot` lease object that retains the ancestor chain until closed; exposes the leaf HANDLE and captured volume/file identity.

A follow-up hardening commit explicitly validates that the broker token is an impersonation token and checks W14/worker mutation rights on the volume root as well as child ancestors:
- Initial module commit: `4e83ee581776343b1d63873509fde68d7a9c7d59`
- Test commit: `988cdb9ecb2a356a10b2d31a62056af10e111c8e`
- Hardening commit: `04152b1a4c8cbdad76d97ecc630464badcb4c23a`

## Security limitations — not production-ready

- Broker/W14/worker token handles are supplied by the caller. This module does not authenticate token provenance, process identity, token restrictions or SID binding. The trusted broker IPC/token factory is still absent.
- Only the leaf's owner and protected-DACL bit are checked. The verifier does not yet compare the exact approved evidence-root DACL/ACE matrix or verify owner/DACL policy on every ancestor.
- The volume root and ancestors are pinned, but the policy's expected volume identity is optional in this source version; production policy must require and authenticate it.
- The module uses existing ancestor-walker internal helpers; those have not been executed under LocalSystem on target Windows 10 build 19045.
- No file-finalization, FlushFileBuffers, post-create handle ACL verification, file ID capture, hash manifest, or crash-recovery protocol is integrated.
- The writer and verifier are not yet joined through an opaque verifier-owned capability boundary; Python callers can still pass raw integer handles and descriptor bytes.
- No native Windows call was run in this turn.

## Tests and CI

Tests cover distinct token-handle guards, SYSTEM owner-profile restriction, non-Windows fail-closed behavior and path rejection. Native AccessCheck, ACL and handle-walk paths are not exercised by hosted test runs unless executed on the dedicated LocalSystem Win10 acceptance target.

The source files were fetched back from the PR branch for content verification. Workflow status must be checked separately; no PASS is inferred from source creation.

## Remaining

1. Define and implement authenticated token provenance/IPC.
2. Require expected volume identity from authenticated machine policy.
3. Verify owner, protected DACL and exact effective-rights matrix on every ancestor and leaf.
4. Make verifier return an opaque, non-caller-constructible lease/capability consumed by the writer.
5. Add post-create handle checks, flush/finalize/hash and durable evidence manifest.
6. Reorder privileged runner so all policy/runtime/evidence preflight succeeds before any file creation or process invocation.
7. Run hosted CI and inspect logs; separately run native acceptance on isolated Win10 build 19045 under an already-authorized LocalSystem process.

## Gate

- Evidence Root Verifier: SOURCE ADDED / NOT NATIVE-VERIFIED.
- Evidence Writer: SOURCE ADDED / NOT NATIVE-VERIFIED.
- Runtime Manifest Verifier: SOURCE ADDED / NOT CI-VERIFIED.
- R-04: BLOCKED / NOT PASS.
- W14 HTTP 503: RETAINED.
- G1: CLOSED.
