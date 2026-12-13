# Work70 Task 4 — Broker / AppContainer workspace ACL profile
**Date:** 2026-12-13  
**Decision authority:** Ka, under Vinh's full Task 4 delegation  
**Status:** ACL DESIGN DECIDED; PURE SDDL BUILDERS + PARSER TESTS; NO ACL APPLIED

## 1. Decision D-17

Select a protected DACL profile for a LocalService Broker and per-execution AppContainer worker. Do not relax the existing LocalSystem-gated ACL implementation; the new profile is additive and separate.

Principals:
- SYSTEM: full control.
- Broker: exact verified NT SERVICE service SID; full control.
- Worker: exact per-execution AppContainer SID; only the rights assigned to its workspace role.
- Owner Rights (S-1-3-4): READ_CONTROL only. This removes implicit owner WRITE_DAC/WRITE_OWNER rights for the LocalService owner.
- No broad LocalService, Everyone, Authenticated Users, Users or Interactive ACE.

The per-execution child workspace owner is LocalService (S-1-5-19), which the Broker can own without SeTakeOwnershipPrivilege. The Owner Rights ACE limits unrelated LocalService processes to READ_CONTROL; the exact Broker service SID receives explicit full control.

## 2. DACL profiles

### SYSTEM-owned parent namespace
- Owner: SYSTEM.
- SYSTEM: full control.
- Broker Service SID: generic all.
- Owner Rights: read control only.
- No worker ACE.

### Per-execution namespace
- Owner: LocalService.
- SYSTEM: full control.
- Broker Service SID: generic all.
- Exact AppContainer SID: generic execute/traverse only.
- Owner Rights: read control only.

### Snapshot root
- Owner: LocalService.
- SYSTEM: full control.
- Broker Service SID: generic all.
- Exact AppContainer SID: generic read + execute.
- Owner Rights: read control only.

### Output root
- Owner: LocalService.
- SYSTEM: full control.
- Broker Service SID: generic all.
- Exact AppContainer SID: generic read + write + execute.
- Owner Rights: read control only.

The AppContainer worker token's TokenUser remains LocalService, but no LocalService ACE grants workspace data access. The worker receives access through its unique AppContainer SID. The Broker Service SID must be disabled/deny-only in the worker token before process resume.

## 3. Source added

execution_host/r04_broker_workspace_acl.py adds pure SDDL builders and strict SID-shape validation for:
- SYSTEM-owned Broker parent;
- per-execution namespace;
- snapshot root;
- output root.

The module does not apply ACLs, change owner, or verify effective access. It requires an upstream verified Broker Service SID and AppContainer SID.

## 4. Tests

tests/test_w14_r04_broker_workspace_acl.py verifies:
- service SID and AppContainer SID shape validation;
- no generic LocalService ACE;
- distinct worker permissions for namespace/snapshot/output;
- Windows SDDL parser acceptance for all four descriptors.

The CI workflow runs the ACL tests with the AppContainer, Named Pipe, Job and durable-journal regression tests on Windows and Ubuntu.

## 5. Remaining native acceptance

The following are still required before production:
- Verify the actual Broker Service SID from SCM and TokenGroups.
- Apply the parent DACL under SYSTEM provisioning.
- Create per-execution roots under the Broker service identity.
- Read back owner, protected DACL, ACE order/masks/inheritance and reparse-point state.
- Verify positive worker read/write and negative access to sibling snapshots, Broker namespace, Job handles and unrelated LocalService objects.
- Verify AppContainer package SID is exact and Broker SID is disabled/deny-only in worker token.
- Win10 build 19045 acceptance under the actual LocalService service identity.

No ACL was applied to ADMIN-PC or any host. Existing LocalSystem ACL guard remains unchanged.

## 6. Gate disposition

- D-17 ACL profile: DECIDED.
- SDDL builders: IMPLEMENTED.
- SDDL parser tests: PENDING CI.
- ACL application/read-back: NOT IMPLEMENTED.
- Production service identity: NOT PROVISIONED.
- G0/G1: BLOCKED.
- G3: NOT RUN.
- W14 HTTP 503: CLOSED.
- Execution Gate: CLOSED.
