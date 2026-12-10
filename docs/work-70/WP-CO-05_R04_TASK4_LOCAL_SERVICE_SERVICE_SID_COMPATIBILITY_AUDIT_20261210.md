# WP-CO-05 R-04 — Task 4 LocalService + unique Service SID Compatibility Audit

Date: 2026-12-10
Workstream: W70 / WP-CO05 / Task 4 / R-04
Owner decision: A — LocalService + unique Service SID (approved 2026-12-10)
Scope: READ-ONLY source/design audit on PR #100 branch
Status: DESIGN COMPATIBILITY GAP CONFIRMED — NO RUNTIME CHANGE

## 1. Executive result

Owner option A is recorded. The current R-04 source is **not yet compatible** with that selected identity. The existing Windows ACL implementation is explicitly LocalSystem-gated and its SDDL profiles authorize SYSTEM and Worker, not the Broker service SID. This is an expected implementation gap, not a reason to silently retain LocalSystem or to provision/configure a service now.

The safe next step is a versioned identity-aware ACL/owner design and non-privileged tests before any native implementation. Do not remove the LocalSystem guards until the new profile, service-token provenance, and failure behavior are designed and reviewed. Do not weaken the guards to make CI pass.

## 2. Source evidence

Reviewed on branch `work/wp-co05-r04-windows-broker-20261209`:

| Artifact | Observed source fact | Consequence for option A |
|---|---|---|
| `execution_host/windows_workspace_acl.py` | Module docstring states LocalSystem caller and pre-provisioned SYSTEM-owned namespace. `_current_user_is_system()` compares TokenUser to SID `S-1-5-18`. | LocalService TokenUser will fail the existing precondition. |
| Same | `create_broker_directory()` and `protect_snapshot_tree()` both reject non-LocalSystem with `broker_must_run_as_local_system`. | No Broker namespace provisioning or snapshot sealing under option A today. |
| Same | `build_broker_namespace_dacl_sddl()` emits SYSTEM owner/full control and Worker traverse only. `build_output_root_dacl_sddl()` emits SYSTEM owner/full control and Worker GRGWGX. Snapshot profile likewise grants SYSTEM and Worker. | The unique Broker service SID has no explicit positive ACE; do not assume LocalService can perform Broker operations. |
| Same | `_verify_handle_profile()` checks owner, DACL protected bit and exact ACE set; expected profile is currently generated from SYSTEM/Worker SDDL. | Requires a versioned expected profile and service-SID-aware verifier; no arbitrary caller SDDL. |
| Same | `create_broker_directory()` holds a parent handle but creates child using path-based `CreateDirectoryW(parent / child_name)`. | Held parent handle does not bind child creation to the exact parent object; handle-relative creation/race resistance remains unresolved. |
| Same | `protect_snapshot_tree()` walks and changes ACLs through path-based `os.walk` / `SetNamedSecurityInfoW`. | Not an accepted hostile-writer sealing boundary; preserve as a limited primitive, not a security proof. |
| `tests/test_w14_r04_windows_workspace_acl.py` | Tests explicitly expect non-SYSTEM caller rejection and skip SYSTEM-only runner paths. | Existing tests encode the old identity precondition; they must be revised only alongside an approved identity-aware contract, not by weakening assertions. |
| `execution_host/r04_broker_ipc_contract.py` | Module is a pure protocol/state model; ProcessIdentity contains claimed fields but no OS token or pipe API. | No OS-derived peer authentication or service-token proof exists. |
| `execution_host/r04_bootstrap_contract.py` | Explicitly performs no OS identity lookup, token operation, or capability issuance. | It is not a runtime identity bootstrap. |
| Broker implementation contract | Requires OS-token named-pipe peer authentication and says not to trust message-supplied SID/PID/path. | This requirement is not implemented by the pure IPC contract. |

## 3. DACL / owner design decision to carry forward

The selected identity does not imply that the service SID must own protected roots. The conservative design direction is:

