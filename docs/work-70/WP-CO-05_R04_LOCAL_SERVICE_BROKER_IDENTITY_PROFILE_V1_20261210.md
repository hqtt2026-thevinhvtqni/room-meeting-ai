# WP-CO-05 R-04 — LocalService Broker Identity Profile v1

Date: 2026-12-10
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`
Owner decision: **A — LocalService + unique Service SID**
Status: **DECLARATIVE DESIGN / PURE MODEL ONLY — NOT A RUNTIME SECURITY PROFILE**

## 1. Purpose and boundary

This profile translates the Owner's identity choice into a reviewable contract. It does not provision a Windows service, set a service SID type, create a token, authenticate a pipe peer, grant an ACL, or authorize a privileged operation.

The pure module `execution_host/r04_broker_identity_contract.py` validates only the shape and declared invariants of a profile. `READY_FOR_REVIEW` means the data is complete enough for design review; it is not evidence that Windows reports the declared identity and is not an authorization or acceptance state.

## 2. Selected identity

| Field | Target |
|---|---|
| Base service account | `NT AUTHORITY\LOCAL SERVICE` |
| Base account SID | `S-1-5-19` |
| Broker-specific principal | Unique service SID generated for the exact configured Broker service name |
| Service SID type | **UNRESOLVED**; must be explicitly selected and independently reviewed before service configuration |
| Normal service session | Non-interactive service context; actual session ID must be measured |
| Object owner baseline | `NT AUTHORITY\SYSTEM` / `S-1-5-18` |
| Broker service SID as owner | Not approved for v1; avoid implicit owner-derived WRITE_DAC/READ_CONTROL |
| DACL profile | Versioned; exact ACE masks/flags remain unresolved and must not be guessed |

The base LocalService SID is shared and is not sufficient to distinguish this Broker from other LocalService processes. Broker-specific resource grants must target the unique service SID after the OS-derived token proves it is present and enabled.

## 3. Principal separation

| Principal | Allowed responsibility | Explicit boundary |
|---|---|---|
| SYSTEM | Recovery and explicitly approved administration | Not the normal Broker execution identity |
| Broker unique service SID | Broker namespace, lease/evidence lifecycle and ACL operations only after exact rights are approved | No blanket generic-all; no ownership by convenience |
| W14 | Authenticated request client and receipt consumer | No direct workspace namespace/snapshot mutation or evidence-store write |
| Worker execution SID | Read/list/traverse/execute sealed snapshot; write only designated output/cache/temp | No Broker namespace, lease store, signer, owner or DACL control |
| Interactive user agent (future/conditional) | Only explicitly approved per-user UI/browser requests | No Broker token, signing authority, namespace write or privileged ACL rights |

The model encodes the current contract invariants that W14 has no direct filesystem access and Worker has no Broker namespace access. Worker snapshot-read and output-write are represented as required capabilities for this increment. These are abstract labels, not numeric Windows ACE masks.

## 4. Startup identity proof contract

Before the Broker can be considered operational under option A, a future native adapter must derive and record from the actual service process/token:

1. Exact configured service name and SCM service configuration.
2. TokenUser equals LocalService SID `S-1-5-19`.
3. Unique service SID is the one corresponding to the configured service name and is present with the required enabled/restricted attributes.
4. TokenGroups and restricting SIDs, including service SID attributes.
5. Token type, integrity level, enabled/disabled privileges, session ID and logon SID.
6. Service process PID and creation time, image file identity and service-to-process binding.
7. Startup/restart behavior and fail-closed behavior on mismatch.

No caller-supplied SID, PID, image path or service name is accepted as proof. This profile module does not implement any of these checks.

## 5. Named-pipe peer authentication contract

A future Windows IPC adapter must obtain the client PID from the OS pipe API, open/inspect the peer process token under a race-resistant process identity binding, and validate the actual peer against the configured W14 identity/policy. It must bind the authenticated peer to request ID, nonce, Grant, execution, policy epoch and lease. It must not trust a request body's claimed SID/PID.

Broker self-identity and client peer identity are separate proofs. A pure ProcessIdentity dataclass or protocol state machine is not OS authentication.

## 6. DACL/owner profile requirements

The current design direction retains SYSTEM ownership and explicit SYSTEM recovery access. The unique Broker service SID receives only positive rights proven necessary for:
- Traverse and inspect the Broker root.
- Create a lease/snapshot child under a verified parent handle.
- Attach a child security descriptor atomically.
- Read back and verify owner/DACL by handle.
- Update only its authoritative lease/evidence objects.
- Clean up only after Job Object active-process-zero and durable finalization.

Worker remains read-only on the sealed snapshot and write-limited to the separate output/cache/temp root. W14 remains an IPC client with no direct namespace mutation.

**Not yet specified:** exact ACCESS_MASK values, ACE type/order, inheritance flags, object/container inheritance, deny ACEs, handle desired-access/share modes, owner-derived rights, cleanup rights, and per-object effective AccessCheck expectations. Do not infer or hard-code these from capability labels. The versioned native DACL profile must be reviewed before implementation.

## 7. Pure contract and tests added

- Module: `execution_host/r04_broker_identity_contract.py`
- Tests: `tests/test_r04_broker_identity_contract.py`
- The module checks service-name syntax, unique service SID shape, explicit service SID type, LocalService base SID, SYSTEM owner baseline, versioned DACL profile label, and W14/Worker separation invariants.
- Tests cover malformed/privileged SID values, unresolved or invalid SID type, wrong base account, malformed service name/profile version, privilege-boundary violations and non-boolean flags.
- No test calls Windows APIs or proves actual token membership, service configuration, DACL correctness, AccessCheck, or pipe authentication.

## 8. Remaining design decisions and gates

1. Xu / independent architecture review must review the service SID type choice, exact DACL rights/owner model and startup/IPC proof contracts.
2. Product Owner / designated Windows service administrator must separately approve and provision any service configuration. The administrator is not yet assigned.
3. Vi may continue pure model work and non-privileged source analysis. Runtime identity guards and ACL profiles remain unchanged until the design is reviewed and a minimal-diff implementation plan is accepted.
4. Native token, ACL, pipe, restricted-worker, Job Object and restart tests require an authorized isolated Windows 10 build 19045 environment.
5. Trust Anchor remains NOT SELECTED; TM-EV-05 and Spec EV-02/EV-05/EV-06 remain blocked.
6. Layer A IN PROGRESS; Layer B BLOCKED; Layer C NOT RUN. R-04 remains BLOCKED / NOT PASS. W14 HTTP 503 and G1 remain CLOSED. PR #100 remains OPEN / DRAFT / UNMERGED.

## 9. Non-actions

No Windows account/service provisioning, service configuration, privilege assignment, ACL/DACL/registry change, token operation, named-pipe operation, privileged runner, native acceptance, deployment, merge, or gate transition was performed.

[KÝ: VI | CODER / BUILD OWNER]
