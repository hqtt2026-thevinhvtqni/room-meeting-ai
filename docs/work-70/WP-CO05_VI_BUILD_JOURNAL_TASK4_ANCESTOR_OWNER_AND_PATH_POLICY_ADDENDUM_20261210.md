# WP-CO-05 R-04 — Ancestor Owner Binding and Path-Policy Review Addendum

Date: 2026-12-10
Status: SOURCE REVIEW FINDINGS — IMPLEMENTATION BLOCKED ON AUTHENTICATED POLICY CONTRACT
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`
Reviewed head: `a0e41310ca1de4c0899ded2888f7c0fa927d2062`

## 1. Scope

This addendum records source-level findings from:
- `execution_host/windows_ancestor_walker.py`
- `tests/test_w14_r04_windows_ancestor_walker.py`
- `execution_host/r04_machine_policy_schema.py`
- `tests/test_w14_r04_machine_policy_schema.py`
- `docs/work-70/WP-CO-05_R04_MACHINE_TRUST_POLICY_CONTRACT_20261210.md`

No source behavior, machine configuration, ACL, identity, trust anchor, or runner state is changed by this review.

## 2. Finding A — ancestor owner is queried but not enforced

In `_verify_no_write_access()`, `GetSecurityInfo` is called with both OWNER and DACL security information and receives an `owner` output pointer. The returned owner SID is not compared to an expected SID and is not otherwise used. The function evaluates effective forbidden write/delete/DACL/owner rights for the W14 and Worker impersonation tokens only.

The current public walker signature accepts `worker_sid`, but no authenticated expected-owner policy or per-component owner resolver. It then checks every component from the volume root through the broker leaf using the same no-write-access function. The leaf receives a DACL profile check, but that does not establish owner correctness for each ancestor.

The existing unit test `test_effective_access_uses_handle_configured_security_api_and_checks_both_tokens` verifies AccessCheck calls for both token handles, but does not assert owner extraction, owner comparison, or rejection of an unexpected owner.

**Disposition:** owner enforcement is NOT IMPLEMENTED. Do not describe the ancestor chain as owner-verified.

## 3. Required owner-binding contract

Do not add an arbitrary `expected_owner_sid` string to an untrusted public API or select a universal SID for all ancestors. The authenticated machine-policy contract must provide a versioned owner rule for each object class/component role, including at minimum:
- volume root;
- each configured ancestor class;
- broker namespace root/leaf;
- runtime root and descendants;
- evidence root and descendants.

The trusted bootstrap layer must authenticate policy bytes and bind the policy to machine identity and protected anti-rollback state before the walker receives an opaque, non-forgeable in-process policy capability. The walker must resolve the expected owner rule from that capability, not from W14, Worker, command-line, environment, or caller-supplied SDDL/SID data.

For each pinned handle:
1. Query owner SID and DACL from the same handle.
2. Fail if owner is absent, malformed, or cannot be queried.
3. Compare owner SID using Windows SID semantics (`EqualSid`), not string normalization.
4. Enforce the policy's exact owner rule for that component/object class.
5. Independently validate protected DACL/ACE profile and effective rights for authenticated role tokens.
6. Retain the handle through the namespace transaction; fail closed on any query, comparison, or profile error.

The policy must explicitly distinguish allowed ownership models where Windows volume-root ownership differs from the broker-created namespace leaf. No SID values are selected by this addendum.

## 4. Required regression tests

Add deterministic API-mocked tests and native acceptance cases for:
- exact expected owner accepted;
- unexpected owner rejected before the chain is returned;
- missing/null owner rejected;
- owner query failure rejected;
- owner SID comparison uses EqualSid semantics;
- different component classes resolve different policy owner rules;
- caller-supplied owner SID or policy-shaped data cannot override the authenticated capability;
- a correct DACL with incorrect owner still fails;
- correct owner with incorrect/unprotected DACL still fails;
- failure at any ancestor closes every previously opened handle in reverse order.

Native acceptance must use synthetic test identities/ACLs only and run only in the already-authorized isolated target context. Hosted CI can validate mocked logic but cannot claim Win10 19045 / LocalSystem acceptance.

## 5. Finding B — machine-policy path schema is weaker than the native walker grammar

`r04_machine_policy_schema._absolute_local_path()` rejects UNC paths, traversal components, ADS separators, non-ASCII, trailing dots/spaces, and reserved DOS device names. It does not reject all Windows-invalid filename characters (for example `*`, `?`, `"`, `<`, `>`, and `|`).

By contrast, `parse_broker_root_path()` in the native walker applies a narrower component allowlist: `[A-Za-z0-9][A-Za-z0-9._ -]{0,127}`. The policy schema therefore accepts path strings that the native walker later rejects. This is a policy-schema/native-grammar mismatch, not evidence of path traversal or authorization bypass.

**Disposition:** schema hardening and consistency tests are required before any policy document can be treated as implementation-ready.

## 6. Required path-schema regression tests

For each protected root and runtime interpreter path, reject components containing each forbidden character `< > : " / \\ | ? *` where applicable to a single component; retain explicit tests for drive separators and path delimiters at the grammar layer. Also test:
- every protected root and interpreter path uses the same canonical component grammar as the native walker;
- reserved device basenames with extensions and case variants;
- trailing dot/space;
- empty, dot, dot-dot, duplicate separators, and alternate path prefixes;
- case-insensitive root overlap;
- schema acceptance implies native parser acceptance for the same root path (property/parameterized cross-check).

Do not silently normalize malformed paths. Reject ambiguity.

## 7. Gate and non-actions

- R-04 remains BLOCKED / NOT PASS.
- Machine trust policy remains DESIGN CONTRACT / NOT APPROVED FOR RUNTIME.
- No trust anchor, owner SID, service SID, root path, volume identity, DACL, or ACL profile is selected here.
- Privileged runner remains inert and must not be invoked in a LocalSystem context until runtime/evidence provenance and owner-policy gates are closed.
- No native Win10 19045 acceptance is claimed.
- No PC operation, service installation, privilege change, deployment, merge, or production authorization is performed.

## 8. Next bounded work

1. Define the authenticated policy capability interface and per-object-class owner-rule lookup without introducing caller authority.
2. Add owner-query/comparison unit tests with mocked Windows APIs.
3. Align strict schema path grammar with the native walker parser and add cross-layer tests.
4. Run hosted CI on the exact code head.
5. Keep native acceptance BLOCKED until an independently authorized Win10 19045 LocalSystem context and trusted interpreter/evidence roots are available.
