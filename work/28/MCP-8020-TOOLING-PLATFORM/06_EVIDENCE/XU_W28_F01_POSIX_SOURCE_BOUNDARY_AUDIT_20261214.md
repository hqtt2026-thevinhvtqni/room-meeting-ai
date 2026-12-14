# W28 F01 — POSIX Source Boundary Audit
Date: 2026-12-14 (GMT+07:00)
Reviewer: Xu
Scope: isolated candidate files in PR #108; static source inspection only
Candidate branch: xu/w28-f02-integration-candidate-20261214
Candidate head at audit start: ad0d657cfb6cb51bc2cf9e70eb006cd2a39ead85
Disposition: F01 BLOCKED — NOT A DEPLOYMENT OR SECURITY ACCEPTANCE

## 1. Files inspected
- 04_CODE/sandbox_upload_fs_backend_posix_v1.py
- 04_CODE/sandbox_upload_posix_adapter_v1.py
- 03_ARCHITECTURE/KA_W28_F01_DEDICATED_UPLOAD_ROOT_PROVISIONING_SPEC_20261129.md
- 03_ARCHITECTURE/KA_W28_F01_REMEDIATION_WORK_PACKAGE_V1_20261208.md

## 2. Confirmed source-level gaps

### F01-POSIX-01 — ancestor trust chain is not retained or validated
`_open_absolute_directory()` walks from `/` using no-follow directory opens, but closes each parent descriptor as it advances. The constructor subsequently validates only the final root descriptor through `_verify_trusted_directory()`. No retained ancestor identity/owner/mode/ACL/effective-access chain is available for startup/recovery revalidation. This does not prove that the root's namespace parents cannot be renamed/reparented by an untrusted principal.

### F01-POSIX-02 — mode-bit check is not effective-access/ACL proof
`_verify_trusted_directory()` checks service-account ownership and rejects group/other write bits. It does not inspect POSIX ACL entries, named-user/group grants, inherited/default ACL policy, sticky-directory exceptions, or effective access of denied principals. A permissive ACL can therefore remain outside the current check. The remediation specification correctly requires an ACL inspector and fail-closed behavior when unavailable.

### F01-POSIX-03 — lock-root provenance is caller asserted
The adapter exposes `lock_upload(lock_directory_fd, upload_id)` and validates only the supplied descriptor's directory type, owner and mode. It does not bind the descriptor to a separately provisioned lock-root identity captured by trusted adapter construction, nor prove its parent ancestry or separation from the content root. The unused local `created` flag does not establish provenance. A caller-supplied descriptor is not itself evidence that the lock namespace is trusted.

### F01-POSIX-04 — runtime integration is absent
The prototype remains isolated and is not wired into the upload lifecycle service. No evidence proves BEGIN/CHUNK/FINALIZE/ABORT/recovery all use this backend or its lock primitive.

## 3. Required remediation before F01 review
1. Introduce an explicit deployment policy object: approved root and lock-root identities, trusted owner IDs, permitted ancestor write authorities, ACL inspector capability, and platform capability requirements. Missing/invalid policy must fail closed.
2. Open and retain the full ancestor descriptor chain; record each component's device/inode, owner, mode, ACL/effective-access evidence and no-follow status. Revalidate the chain at startup/recovery and fail closed on identity or relationship ambiguity.
3. Bind the lock-root inside trusted adapter construction; verify it is a distinct approved directory outside any user-writable content subtree. Do not accept an arbitrary fd as proof of trust.
4. Add adversarial tests for named ACL grants, writable ancestor, root/lock-root rename or replacement, lock-root substitution, and multiprocess serialization.
5. Prove every lifecycle operation uses the same approved adapter/backend.
6. Run the exact candidate on a supported POSIX filesystem with ACL tooling and external sentinels; independently review results. Windows remains disabled until a native handle-relative backend and native race suite exist.

## 4. Test/evidence classification
- Static source inspection: DONE for the two listed candidate modules.
- Runtime POSIX adversarial tests: NOT RUN in this audit.
- ACL/effective-access validation: NOT RUN.
- Root/lock-root provisioning: NOT AUTHORIZED / NOT DONE.
- Native Windows backend and tests: NOT IMPLEMENTED / NOT RUN.
- Independent Ka/An review: NOT RECORDED for this exact candidate head.

## 5. Decision
Do not mark F01 PASS, do not enable uploads, and do not provision or mutate OS roots/ACLs based on this audit. F01 remains BLOCKED. PR #108 remains draft/review-only; Execution Gate CLOSED; release NOT_RELEASED.
