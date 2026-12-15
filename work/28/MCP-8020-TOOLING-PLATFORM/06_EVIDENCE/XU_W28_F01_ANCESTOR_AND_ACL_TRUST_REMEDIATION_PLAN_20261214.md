# Work 28 — F01 ancestor-chain and effective-ACL trust remediation plan

**Date:** 2026-12-14 (GMT+07:00)  
**Classification:** SOURCE-TRACED REMEDIATION PLAN / NOT IMPLEMENTED / NOT ACCEPTED  
**Canonical candidate source:** `04_CODE/sandbox_upload_fs_backend_posix_v1.py` blob `684e5f4ce8110f938ef9c315333ff2c87edb1d8d`; `04_CODE/sandbox_upload_posix_adapter_v1.py` blob `9798f2e038b9f17f759c39c7dd123325355a1f9c`.

## 1. Confirmed source boundary

The POSIX backend opens the configured absolute Sandbox root component-by-component with `O_NOFOLLOW`, but `_open_absolute_directory()` closes each parent descriptor as it advances. The backend retains only the final root descriptor and its device/inode identity. It therefore does not retain an inspectable parent chain for later detection of ancestor rename/replacement.

The trust predicate `_verify_trusted_directory()` checks directory type, effective-UID ownership and group/other write mode bits (`0o022`). It does not inspect POSIX ACL entries, named-user/named-group grants, default ACL inheritance or effective access after ACL evaluation. Mode-bit checks alone cannot establish the full effective access policy.

The adapter's `lock_upload(lock_directory_fd, upload_id)` accepts a caller-supplied descriptor. It checks owner/mode on that descriptor and verifies a lock-file identity, but the descriptor is not cryptographically or structurally bound to a lock-root captured by trusted adapter construction. The module docstring itself leaves root and lock-root protection as a deployment precondition.

These are trust-boundary gaps, not evidence of an observed exploit. No production Sandbox root or lock root was provisioned or modified.

## 2. Required design before implementation

### 2.1 Retained and revalidated ancestor chain

A trusted root constructor should:
1. Start from the filesystem root descriptor and open every path component with no-follow semantics.
2. Retain a descriptor and immutable device/inode identity for every ancestor and the final Sandbox root.
3. Retain each parent descriptor plus the child component name used to open the next descriptor.
4. Before each security-sensitive operation, compare each retained descriptor's current identity with its recorded identity and use no-follow `statat`-equivalent lookup through the retained parent descriptor to prove the named child still resolves to the same object.
5. Fail closed on missing, replaced, renamed or inaccessible ancestors; never fall back to string-path reopening.
6. Close the entire descriptor chain atomically on adapter shutdown/error.

An open descriptor pins an object, but by itself does not prove that the configured pathname still names that object. Both descriptor identity and parent/name binding must be checked.

### 2.2 Effective ACL policy

Do not claim ACL safety from `st_mode` alone. The implementation must choose and document one supported strategy:
- use a maintained platform ACL library/API to enumerate access ACL and default ACL entries and evaluate named-user/group grants for the service identity and all relevant groups; or
- provision the root through a trusted external installer that sets a documented ACL profile, then verify the complete ACL profile at runtime using an authoritative ACL API.

If ACL inspection is unavailable, malformed, unsupported or ambiguous, fail closed. Record the service UID, supplementary groups, owner, mode, access ACL and default ACL fingerprint in a protected provisioning attestation. Runtime must reject drift from the approved profile. The attestation itself must be protected from the same untrusted principal as the Sandbox root.

Do not assume a root-owned directory is safe if an ACL grants an untrusted principal write, delete-child or rename-equivalent access through a writable parent.

### 2.3 Bind lock root to trusted construction

The trusted adapter constructor must receive both Sandbox root and dedicated lock root. It must open, validate and retain the lock-root ancestor chain itself. Remove public operation parameters that accept arbitrary lock directory descriptors. Lock operations should resolve their lock-root descriptor internally from the trusted adapter instance and bind the lock namespace to the upload ID. Root and lock-root must be distinct approved objects with separately verified identities and ACL profiles.

### 2.4 Provisioning and deployment boundary

Root and lock-root provisioning is an explicit privileged deployment action. It is not part of unit tests and is not authorized by this plan. The service must refuse startup when the root, lock root, ancestor chain, ACL profile or attestation is missing or mismatched. Do not auto-create production roots or silently repair permissions at runtime.

## 3. Required adversarial test matrix

| Test | Expected result |
|---|---|
| Replace an ancestor name after construction | Next operation fails closed; no string-path fallback |
| Rename the Sandbox root while descriptor remains open | Parent/name identity check fails |
| Replace lock-root path with a different directory | Lock operation fails closed |
| Pass a descriptor for an attacker-controlled lock directory | Impossible through public adapter API; legacy entry point rejected |
| Named-user ACL grants write to untrusted UID despite restrictive mode | Startup/operation rejected |
| Named-group ACL grants write through supplementary group | Startup/operation rejected |
| Default ACL grants write on newly created Work/staging descendants | Startup/operation rejected |
| ACL inspection tool/API unavailable or malformed | Fail closed |
| Parent is writable by an untrusted principal | Root rejected unless explicitly protected by a separately verified sticky/ownership policy; no generic bypass |
| ACL/profile changes after startup | Runtime revalidation detects drift and blocks mutation |
| Symlink inserted in any ancestor or leaf | No-follow open rejects it |
| Lock root and content root resolve to same inode | Startup rejected |
| Two processes contend for one upload lock | Exactly one critical section at a time; no lock-file unlink/split |

Tests must use isolated temporary fixtures and controlled ACL-capable CI runners. Tests that require Windows native ACL/handle semantics are separate and must not be represented by POSIX CI.

## 4. Exit criteria for F01

- Retained ancestor chain implemented and race-tested.
- Effective ACL strategy implemented with fail-closed behavior and test fixtures for named users/groups/default ACLs.
- Lock root captured and validated by trusted adapter construction; arbitrary lock FD injection removed.
- Content root and lock root are distinct and independently attested.
- Lifecycle service proven to use only the approved adapter for BEGIN, CHUNK, FINALIZE, ABORT and recovery.
- Independent security review and native Windows backend/ACL design completed.
- Deployment provisioning remains separate, explicitly authorized and evidenced.

## 5. Status

**F01 remains BLOCKED.** This is a remediation plan only; no code changes, ACL changes, root provisioning or runtime activation were made. F02 remains PARTIAL / NOT VERIFIED; F03 remains BLOCKED / DESIGN ONLY; F04 remains BLOCKED. Execution Gate CLOSED; Release NOT RELEASED.
