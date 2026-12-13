# Work 28 F01 — POSIX ancestry, lock-root provenance and Windows backend gap audit
Date: 2026-12-14 (GMT+07:00)
Owner: Co — End-to-end Technical Delivery Owner / Lead Implementer
Status: STATIC SOURCE READBACK ONLY / NO PATCH / NO OS ACTION / NO TEST EXECUTION
Sources read from Work 28 Sandbox:
- `04_CODE/sandbox_upload_fs_backend_posix_v1.py`
- `04_CODE/sandbox_upload_posix_adapter_v1.py`
- `03_ARCHITECTURE/KA_W28_F01_REMEDIATION_WORK_PACKAGE_V1_20261208.md`
- `03_ARCHITECTURE/KA_W28_F01_DEDICATED_UPLOAD_ROOT_PROVISIONING_SPEC_20261129.md`

## 1. POSIX root ancestry — HIGH / OPEN

Observed implementation:
- `_open_absolute_directory()` walks from `/` using `O_DIRECTORY | O_NOFOLLOW`, which rejects symlink components during that walk.
- It closes each prior ancestor descriptor as it advances; only the final root descriptor is retained.
- `PosixHandleBackend.__init__()` checks ownership and group/other write mode bits only on the final root via `_verify_trusted_directory`.
- No deployment-supplied trust policy, allowed-owner set, ancestor ACL/effective-access inspection, sticky-directory exception policy, or retained ancestor identity chain is present in the inspected source.
- `os.path.abspath(sandbox_root)` is applied before the handle walk; this normalizes the configured string but is not a substitute for a deployment-approved root identity/provenance record.

Security consequence:
- No-follow component opening reduces symlink traversal risk but does not prove that an untrusted principal cannot rename/reparent an ancestor or replace the namespace around the retained root.
- Final-root mode/owner checks do not prove ancestor write authority or named ACL grants.
- Root identity alone is insufficient to satisfy the F01 namespace protection contract.

Required correction:
- Require an explicit deployment policy and fail startup if absent.
- Open and retain the full ancestor chain from volume/root to dedicated upload root; capture device/inode, owner, mode, ACL/effective access and permitted administrative writers for each component.
- Verify root and every parent against the policy; revalidate identities and approved parent relationship at startup/recovery.
- If platform ACL inspection is unsupported, deny backend startup; do not downgrade to mode-bit-only checks.

## 2. Lock-root provenance — HIGH / OPEN

Observed implementation:
- `PosixWorkHandle.lock_upload(lock_directory_fd, upload_id)` accepts a caller-supplied directory descriptor.
- It checks that the opened directory is owned by the effective service UID and has no group/other write bits.
- It does not establish that this descriptor is the specifically provisioned lock root, that it is distinct from the content root, or that its ancestors are protected.
- The method's own documentation says the caller must supply a separately provisioned trusted lock directory; the adapter constructor does not open or validate that lock-root provenance.
- The persistent lock-file O_EXCL/fsync/inode/flock sequence is a useful candidate improvement, but cannot establish trust in the directory namespace itself.

Security consequence:
- A safe lock-file protocol can still serialize on an attacker-controlled or replaceable directory. F01 requires trusted lock-root provenance, not merely a well-formed fd.

Required correction:
- Make lock-root an explicit deployment setting distinct from upload content root.
- Open/retain and validate its full ancestor chain during adapter construction under the same deployment policy.
- Do not accept arbitrary caller-provided fd as proof of trusted lock-root identity.
- Prove lock-root is not beneath a user-writable content subtree; deny startup on mismatch.

## 3. Filesystem operation gap

Observed:
- Backend exposes both `unlink_file(parent_fd, name)`, which performs no-follow stat followed by unlink by name, and adapter exposes `unlink_regular(parent_fd, leaf, expected_identity)`, which compares device/inode before unlink and fsyncs the parent.
- The weaker `unlink_file` API has no expected-identity argument. Its check-then-unlink sequence does not bind the unlink to the object identity observed by stat.
- Lifecycle integration/call-site audit is still required to prove all cleanup/recovery paths exclusively use exact-identity operations.

Required correction:
- Remove or make unavailable the identity-free unlink API for lifecycle callers.
- Require expected device/inode on every cleanup unlink, verify the named entry immediately before unlink, and flush the parent after removal.
- Inventory every BEGIN/CHUNK/FINALIZE/ABORT/RECOVERY callsite and prove backend-only filesystem access.

## 4. Native Windows backend — ABSENT IN INSPECTED SANDBOX INVENTORY

- Work 28 Sandbox inventory contains `sandbox_upload_fs_backend_posix_v1.py` and the POSIX adapter; no Windows handle-relative upload backend file was present in the inspected `04_CODE/` inventory.
- Windows upload cannot be enabled using pathlib, realpath, is_symlink, repeated pathname ACL checks, or a second check-then-open sequence.
- Required implementation is native retained-handle/RootDirectory-relative operations with reparse-point rejection, stable volume/file identity, DACL/effective-access validation and protected ancestor namespace.
- Native Windows adversarial race tests must execute on a disposable Windows runner with external sentinels.

## 5. No OS provisioning or runtime activation

The provisioning specification explicitly requires an approved dedicated root path, service identity, ancestor ACL/DACL evidence, backup/rollback and runtime provenance. None was supplied or executed in this checkpoint.
- No directory was created.
- No ACL/DACL was queried or changed on Vinh's PC.
- No service identity or process configuration was changed.
- No root/lock-root was provisioned.
- No Windows backend or runtime upload capability was enabled.

## 6. Acceptance tests required

Add executable tests for:
1. Untrusted writable ancestor and named ACL grant → backend unavailable.
2. Ancestor rename/reparent and root replacement races → fail closed; external sentinel unchanged.
3. Lock-root same-as-content-root, nested-under-content-root, wrong owner and writable ancestor → backend unavailable.
4. Caller-supplied arbitrary lock fd cannot bypass configured lock-root identity.
5. Lock-root replacement during concurrent lock acquisition → all participants fail closed without split-brain serialization.
6. Identity-free unlink API is not reachable from lifecycle; replacement inode is never removed by stale identity.
7. Full lifecycle callsite tracing proves every filesystem operation uses the approved adapter.
8. Native Windows reparse/junction/root replacement/DACL and finalize/recovery/abort races on exact source SHA.

## 7. Disposition

- F01: BLOCKED / NOT IMPLEMENTED / NOT APPROVED FOR OS CHANGES.
- POSIX backend: isolated prototype; ancestry and lock-root trust policy incomplete.
- Windows backend: absent from inspected Sandbox code inventory; upload must remain disabled.
- F02: PARTIAL / NOT VERIFIED; separate HIGH BEGIN orphan finding remains OPEN.
- F03/F04: BLOCKED per canonical source gap audit.
- No compile, pytest, adversarial test, Core call, MCP runtime call, Windows execution, CI, deployment or independent review was performed.
- Work 28 remains ACTIVE / INTEGRATION BLOCKED / NOT RELEASED; Execution Gate CLOSED.

This is a bounded source/design audit, not implementation, security approval, test PASS or product acceptance.
