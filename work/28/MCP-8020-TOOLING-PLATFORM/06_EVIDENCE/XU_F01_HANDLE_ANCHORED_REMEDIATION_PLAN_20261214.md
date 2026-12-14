# Work 28 — F01 handle-anchored remediation plan

- Date: 2026-12-14
- Status: DESIGN PLAN / NOT IMPLEMENTED / NOT TESTED
- Candidate: PR #78, branch `xu/w28-f02-tests-20261124`
- Current candidate head before this plan: `bcdea63db66041b07ae39836d7e154c87dc7a3bf`
- Execution Gate: CLOSED

## 1. Design decision

Do not attempt to close F01 by adding more `Path.is_symlink()`, `resolve()`, `commonpath()`, or repeated pathname checks. Those checks do not bind the later operation to the object that was checked.

Introduce a platform-specific filesystem boundary with a narrow interface. The upload service must not perform filesystem I/O using persisted absolute paths or independently reconstructed pathnames.

The service must fail closed on a platform when the required backend is unavailable. A partially implemented backend must not silently fall back to pathname operations.

## 2. Storage schema migration

Current session rows persist absolute `staging_path` and `final_path`. Replace them in a versioned migration with:
- `sandbox_root_id` or configured root identity;
- validated `sandbox_work_id`;
- `staging_name` (opaque upload-ID-derived basename only);
- `destination_parts` (validated relative POSIX segments, stored in a canonical encoding);
- schema version and migration/audit metadata.

Never accept absolute paths, drive prefixes, UNC paths, separators inside a basename, dot segments, or caller-supplied opaque IDs. Existing rows with absolute paths must be migrated only after independently verifying their containment and object identity; ambiguous rows are BLOCKED and quarantined for review, not auto-rewritten.

## 3. Filesystem backend contract

Proposed interface (names illustrative; exact API is implementation work):
- `open_sandbox_root(configured_root)` — open and pin the configured root; verify expected object type and platform policy.
- `open_work_root(root_handle, work_id, create)` — open/create one Work directory relative to the root handle, no-follow, verify directory identity/type.
- `open_child_dir(parent_handle, segment, create)` — open/create a single validated segment relative to a pinned parent.
- `create_exclusive(parent_handle, basename)` — create staging file with exclusive/no-follow semantics.
- `open_regular_file(parent_handle, basename, flags)` — reject links/reparse points and non-regular files after opening and inspecting the handle.
- `link_no_replace(source_parent, source_name, dest_parent, dest_name)` — atomic no-replace promotion relative to pinned directory handles.
- `unlink_child(parent_handle, basename)`, `truncate_open_file(file_handle, length)`, `enumerate_directory(dir_handle)`.
- All handles must have explicit ownership/close semantics; verify file identity/type after open, not only before open.

## 4. POSIX backend requirements

- Open root and each directory component with directory-only and no-follow flags where supported.
- Traverse with descriptor-relative operations (`openat`, `mkdirat`, `linkat`, `unlinkat`, `fstatat`) rather than path re-resolution.
- Use `fstat` on opened handles to verify directory/regular-file type and retain device/inode identity as needed.
- Do not follow symlinks in any component. Keep descriptors open across the complete operation that relies on them.
- Use descriptor-relative creation, promotion and cleanup. Do not return to absolute pathnames for the critical operation.
- Define and test behavior for mount points/filesystems and hard links; do not claim protection outside the guarantees actually implemented.

## 5. Windows backend requirements

- Use native Windows handles and explicit share/access flags; do not treat Python pathname checks as the security boundary.
- Open directories/files with a documented reparse-point policy, inspect attributes and reparse tags from the opened handle, and reject unsupported reparse types.
- Ensure child operations are anchored to a verified parent handle; a sequence of ordinary CreateFileW pathname opens is not sufficient unless the implementation proves parent-handle-relative semantics and race resistance.
- Use handle information to verify object type/identity and prevent unexpected directory/file substitution.
- Promotion must be atomic no-replace and handle/volume semantics must be documented.
- If the required parent-relative and reparse-safe semantics cannot be proven for the supported Windows API path, keep Windows upload disabled (fail closed) rather than falling back to pathname checks.

## 6. Upload-operation migration map

| Operation | Current risk | Required backend use |
|---|---|---|
| service startup | root is stored as resolved pathname | pin root handle and validate identity |
| Work root creation | resolve/check then mkdir by pathname | create/open Work relative to root handle |
| begin destination check | component walk then exists/create | traverse parents by handles; no-follow; exclusive final checks |
| staging creation | pathname os.open | create exclusively beneath pinned staging directory |
| chunk write | reopen absolute staging path | retain/reopen by pinned directory handle + opaque basename; verify regular file |
| startup reconciliation | persisted absolute paths and pathname enumeration | reconstruct from IDs; enumerate/open relative to pinned handles |
| finalize/recovery | pathname read/link/unlink | handle-relative read, no-replace promotion, cleanup |
| abort | pathname unlink | unlink relative to pinned staging directory |
| lock file | adjacent pathname with limited no-follow | lock object created/opened beneath pinned directory and identity-checked |

## 7. Adversarial test matrix

Required tests, separated by platform and exact candidate SHA:
1. Sandbox root itself is a symlink/reparse point.
2. Work root is a symlink/junction/reparse point.
3. Nested destination parent is a symlink/junction/reparse point.
4. Staging directory and staging entry are substituted after initial validation.
5. SQLite row is tampered with absolute path, traversal, wrong Work ID, or alternate staging basename.
6. Parent directory is renamed/replaced between validation and open/write/promote/unlink.
7. Concurrent destination creation during promotion; existing destination must never be overwritten.
8. Cross-Work traversal and sibling Work replacement.
9. Hard-link and mount/reparse edge cases consistent with the documented threat model.
10. Service restart with legacy schema and ambiguous rows; ambiguous rows remain BLOCKED.

Race tests must use synchronization barriers/hooks to force the relevant interleaving; timing-only sleeps are not acceptable evidence.

## 8. Delivery gates

- F01 implementation is complete only when every filesystem call site in the upload service uses the backend boundary.
- No direct `Path.exists/is_symlink/mkdir/iterdir`, `open(path)`, `os.link(path,path)`, or `Path.unlink()` may remain on untrusted/persisted upload paths in security-critical flows.
- Unit tests must run on the exact head SHA.
- Native Linux and Windows adversarial suites must run on their respective runners.
- Independent security review must inspect implementation and test evidence.
- Any unsupported platform fails closed.
- Do not merge, register, deploy, enable, or release before all gates and separate authorization.

## 9. Current evidence status

This file is a design plan only. No implementation was made by this plan; no tests were run; F01 remains OPEN / BLOCKED. The earlier audit `XU_F01_FILESYSTEM_CONTAINMENT_AUDIT_20261214.md` remains authoritative for the current source findings.
