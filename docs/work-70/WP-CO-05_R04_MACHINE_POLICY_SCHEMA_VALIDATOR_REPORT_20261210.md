# WP-CO-05 R-04 — Strict Machine Policy Schema Validator Report (B2b.5G)

Date: 2026-12-10  
Status: IMPLEMENTED — HOSTED CI PENDING / NON-AUTHORITATIVE  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`

## 1. Scope

Implemented a pure Python schema-shape validator for the machine trust policy envelope described in `WP-CO-05_R04_MACHINE_TRUST_POLICY_CONTRACT_20261210.md`.

Files:
- `execution_host/r04_machine_policy_schema.py`
- `tests/test_w14_r04_machine_policy_schema.py`

The validator is deliberately not a policy loader, trust verifier, or execution authority.

## 2. Implemented checks

- Strict UTF-8 JSON parsing with duplicate object-key rejection before dictionary materialization.
- Exact top-level schema ID/version and exact required key sets at each nested object.
- Explicit type checks, including rejecting booleans where integers are required.
- UTC timestamp syntax and validity-window ordering.
- Syntactic SID shape and distinct Broker/W14/Worker SID strings.
- Local drive absolute path checks for configured roots/interpreter; rejects UNC, device-style ambiguity, traversal, ADS, reserved names and ambiguous components.
- Relative runtime inventory path checks, case-fold collision rejection, reserved-name and trailing-dot/space rejection.
- SHA-256 string shape, file-size bounds, duplicate identifiers/profile/ACE checks.
- Fixed structural constraints required by the design contract, including fail-closed revocation behavior, Job Object kill-on-close, and evidence flush/readback flags.

All fixture identities, SIDs, signer labels, algorithm labels, paths, hashes, and key references are synthetic placeholders. They are not selected production configuration.

## 3. Security boundary

The return type is `MachinePolicyShape`; its name and documentation intentionally avoid terms such as trusted, verified policy, or capability.

This validator does NOT:
- authenticate the exact raw bytes or verify any signature;
- obtain or protect a trust anchor, signer set, key, or revocation source;
- determine whether an algorithm is cryptographically approved;
- establish machine binding or query OS identities/tokens;
- validate effective Windows ACLs or native handle identities;
- load roots, open files, create tokens, mint capabilities, or launch processes;
- prevent path TOCTOU races or replace native handle-relative validation.

A schema-valid document remains untrusted input until the independent machine bootstrap verifier and native acceptance work are implemented.

## 4. Test coverage and CI

Test module includes:
- synthetic valid-shape acceptance;
- missing/unknown fields and unsupported version;
- duplicate JSON keys;
- invalid validity window and non-UTC/naive timestamps;
- booleans in integer fields;
- UNC/traversal paths;
- Broker/W14/Worker SID collision;
- duplicate runtime entries and ACL profile IDs;
- disabled Job Object kill-on-close;
- non-fail-closed revocation behavior;
- invalid UTF-8 and malformed JSON.

The R-04 workflow was updated to include `tests/test_w14_r04_machine_policy_schema.py` in its pytest command. The workflow-file update is commit `b0d4864c1155af14be5029144f0acc59785d7f40`.

Workflow run for the initial implementation: [run 48467407167](https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/48467407167) completed SUCCESS on the initial implementation commit. Follow-up hardening commits were pushed afterward; final head run is [run 48467499145](https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/48467499145), which was IN PROGRESS when this report was written. Do not treat the initial run as final-head verification.

## 5. Current gate status

- B2b.5G: implementation present; final-head CI pending.
- R-04: BLOCKED / NOT PASS.
- Privileged acceptance runner: inert fail-closed stub.
- W14 immutable workspace gate: HTTP 503.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.
- No machine trust anchor, production identity, service, ACL, root, privilege, deployment, merge, or gate state changed.
