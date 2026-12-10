# WP-CO-05 R-04 — Evidence Root Writer Handle Bridge

Date: 2026-12-10
Status: SOURCE + HOSTED CI PASS; NATIVE WINDOWS 10 ACCEPTANCE NOT RUN.

## Finding

The first Evidence Root verifier returned the leaf handle from the generic ancestor walker. That walker intentionally opens ancestor handles with read/control/traverse access only. Separately, the Evidence Writer requires a parent directory handle that has FILE_ADD_FILE access. A successful AccessCheck against the Broker impersonation token does not add rights to an already-open Windows HANDLE. Therefore the original handle could not be assumed usable for NtCreateFile child creation.

## Change

Added a second, handle-relative open of the already verified evidence-root leaf:
- Parent is the still-pinned verified ancestor HANDLE; leaf name is the exact parsed final path component.
- NtCreateFile uses FILE_OPEN, DIRECTORY_FILE, FILE_OPEN_REPARSE_POINT and OBJ_DONT_REPARSE.
- The requested access is limited to FILE_ADD_FILE, FILE_TRAVERSE, READ_CONTROL, FILE_READ_ATTRIBUTES, FILE_LIST_DIRECTORY and SYNCHRONIZE.
- Share mode permits read/write sharing but omits FILE_SHARE_DELETE, retaining rename/delete pinning while the handle is open.
- The newly opened handle's volume serial and 128-bit file ID must equal the already verified leaf identity; owner and protected-DACL checks are repeated on the new handle.
- VerifiedEvidenceRoot now owns both the original ancestor chain and the separate create-capable handle; close attempts both and makes the lease unusable before cleanup.

Code commit: `df5ce8a1cdea512fe34f0e16612aadfe56d0ae32`.
Test commit: `79a62dc3d639f28357c5b850ec1b6dbdbaf34289`.

## CI evidence

Workflow #181 / run `48458313069` completed SUCCESS:
- Windows hosted runner: 142 passed, 9 skipped.
- Ubuntu hosted runner: 141 passed, 10 skipped.
- Windows PowerShell runner parse, synthetic JUnit gate, and runner-wiring checks all passed.

These are hosted tests and contract/guard tests. The privileged native NtCreateFile open, impersonation behavior, AccessCheck, ACL semantics, and target filesystem behavior have not been executed under LocalSystem on Windows 10 build 19045.

## Remaining security boundaries

1. The API still exposes a raw integer HANDLE through `directory_handle`. Python callers can copy, misuse, or close it; this is not an opaque capability or authenticated broker IPC boundary.
2. The evidence-root verifier checks SYSTEM owner + protected non-null DACL, not exact approved ACEs. Broker positive/negative rights are checked on the leaf, but machine policy and exact DACL profile remain unapproved.
3. The three token HANDLE arguments are not authenticated to process identities or bound to an IPC peer; caller-controlled token handles remain outside the production trust contract.
4. The security descriptor passed to `create_exclusive_evidence_file` is still caller-supplied bytes and is not authenticated or validated against a machine policy.
5. Evidence finalization hashes and flushes through the same file HANDLE but does not remove the writer's ability to mutate/reopen the file after a receipt is returned. It is a point-in-time receipt, not proof of immutable evidence. A policy-approved post-write sealing/ownership transition and durable signed run-manifest design remain necessary.
6. Privileged runner still accepts caller-selected Python and evidence paths and performs writes/transcript before all trust preflight checks. It remains prohibited for LocalSystem invocation.

## Gate

- Evidence-root create-handle bridge: SOURCE COMPLETE / HOSTED CI PASS / NATIVE NOT VERIFIED.
- Evidence immutability: NOT ESTABLISHED.
- Machine trust policy, token provenance, exact DACL and authenticated descriptor: BLOCKED.
- Privileged runner integration: BLOCKED.
- R-04: BLOCKED / NOT PASS.
- W14 HTTP 503 and G1: CLOSED.
