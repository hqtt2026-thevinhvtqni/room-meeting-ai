# WP-CO-05 / R-04 — VI Build Journal: Task 4 Owner-Policy Capability Addendum

Date: 2026-12-10  
Task: B2b.5M — Authenticated Owner-Policy Capability & Path Grammar  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`

## 1. Baseline and source trace

Reviewed PR #100 branch head `b24edb767cb8606e084b263777f51843646b3343`, including:

- `execution_host/windows_ancestor_walker.py`
- `execution_host/r04_machine_policy_schema.py`
- `tests/test_w14_r04_windows_ancestor_walker.py`
- `tests/test_w14_r04_machine_policy_schema.py`
- Machine trust policy contract and trust-provider capability security review.

Important correction to the earlier owner finding: schema v1 already contains `acl_profiles[].owner_sid` and validates its SID syntax. The missing control is not the existence of an owner field. The missing controls are authenticated policy provenance, an unambiguous per-object-class/root owner-rule resolver, and runtime enforcement by the handle walker.

The walker obtains OWNER and DACL in `_verify_no_write_access()`, but does not compare the owner output. The walker accepts a caller-provided `worker_sid` and token HANDLE integers; it receives no authenticated policy capability. A leaf DACL profile check does not prove owner correctness for every ancestor.

The separate trust-provider review also establishes that a Python wrapper around an integer HANDLE is not an unforgeable boundary against arbitrary code already executing in the same process.

## 2. Source changes

Updated `execution_host/r04_machine_policy_schema.py` to apply the same conservative component allowlist as `parse_broker_root_path()`:

`[A-Za-z0-9][A-Za-z0-9._ -]{0,127}`

This closes the known schema acceptance/native parser rejection gap for Windows-invalid characters including `*`, `?`, double quote, `<`, `>`, and `|`. Existing checks for drive syntax, separators, traversal, reserved device names, trailing dot/space, and ASCII remain.

Added tests in `tests/test_w14_r04_machine_policy_schema.py` for:

- forbidden Windows component characters;
- reserved device names, trailing dot/space, leading dot/space, and component length;
- schema-accepted protected roots/interpreter/output roots being accepted by the native walker parser;
- schema rejection for invalid protected-root and output-root components.

Source commits:

- Schema grammar update: `b73d9c7a93c2926a7c24600db883f6ddd01c6fd6`
- Regression tests: `5aa8162aafb7d78b3cc9d0c2c2b42ef7f3549ef1`
- Corrected source-string escaping before verification: `b044a76d84b0d4a825e2faa5b91567b418eaee68`

## 3. Design artifact

Added:

`docs/work-70/WP-CO-05_R04_AUTHENTICATED_OWNER_POLICY_CAPABILITY_DESIGN_20261210.md`

The design specifies:
- the distinction between non-authoritative `MachinePolicyShape` and a future verified policy reference;
- a trust bootstrap sequence bound to independent machine provisioning;
- the limits of Python object encapsulation and the need for an OS-enforced Broker process/IPC boundary;
- versioned owner rules per filesystem object class and root role;
- a walker contract that does not accept caller-supplied SID/SDDL/policy dictionaries;
- same-handle owner/DACL query and Windows `EqualSid` comparison;
- independent owner, DACL, and effective-right predicates;
- deterministic policy resolver, mocked Windows API, lifecycle, and handle cleanup tests.

No production SID, trust anchor, signer, service identity, owner rule, path, volume, or ACL profile was selected.

## 4. Verification

Workflow run #356, ID `48517352536`, was triggered for source/test commit `b044a76d84b0d4a825e2faa5b91567b418eaee68`.

- Ubuntu Python 3.12 job: SUCCESS; R-04 hard-gate/snapshot/ACL/handle-relative namespace test command SUCCESS.
- Windows hosted Python 3.12 job: SUCCESS; PowerShell parser, synthetic JUnit gate, disabled privileged-runner fail-closed check, and R-04 test command SUCCESS.

This is hosted CI evidence only. The Windows hosted runner is not the target Win10 build 19045 LocalSystem acceptance environment. The privileged acceptance steps verify the fail-closed/inert path; they do not perform privileged provisioning.

The subsequent design-document commit is `ec7ca0336daac8ddb43ce0e1175d785d7066724c`. No CI run was returned for that documentation-only commit.

## 5. Remaining blockers

- Owner-rule schema/resolver: NOT IMPLEMENTED.
- Trust bootstrap provider and independent anchor: NOT IMPLEMENTED / NOT PROVISIONED.
- Runtime owner SID query + `EqualSid` enforcement: NOT IMPLEMENTED.
- Broker process/IPC capability boundary: NOT IMPLEMENTED.
- Native Win10 19045 LocalSystem owner/ACL/race acceptance: NOT RUN.
- Privileged runner remains inert; do not invoke it.
- W14 immutable-workspace gate remains HTTP 503 CLOSED; G1 CLOSED.
- PR #100 remains OPEN / DRAFT / UNMERGED.
- R-04 remains BLOCKED / NOT PASS.

No PC operation, service installation, privilege/ACL change, deployment, merge, or production authorization was performed.

## 6. Next work

1. Design a versioned owner-rule schema revision with explicit object-class/root binding; do not reinterpret schema v1.
2. Implement a pure resolver that accepts only a verified-policy provider result, with fake-provider tests and no real trust anchor.
3. Implement mocked owner query and `EqualSid` tests only after the authority interface is fixed.
4. Preserve Broker-only handle ownership; do not expose raw HANDLEs to W14/Worker.
5. Run exact-head hosted CI after any source changes.
6. Keep native acceptance BLOCKED until independent provisioning and separately authorized Win10 19045 LocalSystem context exist.

[KÝ: VI | BUILD JOURNAL — TASK 4]
