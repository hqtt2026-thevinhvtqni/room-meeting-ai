# WP-CO-05 R-04 — Strict Machine Policy Schema Validator Report (B2b.5G)

Date: 2026-12-10  
Status: IMPLEMENTED — FOLLOW-UP ROOT-SEPARATION TESTS PENDING / NON-AUTHORITATIVE  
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
- Protected roots must not overlap or nest; output roots must be disjoint from protected roots and from each other; interpreter must be inside the declared runtime root.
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

Workflow runs [#196](https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/48467557072) and [#197](https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/48467589537) completed SUCCESS on Windows and Ubuntu for the pre-root-separation validator. Follow-up root-separation source commit `a6022eea2bd5143100b9b870435a74f7c3a1c0e7` started run [#198](https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/48467969316). Additional regression tests were then added in commit `04d4386fcebcd499c7a995268bfe628f05c15e76`; because run #198 targets the earlier source commit, it does not verify those newest tests. A subsequent run on the latest PR head is required before marking the expanded suite verified.

## 5. Current gate status

- B2b.5G: implementation present; root-separation hardening added; expanded latest-head CI pending.
- R-04: BLOCKED / NOT PASS.
- Privileged acceptance runner: inert fail-closed stub.
- W14 immutable workspace gate: HTTP 503.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.
- No machine trust anchor, production identity, service, ACL, root, privilege, deployment, merge, or gate state changed.


## Follow-up security review — cross-field and Windows identity hardening

Review target: PR #100 branch `work/wp-co05-r04-windows-broker-20261209`.

Implementation updates:
- SID parsing now requires Windows SID revision 1, canonical decimal components, a 48-bit identifier authority, one-to-fifteen 32-bit sub-authorities, and a bounded textual representation before integer conversion.
- Filesystem paths in schema v1 are restricted to ASCII. This avoids treating Python Unicode `casefold()` as equivalent to Windows/NTFS ordinal path comparison.
- Windows reserved device-name checks now trim spaces/dots before the first extension separator (for example, reject `CON .txt`).
- Signer key validity must cover the policy's issued/expiry interval.
- Rotation-chain identifiers are unique case-insensitively and capped at 16 entries.
- Anti-rollback `policy_epoch_floor` cannot exceed the candidate policy epoch.
- The interpreter must be present in the runtime file inventory, and its inventory SHA-256 must equal `interpreter_sha256`.
- JSON recursion/value parsing failures are normalized to the validator's fail-closed schema error; oversized SID numerals are rejected before conversion.

Regression coverage added for invalid SID revision/range/canonical form, oversized SID input, signer validity mismatch, duplicate rotation identifiers, epoch below rollback floor, interpreter inventory/hash mismatch, non-ASCII paths, and ambiguous Windows reserved-name paths.

Source/test commits:
- Schema implementation: `23c8d3a406cc140bc0889ea11da7de298848f58b`, followed by hardening `84088d6f4c3ba1720acb7e27c31558581fad3e05`.
- Regression tests: `ebb993b47ba6f6acfa3f73da79c2d187acbf3dd7`, fixture correction `19b2dfba83ba87e1f3639ce5e766611907e22fcd`, final path fixture correction `2a8d175a9b8676d1478e1cf4351b2d6a9abda83f`.

Verification status at report update:
- Latest push workflow run: `48468626025` (run #206), Windows + Ubuntu matrix, still IN_PROGRESS at time of inspection.
- Earlier run `48468531095` completed both jobs SUCCESS on its then-current commit, including the full listed R-04 test command. Its Windows job also passed PowerShell parser checks, synthetic JUnit gate tests, and the disabled-runner fail-closed test. It does not cover the later source/test commits above.
- No claim of PASS is made for the latest changes until run #206 completes on exact HEAD `2a8d175a9b8676d1478e1cf4351b2d6a9abda83f`.

Scope boundary:
- This remains a pure schema-shape validator, not a trust bootstrap or authorization capability.
- No signer/key, machine binding, production SID, ACL profile, root, or runtime bundle has been selected.
- No native privileged Windows test was performed by this change. Hosted Windows CI is not evidence of LocalSystem execution on target Win10 build 19045.
- R-04 remains BLOCKED; W14 hard gate remains HTTP 503; G1 remains CLOSED; privileged runner remains inert.


## Verification result — exact schema source/test candidate

Run `48468626025` (workflow run #206) completed SUCCESS on exact code/test HEAD `2a8d175a9b8676d1478e1cf4351b2d6a9abda83f`:
- Ubuntu Python 3.12: job SUCCESS; complete R-04 hard-gate/snapshot/ACL/handle-relative namespace test command SUCCESS.
- Windows Python 3.12: job SUCCESS; PowerShell parser, synthetic JUnit gate, disabled privileged-runner fail-closed check, and complete R-04 test command SUCCESS.
- Windows hosted runner is not LocalSystem. Privileged native acceptance tests remain gated/skipped; this run is not Win10 build 19045 native acceptance.

The later commits `7194d9524447c49667b8b179d126980876f9454f` (report) and `210cd2d9e9dbb7ce7eeed7dda297f7d29d349dc2` (journal) are documentation-only; they do not change the tested schema source or tests.

Disposition: schema implementation + scoped hosted regression = PASS for this candidate; machine trust bootstrap and R-04 = BLOCKED / NOT PASS.