- Keep SYSTEM as explicit recovery/administrative owner/principal where the final object policy requires it.
- Add the unique Broker service SID as a distinct principal with only the exact positive rights needed for Broker operations.
- Keep W14 as an authenticated IPC client, with no namespace or sealed-snapshot mutation rights.
- Keep Worker restricted to read/list/traverse/execute on sealed snapshot and write only in its designated output/cache/temp root.
- Do not grant generic-all to the Broker service SID merely for convenience.
- Specify owner-derived rights separately; an owner may gain implicit READ_CONTROL/WRITE_DAC authority. Prefer SYSTEM ownership unless a tested requirement proves otherwise.
- Version the owner/DACL profile and verifier. Reject unexpected ACEs, inherited grants, ambiguous allow/deny ordering and unsupported filesystems.
- Derive the Broker service SID from the actual service configuration/token, not from an untrusted request parameter.

Exact ACE masks, inheritance flags, root/parent/child rights, cleanup rights and handle share modes remain **UNRESOLVED**. This audit does not invent them.

## 4. Process / IPC / session findings

1. `r04_broker_ipc_contract.py` is a pure data/state contract, not a named-pipe implementation. Claimed process identity fields are not proof of OS identity.
2. The required runtime must obtain the pipe client PID from the OS, inspect the peer process token and bind the authenticated peer to configured W14 policy. The Broker must also verify its own service token and unique service SID at startup.
3. LocalService is shared as a base account; the unique service SID is the Broker-specific ACL principal. Tests must distinguish TokenUser from service-SID membership/attributes.
4. The reviewed W10 desktop-boundary audit concludes that the checked Playwright path can be headless/browser-worker work in a non-interactive context; Session 0 does not itself block that narrow path. It does not prove parity with the separately pinned Task 3 W10 source/acceptance clone. Native arbitrary desktop/CUA remains a separate future per-user agent and must not receive Broker authority.
5. No current source establishes actual service installation, service SID type, token groups, privileges, integrity, session, pipe peer identity, worker token provenance or Job Object ownership under LocalService.

## 5. Minimal-diff implementation sequence (not yet implemented)

A. Contract first
- Add a typed, versioned Broker identity profile with explicit LocalService base identity + unique service SID.
- Define exact owner and per-object Broker/SYSTEM/W14/Worker rights, including cleanup/recovery and owner-derived rights.
- Define service startup preflight: expected service name/configuration, actual TokenUser, service SID presence/enabled attributes, integrity, privileges, token type and session; fail closed on mismatch.
- Define OS-derived named-pipe client authentication and server-side peer verification; reject claimed-only identities.

B. Pure tests before native changes
- Test SID/profile serialization, invalid/missing/duplicate service SID, wrong base TokenUser, wrong service SID attributes, unexpected ACEs, owner mismatch, inherited ACEs and rights overgrant.
- Test W14/Worker negative rights and Broker positive rights by policy model; label as model tests, not Windows AccessCheck evidence.
- Test no fallback to LocalSystem or broad LocalService ACEs.
- Keep native-only tests explicitly skipped unless the authorized Win10 build 19045 environment and identity are available.

C. Native implementation only after design review
- Implement handle-based, versioned DACL profiles and OS-derived token/pipe checks.
- Replace path-based creation/sealing boundaries only with separately reviewed handle-relative/no-follow operations and readback.
- Verify actual token, owner/DACL, effective access, worker restriction, suspended Job assignment, descendant cleanup and crash/restart under the selected service identity.
- Record exact build, filesystem, service configuration, token evidence, API results and source SHA.

D. Gate
- No Layer B PASS until design, provisioning authority, source implementation and evidence satisfy the authoritative matrix.
- Layer C remains NOT RUN until native Win10 build 19045 acceptance is authorized and available.
- Trust Anchor remains NOT SELECTED; this identity choice does not unblock TM-EV-05 / Spec EV-02, EV-05 or EV-06.
- W14 HTTP 503 and G1 remain CLOSED; PR #100 remains OPEN / DRAFT / UNMERGED.

## 6. Non-actions

Read-only inspection only. No source runtime code or tests changed. No account/service was created or configured. No privilege, ACL/DACL, registry, key, TPM/HSM, protected root, PC, deployment, merge, W14 gate or G1 state changed. No privileged runner or native acceptance test was invoked.

[KÝ: VI | CODER / BUILD OWNER]
