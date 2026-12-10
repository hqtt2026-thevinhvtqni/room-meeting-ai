# WP-CO-05 R-04 — Authenticated Owner-Policy Capability Design (B2b.5M)

Date: 2026-12-10  
Status: DESIGN ONLY — NO TRUST PROVIDER / NO OWNER ENFORCEMENT IMPLEMENTED  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`  
Source baseline: path-schema hardening commit `b044a76d84b0d4a825e2faa5b91567b418eaee68`

## 1. Decision

Define the boundary needed to enforce Windows owner policy without accepting a caller-selected SID or treating a Python wrapper as an OS security boundary.

Do not add `expected_owner_sid`, SDDL, owner-role names, or policy-shaped dictionaries to the public ancestor-walker call. Do not select any production SID, trust anchor, signer, service identity, path, volume, or ACL profile.

The only safe implementation sequence is:

1. Authenticate exact machine-policy bytes through a separately provisioned bootstrap provider.
2. Bind the accepted policy to machine identity, protected anti-rollback state, signer/revocation state, and trusted-time requirements.
3. Resolve a versioned owner rule for each filesystem object class from that authenticated policy.
4. Bind the verified policy and OS-derived role assertions inside the trusted Broker boundary.
5. Walk and validate each filesystem object by pinned handle, comparing its actual owner SID with the resolved rule using Windows `EqualSid`.
6. Keep all native handles Broker-owned; W14 and Worker receive only constrained operation results over authenticated IPC.

Until these stages exist, owner verification is NOT IMPLEMENTED and R-04 remains BLOCKED / NOT PASS.

## 2. Corrected source facts

At source head `b24edb767cb8606e084b263777f51843646b3343`:

- `r04_machine_policy_schema.py` contains `owner_sid` in each ACL profile and syntactically validates it with `_sid()`.
- The profile also contains `object_class`, but the current schema does not establish a complete, unique mapping from every ancestor/root role to an owner rule. `object_class` is a syntactically valid identifier, not an enforced owner-resolution contract.
- `MachinePolicyShape` explicitly carries only `policy_id`, `policy_epoch`, and raw SHA-256. The validator says it does not authenticate bytes, load trust anchors, establish machine identity, mint tokens, or authorize execution.
- `open_trusted_ancestor_chain()` accepts caller-provided `worker_sid` and two token HANDLE values. It has no verified-policy capability parameter and no owner-rule resolver.
- `_verify_no_write_access()` asks `GetSecurityInfo` for OWNER and DACL. The owner output is not compared. It runs effective-rights checks only.
- The leaf gets a fixed DACL profile check, which is not a per-ancestor owner check.
- The separate trust-provider review concludes that Python wrappers around integer HANDLEs are not an unforgeable capability boundary and that current source exposes raw handles in several APIs.

These are source-level observations. They do not demonstrate an external exploit or native Windows behavior.

## 3. Authority and capability model

### 3.1 Non-authoritative parser result

`MachinePolicyShape` remains a syntax/shape result only. It must never be accepted by the walker, ACL verifier, evidence writer, or process launcher as authority.

A future verifier result must be a distinct type and construction path. It may be produced only after all required trust-bootstrap checks complete. No deserialization, public constructor, environment variable, command-line argument, W14 RPC payload, Worker RPC payload, or repository file may mint it.

### 3.2 Trust bootstrap provider contract

The future provider must, in order:

1. Open the fixed, independently provisioned bootstrap root through verified handles.
2. Read exact policy bytes from a handle-bound file identity without following reparse points.
3. Obtain the trust anchor from machine provisioning independent of the policy and caller.
4. Verify the signature over the exact raw bytes and approved canonicalization/profile.
5. Verify machine binding, validity, signer rotation/revocation freshness, and protected monotonic policy epoch.
6. Parse with duplicate-key rejection and validate all cross-field constraints.
7. Resolve role principals from OS-derived process/token/IPC facts, not supplied SID strings.
8. Pin and validate each configured protected root and its volume/file identity.
9. Produce a Broker-internal verified-policy reference bound to policy digest, epoch, machine enrollment, Broker process creation identity, and provider generation.

No trust algorithm, key store, TPM object, DPAPI blob, external signer, or remote service is selected by this design.

### 3.3 Limits of a Python object

A Python object, private attribute, random identifier, closure, module-global registry, or dataclass is not a security boundary against arbitrary code already executing inside the same Broker process. Such types may prevent accidental API misuse, but must not be described as unforgeable.

Production authority therefore requires process separation and OS enforcement:
- native handles remain in the trusted Broker process and are never returned as integer values to W14/Worker;
- a dedicated Broker service owns the filesystem handles and policy provider;
- W14/Worker use authenticated IPC and receive only narrow operation results;
- handle inheritance is disabled by default and child handle transfer uses an explicit allowlist;
- DuplicateHandle and close rights are denied to untrusted roles;
- pipe peer identity is bound to OS-derived process creation identity and token facts.

If arbitrary untrusted code can execute in the Broker process, the process itself is inside the trust boundary and must be treated as compromised; a Python capability wrapper cannot repair that condition.

## 4. Owner-rule schema and resolution

The signed policy must eventually provide a versioned owner-rule set with explicit coverage for at least:

- volume root;
- each configured ancestor class;
- broker namespace root and descendants;
- runtime root and descendants;
- evidence root and descendants;
- output/cache/temp roots and descendants;
- bootstrap policy root and policy file.

Each rule must identify:
- stable rule ID and schema version;
- object class and path/root binding;
- owner principal reference (resolved only through authenticated policy roles or an explicitly provisioned fixed principal);
- allowed ownership mode and any narrowly scoped exception;
- corresponding protected DACL/ACE profile;
- positive Broker rights and negative W14/Worker rights;
- inheritance expectations and SYSTEM recovery semantics.

The volume root must not be forced to use the same owner model as a Broker-created leaf. Any exception must be explicit, narrow, versioned, and independently provisioned. No SID values or object-class assignments are selected here.

The policy validator must reject:
- missing or duplicate owner-rule IDs;
- duplicate/ambiguous object-class coverage;
- unbound root/path roles;
- missing owner principal references;
- a rule without a matching ACL profile;
- a path role with no owner rule;
- caller-supplied rule overrides;
- unknown owner modes or schema versions.

The existing `acl_profiles[].owner_sid` field is not sufficient by itself. A future schema revision must either bind each ACL profile to an explicit owner-rule ID/object-class mapping or replace the field with a policy principal reference. Do not silently reinterpret schema v1.

## 5. Walker interface contract

The production walker must not accept a raw expected SID or raw policy dictionary. Its authority input must be issued only by the trusted Broker bootstrap boundary and be non-serializable/non-caller-constructible through supported public APIs.

Conceptual interface (not implemented code):

```text
open_trusted_ancestor_chain(
    broker_root_reference,
    *,
    authenticated_role_assertions,
    verified_machine_policy_reference,
) -> BrokerOwnedAncestorLease
```

Requirements:

- `broker_root_reference` is resolved from verified policy, never a path supplied by W14/Worker.
- Role assertions are OS-derived and bound to authenticated process/pipe peers; a token HANDLE alone is not role identity.
- For every opened handle, determine its object class from the verified root walk and resolve exactly one owner rule.
- Query OWNER and DACL from the same pinned handle.
- Reject a failed query, null/missing owner, malformed SID, missing rule, ambiguous rule, or unexpected owner.
- Compare actual and expected SIDs with Windows `EqualSid`, not string equality or case folding.
- Independently verify directory type, reparse status, volume/file identity, exact protected DACL/ACE profile, and effective rights for authenticated role tokens.
- Keep handles Broker-owned for the complete transaction; expose neither the handle tuple nor a raw leaf HANDLE to W14/Worker.
- On any failure, close all previously opened handles in reverse order and report no usable lease.
- Do not silently fall back to a default owner, default profile, or older policy.

## 6. Owner verification algorithm

For each pinned component:

1. Resolve the component's object class from the verified traversal state.
2. Resolve exactly one owner rule and its ACL profile from the verified policy reference.
3. Call `GetSecurityInfo(handle, SE_FILE_OBJECT, OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION, ...)`.
4. Fail if the call fails, descriptor is absent, owner SID is null, or DACL is null/invalid.
5. Validate the SID structure and compare with the policy-resolved SID using `EqualSid`.
6. Validate protected-DACL control state and exact ACE SID/mask/flags/type set.
7. Run effective-access checks for OS-authenticated Broker/W14/Worker tokens as separately required by the rule.
8. Record handle identity and rule/profile IDs in an internal audit record without exporting the HANDLE.
9. Retain the handle until transaction completion; then close in reverse order.

Owner correctness and DACL/effective-right correctness are independent predicates. Passing one must never compensate for failing the other.

## 7. Required deterministic tests

### Policy and resolver tests
- one valid rule per required object class;
- missing owner rule fails;
- duplicate rule ID fails;
- ambiguous object-class mapping fails;
- root/path binding mismatch fails;
- missing owner principal reference fails;
- untrusted caller cannot inject or replace a rule;
- policy shape alone cannot be passed as a verified-policy reference;
- policy epoch/provider generation change invalidates prior reference.

### Windows API-mocked owner tests
- exact owner SID accepted;
- wrong owner SID rejected;
- null/missing owner rejected;
- owner query failure rejected;
- `EqualSid` is called with actual and policy-resolved SID pointers;
- distinct object classes resolve distinct owner rules;
- correct DACL + wrong owner fails;
- correct owner + wrong DACL fails;
- failure at each chain depth closes all earlier handles in reverse order;
- no lease or handle escapes after any failed predicate.

### Boundary/lifecycle tests
- W14/Worker cannot obtain raw HANDLE values;
- W14/Worker cannot invoke arbitrary DuplicateHandle/CloseHandle operations on Broker-owned handles;
- child process does not inherit Broker handles except an explicit allowlist;
- authenticated pipe peer and OS-derived process/token identity must match the role assertion;
- Broker restart, provider generation change, policy revocation, expiry, or lease release invalidates old references;
- arbitrary code in the Broker process is explicitly outside the protection offered by Python object encapsulation.

Hosted CI can verify deterministic mocked logic. It cannot prove LocalSystem behavior, actual Windows owner semantics, native handle ownership, or target-build acceptance.

## 8. Implementation sequence and gates

| Step | Work | Exit evidence | Status |
|---|---|---|---|
| M1 | Align schema/native path grammar | Parameterized forbidden-character tests + schema-to-native parser cross-check | Source change committed; CI pending |
| M2 | Versioned owner-rule schema and resolver | Strict schema tests + resolver tests; no production values | NOT STARTED |
| M3 | Owner query and EqualSid checks | Mocked API tests for all owner/DACL cases | NOT STARTED |
| M4 | Broker-owned native capability boundary | IPC/process/handle lifecycle design and tests; no raw handle export | BLOCKED on trust-provider architecture |
| M5 | Exact-head hosted CI | Both supported hosted jobs successful on exact code head | PENDING |
| M6 | Win10 19045 native acceptance | Separately authorized isolated target, synthetic identities/ACLs, adversarial race evidence | NOT RUN |

## 9. Non-actions and current gate

- No production SID, trust anchor, signer, service identity, owner rule, root path, volume identity, or ACL profile selected.
- No trust provider, machine enrollment, anti-rollback store, service, or IPC endpoint created.
- No privileged runner invoked; no PC operation, service installation, privilege/ACL change, deployment, merge, or production authorization.
- W14 immutable-workspace gate remains HTTP 503; G1 remains CLOSED.
- R-04 remains BLOCKED / NOT PASS.
- Native Windows 10 build 19045 / LocalSystem acceptance remains NOT RUN.
