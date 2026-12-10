# WP-CO-05 / R-04 — B2b.5M Full Machine & Workspace Lease Binding Addendum

- Owner: Xu coordination
- Workstream: WP-CO-05, R-04, Task 4 — Broker IPC Contract
- Date-Time: 2026-12-10
- Status: PURE SCHEMA + REGRESSION TESTS IMPLEMENTED; CI #300 AND #302 SUCCESS; NO NATIVE IPC

## Finding F-07

The initial B2b.5M request model bound a request to Grant ID, Execution ID, policy epoch and claimed W14 process identity, but did not explicitly carry the full execution context needed to reject stale or cross-workspace requests:
- machine enrollment ID;
- lease ID and lease generation;
- snapshot ID and Workspace root ID;
- stable Job identity;
- channel nonce.

A sequence and request nonce alone do not identify which machine enrollment, lease generation, snapshot, workspace root or Job an operation targets.

## Remediation

Extended the pure, non-authoritative `PeerBinding` and `Request` shapes to carry:
- machine enrollment ID;
- lease ID and positive lease generation;
- Grant ID, Execution ID and policy epoch;
- snapshot ID and Workspace root ID;
- stable Job identity;
- channel nonce;
- claimed Broker and W14 process identities, including process creation time and image-file identity.

Every request must match the complete immutable binding tuple. Mismatch fails with `lease_machine_execution_binding_mismatch`. Request shape validation rejects missing fields and non-integer lease generation. The channel nonce is included in the binding comparison; the request nonce and request ID remain per-request replay identifiers.

The Broker identity remains a claim in this pure model. A future native server must derive/verify the peer process/token, machine enrollment, Core Grant, pinned Workspace/snapshot handles and Job identity from trusted OS/Broker sources. No caller-supplied field is authentication.

## Regression coverage

- Parameterized mismatches for machine enrollment, lease ID, lease generation, snapshot ID, Workspace root ID, Job identity and channel nonce.
- Missing binding fields and bool/float lease generation rejection.
- Existing PID-reuse/process-creation identity, request-ID/nonce replay, exact numeric types, release-predicate type, UNKNOWN and allowlist tests remain.

## Commits

- Expanded binding source: `6ab418bcbfdfa1d65af72e6c115fddfc653bcc40`
- Expanded binding tests: `943ce12f256851d4b3d4b7c0d498f8cdbac1e787`
- Channel nonce source: `7180fba71c16e37646cdbded6d84535b9d75b5dc`
- Channel nonce test helper and mismatch cases: `1134e576d65d9886cf365c1e17e1391f7f264cea`
- Complete channel nonce comparison fix: `1b0e9702459a35d292b0923d1c150fff84aa0322`
- Peer lease-generation test: `63b8120aeeafafe3babafe390baba4aeedad9384`
- Exact generation error assertion: `167cffb0327b877da99bb664aa52240ddbb7238a`
- Design update: `cd660e257ce6ebe02e204bc99dfde7e005b5b113`

## CI evidence

- Intermediate runs #295, #296, #298, #299 and #301 failed during incremental source/test fixture evolution; logs showed missing new dataclass arguments, incomplete channel nonce comparison, and an incorrect expected error code. These are recorded as failures, not passes.
- CI #300 / `48489326802`: SUCCESS; Ubuntu 262 passed / 10 skipped; Windows 263 passed / 9 skipped.
- CI #302 / `48489437234`: SUCCESS after final regression correction; Ubuntu 264 passed / 10 skipped; Windows 265 passed / 9 skipped.

## Limits

This remains a pure Python protocol schema/state model. It does not create or authenticate a Named Pipe, query OS process/token identities, validate machine enrollment, verify Core Grant, open/pin Workspace handles, inspect Job Objects, generate nonces, provide cryptographic channel binding, persist replay state, or issue OS capabilities. Stable IDs are synthetic test strings; no production identifier format or trust source is selected.

The model's RELEASE booleans are caller-supplied test inputs, not evidence. The SQLite journal remains a separate non-authoritative reference and has no RELEASED transition. No native Windows 10 build 19045 LocalSystem acceptance has run.

## Gate disposition

- B2b.5M pure contract: FULL MACHINE/WORKSPACE BINDING SHAPE IMPLEMENTED / CI-VERIFIED.
- Native IPC / peer authentication / OS capability: NOT IMPLEMENTED / NOT RUN.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 HTTP gate: CLOSED / HTTP 503.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No PC, service, account, privilege, ACL, registry, deployment, merge or gate change was made.
