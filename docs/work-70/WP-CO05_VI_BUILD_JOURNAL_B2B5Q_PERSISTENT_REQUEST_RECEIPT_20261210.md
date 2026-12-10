# WP-CO05 VI Build Journal — B2b.5Q Persistent Request Receipt

Date: 2026-12-10
Task: 4 / R-04

## Implemented

Added SQLite `request_receipts` with unique request ID and nonce constraints per lease generation, a composite primary key by lease/generation/sequence, and a foreign key to the corresponding lease event.

Added `commit_request()` to write the lifecycle event, durable receipt and materialized head within one `BEGIN IMMEDIATE` transaction. Added `get_request_receipts()`, which verifies the complete event chain and receipt/event cross-links before returning rows.

The receipt operation is checked against the exact event type. RELEASE and RECOVER are intentionally absent from the receipt commit allowlist.

## Source and test commits

- Source: `c352a1342434a1a94217a7024fd9d0868abb13be`
- Initial receipt tests: `a04ab205aa80abfa2a9b8cf2e778246d22dbea25`
- Event-type binding hardening: `ad5d1ee203d8d46e5248f4191f0d2def2719c65e`
- Operation/event mismatch test: `06939c7e0e03d2344439220b06ebd9b65ab91d98`
- Design: `docs/work-70/WP-CO-05_R04_PERSISTENT_REQUEST_RECEIPT_ATOMIC_JOURNAL_DESIGN_20261210.md`

## Regression intent

Covers persistence after reopen, atomic rollback on duplicate request ID or nonce, binding mismatch, receipt-row tampering, malformed digest/generation and rehashed operation/event mismatch.

## Verification status

GitHub source/test readback confirms the new schema, methods and named regression tests are present on the branch. No CI run is currently associated with the latest head in the workflow readback. Therefore syntax/runtime execution and CI are NOT VERIFIED; no PASS claim is made.

## Safety boundaries

No peer authentication, authorization, OS token verification, worker dispatch, retry, external exactly-once side effect, RELEASE, automatic resume, native IPC or Win10 19045 LocalSystem acceptance. Hashes are unkeyed consistency checks. Layer B BLOCKED; Layer C NOT RUN; privileged runner INERT / EXIT 90; W14 HTTP 503 and G1 CLOSED; PR #100 OPEN/DRAFT/UNMERGED.

[KÝ: XU | COORDINATOR]

## Follow-up hardening — mandatory receipt path

Review found generic `transition()` could bypass persistent receipts for broker request lifecycle events. It now rejects those event types; callers must use `commit_request()`. Regression cases were migrated and a bypass test was added.

- Guard source: `c0246d95670c5516f4d2ea066a3af5c368924205`
- Migrated tests: `862f7517ed7a29b89fe313ac27b955b6f806d39e`
- Bypass test: `a431f4d660cca2e9ebeb9597b17e7a056d95839a`
- CI #334 / run `48504951478` verified the earlier receipt implementation head: Ubuntu 306 passed / 10 skipped; Windows hosted 307 passed / 9 skipped.
- CI for latest bypass-guarded head: PENDING; no PASS-CI claim for latest code.

The generic API still supports non-request internal journal transitions; receipt-bearing request lifecycle events cannot use it. Native Win10 LocalSystem acceptance remains NOT RUN.

## Semantic-transition test precision

The rehashed illegal-transition regression now also updates the duplicated receipt result state and event hash consistently before verification. This isolates the state-machine rule rather than relying on a receipt-row mismatch to reject the tampered history.

- Test refinement commit: `3f47e357a052d2ac8dc4f46aa4772f5aad6a9078`
- CI for this exact head: PENDING.

## CI readback — Run #339

Workflow `W14 R-04 HTTP Gate Regression`, run `48505280504`, head `4e312e4fa847d9b5ea66ec5f6ec46a9bd8b48be3` completed SUCCESS:
- Ubuntu Python 3.12: 307 passed / 10 skipped.
- Windows hosted Python 3.12: 308 passed / 9 skipped.
- Windows PowerShell JUnit synthetic gate and privileged-runner fail-closed checks: SUCCESS.

This head includes the receipt schema, atomic write/read APIs, event-type binding, generic-transition bypass guard and its bypass regression. It predates only the subsequent test-precision refinement `3f47e357a052d2ac8dc4f46aa4772f5aad6a9078` and documentation commit `9610d53bbb4ebff03e8e10bece6d2cfe4930f424`. The final test refinement itself has not yet been read back in CI.

CI #339 is not Native Windows 10 build 19045 LocalSystem acceptance.

## B2b.5R — SQLite-backed lost-response reconciliation

Added `SQLiteLeaseJournal.reconcile_request(RequestIntent)` as a read-only bridge between the verified SQLite journal and the pure B2b.5P classifier. It reads the materialized head and receipt rows, verifies the full event/receipt chain, converts verified rows to `CommittedRequest`, and delegates classification. An invalid chain is passed as unverified and returns UNKNOWN. The method performs no dispatch, retry, authorization, resume or release.

- Source commit: `0530eb21302e948ff8e5884e3350d2705d4600e5`
- Integration regression commit: `6731e7eb9b5b4d048c6ccc4a650e055a9e55493a`
- Additional fail-closed acquisition-gap regression: `6a02af11ad0aa83b22b568622ef2c7d6014611a9`

Tests cover exact COMMITTED_MATCH, NOT_COMMITTED only when the verified head is exactly one sequence behind, corrupted chain -> UNKNOWN, historical match after restart fencing remains nonresumable, and current ACQUIRE without a durable request receipt -> UNKNOWN.

### Explicit remaining gap: ACQUIRE receipt

The existing `create()` writes the genesis `ACQUIRE_COMMITTED` event but does not receive or persist the original ACQUIRE request ID/nonce/digest. Therefore a lost ACQUIRE response cannot be reconciled to an exact receipt and correctly remains UNKNOWN. Do not infer NOT_COMMITTED or redispatch. A dedicated receipt-bearing creation transaction is a remaining follow-up before the request lifecycle can be considered complete.

CI #339 / run `48505280504`: SUCCESS for the receipt-persistence and mandatory-receipt-path head `4e312e4fa847d9b5ea66ec5f6ec46a9bd8b48be3`: Ubuntu 307 passed / 10 skipped; Windows hosted 308 passed / 9 skipped. This run predates B2b.5R integration commits above. CI for the latest B2b.5R head is pending readback; no PASS-CI claim for the integration method.

## B2b.5R CI verification and failure correction

- CI #343 / run `48505711422`: SUCCESS for the read-only SQLite reconciliation source commit.
- CI #344 / run `48505751265`: FAILED on both hosted OS runners, 1 test failure. The source returned the correct `SEQUENCE_CONFLICT` because the first test fixture reused an occupied request sequence; the test incorrectly expected UNKNOWN.
- Corrected the regression to model the actual missing ACQUIRE receipt at the genesis sequence, where the verified head has advanced without an exact request receipt. This preserves the conservative UNKNOWN expectation.
- CI #345 / run `48505842397`, corrected test head `6a02af11ad0aa83b22b568622ef2c7d6014611a9`: SUCCESS on Ubuntu and Windows hosted runners. Ubuntu: 312 passed / 10 skipped. Windows: 313 passed / 9 skipped.
- The failure and correction are both retained in the journal; #344 is not counted as PASS.

The read-only SQLite reconciliation integration and its corrected tests are now CI-VERIFIED. Native Windows 10 build 19045 LocalSystem acceptance remains NOT RUN.

## B2b.5S — Receipt-bearing ACQUIRE creation

Closed the missing initial ACQUIRE receipt path with `create_request()`. It atomically creates the lease head, genesis ACQUIRE event and persistent request receipt. The genesis payload embeds the receipt fields; the event-chain verifier validates the receipt row, exact operation/event mapping and event hash. ACQUIRE is now represented in the durable request operation map.

Tests verify:
- ACQUIRE receipt exists at generation 1 / sequence 1;
- exact lost-response reconciliation returns COMMITTED_MATCH;
- after restart, historical ACQUIRE still returns COMMITTED_MATCH while the lease remains UNKNOWN and cannot resume.

- Source commit: `55957c2e84078fded1eab2c1073758c6f82bb869`
- Tests commit: `edd51e0411520eb8bacda42d04987163b4b89c87`

Important migration boundary: legacy `create()` still creates an unreceipted bootstrap event. It must not be used for Broker ACQUIRE. Reconciliation of such an unreceipted genesis returns UNKNOWN. The future Broker adapter must use `create_request()`.

CI for the ACQUIRE receipt commits is pending readback. No PASS-CI claim yet.

## Final CI readback — B2b.5S ACQUIRE receipt

CI #351 / run `48506243397`, head `6919386d0df9458da1cee1f3aca99dd8e85cbebf`: SUCCESS on both hosted runners.
- Ubuntu Python 3.12: 314 passed / 10 skipped.
- Windows hosted Python 3.12: 315 passed / 9 skipped.
- Windows PowerShell acceptance-script parse, synthetic JUnit gate, and privileged-runner fail-closed checks: SUCCESS.

This head includes the ACQUIRE receipt implementation and tests (`55957c2e`, `edd51e04`) and the preceding B2b.5Q/B2b.5R changes. B2b.5Q receipt persistence, B2b.5R SQLite reconciliation and B2b.5S receipt-bearing ACQUIRE are now SOURCE + CI-VERIFIED within the named workflow.

The Windows runner is hosted Windows, not the required Windows 10 build 19045 LocalSystem machine. Native acceptance remains NOT RUN.


## B2b.5T — Canonical request digest + typed Broker/Journal adapter hardening

A branch re-read confirmed that the typed adapter already existed at `execution_host/r04_broker_journal_adapter.py`, with focused tests at `tests/test_w14_r04_broker_journal_adapter.py`. The earlier audit statement that no adapter existed was stale and has been corrected in the B2b.5T audit document.

The adapter validates typed `PeerBinding` and `Request` objects, checks all binding fields and W14 peer identity, computes the durable binding fingerprint and canonical request digest internally, routes ACQUIRE through `create_request()`, and routes supported subsequent lifecycle operations through `commit_request()`. Its reconciliation path is read-only.

Hardening found a reconciliation gap: the adapter did not compare the supplied binding's canonical fingerprint with the persisted genesis binding before classifying a missing receipt. In the exact pre-request-head case, a different binding could otherwise be classified as NOT_COMMITTED. This is now closed:

- Added `SQLiteLeaseJournal.get_binding_fingerprint()`, which verifies the complete event/receipt chain before exposing the genesis fingerprint.
- Updated `reconcile_validated_ipc_request()` to compare that verified fingerprint with the canonical binding; mismatch or corrupt chain fails closed.
- Added regression tests for a mismatched durable binding at the pre-request head and for corrupted chain evidence.
- Added canonical digest and Broker adapter test modules to the R-04 CI command.

Commits:
- Canonical digest helper: `d45cf0a15c99a6d73cbbe62eb0de5f5ab93bdc47`
- Canonical digest tests: `bccd25970f574029e2fe15713ae57b7ac5e9688e`
- Verified genesis binding accessor: `b5ea68a9ac134dee07104709579da11021391ab9`
- Reconciliation binding fence: `e8ebad225c9a5f07a5ef12db19ee2b961cc7390f`
- Mismatch/corruption regressions: `006ad800eea6262206cd1a21ad8576aab1c61a34`
- CI workflow inclusion: `75bd3f5b2e162305fde42d1bb9b4d871770903ad`
- Audit correction and CI record: `97794b13dc29c0c1a0a5a7f142d33867201add64`, `5a8d7c8930c1fb519b46d1fb1a29a937045a21af`

CI #383 / run `48522689757`: SUCCESS.
- Ubuntu Python 3.12: 394 passed / 10 skipped.
- Windows hosted Python 3.12: 395 passed / 9 skipped.
- Windows PowerShell acceptance-script parse, synthetic JUnit gate, and privileged-runner fail-closed checks: SUCCESS.

Scope limitation remains: this is a typed reference adapter, not a running privileged Broker. It does not authenticate Named Pipe clients, query Windows token/PID/process creation identity, resolve Core Authority, verify machine enrollment/policy, inspect Job Object handles, or authorize worker dispatch. No end-to-end W37 Core → W14 → W10 execution proof is claimed. Native Windows 10 build 19045 LocalSystem acceptance remains NOT RUN.


## B2b.5U — Core Authority admission boundary trace (2026-12-10)

Read-only inspection compared R-04's typed Broker/Journal adapter with the separate Core Execution Authority candidate PR #48.

PR #48 metadata at inspection:
- OPEN / UNMERGED; branch `work/w1111-core-execution-authority-v1-2`.
- head `c70eb2b82f54a000a81263dc519078ddf105f075`.
- Core source `core/execution_authority.py`, blob `163b126178b67c6e0a3f68ba33eaf7b9e6d91503`.
- HTTP route adapter `room_hop_mcp/adapter/execution_authority_http.py`, blob `8cb21fadf6bf2318f4884d368b77f2abf796b807`.
- Legacy Host `execution_host/host.py`, blob `4a8f2fee6ab8f8a481c0224d0a16d0c1b49aace4`.
- WEE bridge `execution_host/wee_bridge.py`, blob `eec29b8f43d907e06551329f4ed9e350f51352dc`.
- Authority tests `tests/test_execution_authority.py`, blob `4ea5158c07df1e66183a6fbe7a6f79042332605d`.

Confirmed source defect: `ExecutionAuthority.record_run()` validates only source-hash syntax after grant validation and does not compare the supplied source hash with the Work policy's immutable grant-bound hash. The HTTP route accepts the supplied hash. The PR #48 test issues a grant with `"a" * 64`, posts `"b" * 64`, and asserts HTTP 200. This is a deterministic test-level defect, not a live exploit claim.

Confirmed integration gap: inspected WEE bridge still sends caller-populated WorkContext JSON and relies on `authorized is True`; it does not send/validate a Core bearer grant on the actual W14 request path. Thus Core grant issuance, W14 Host and WEE bridge are not proven as one enforcement path. The Core authority candidate is a separate open PR and is not integrated into PR #100.

Audit record: `docs/work-70/WP-CO-05_R04_B2B5U_CORE_AUTHORITY_ADMISSION_AUDIT_20261210.md`, commit `bebca97aa3d8b7328d244cce9e213726d3e54435`.

PR #100 head `e00cfd623f24a23e75186e148aec803fc1448ff3`, CI #386 / run `48522972711`: SUCCESS — Ubuntu 394 passed / 10 skipped; Windows hosted 395 passed / 9 skipped; acceptance script parse, synthetic JUnit gate and privileged runner fail-closed checks SUCCESS. This CI validates PR #100 R-04 scoped tests only; it does not validate or repair PR #48.

Decision: do not import or merge PR #48 Core source into PR #100. Keep Core Authority admission BLOCKED until source-hash pinning/comparison, Host grant enforcement, WEE bridge adaptation, mounted-route proof and independent review are complete. R-04 Core admission adapter is NOT IMPLEMENTED. No runtime endpoint, service credential or bearer token was accessed. No worker dispatch or deployment occurred. Native Win10 19045 LocalSystem acceptance remains NOT RUN.


## Task 4 — WS/EV Threat Model baseline (2026-12-10)

Recorded `docs/work-70/WP-CO-05_R04_THREAT_MODEL_WS_EV_20261210.md`, commit `fc5171f8c31af0350682a10c523cc80571ad5518`.

Threat actors and boundaries:
- Compromised Worker: arbitrary code under Worker token and write only to assigned output; must not mutate Snapshot/ancestors/ACLs/Evidence or obtain Broker handles/keys. Explicitly cannot guarantee semantic truth of its own execution result.
- Compromised W14: may orchestrate and call Broker IPC, and influence pre-seal input; must not self-issue authority, mutate sealed data, sign evidence, or redispatch UNKNOWN. DoS remains possible.
- Ordinary Windows user: must not read/write protected WS/EV. Effective access depends on ancestor inheritance, groups, privileges, owners, shares and handles; leaf DACL alone is insufficient.
- Local Administrator: outside prevention boundary. Post-event detection is conditional on an independent trust anchor and monotonic/remote counter; local-only key/log/counter are replaceable or rollbackable.

Identity decision is explicitly `BLOCKED / UNVERIFIED` for Broker, W14 and Worker. Existing LocalSystem source guards/test fixtures do not approve LocalSystem as a production identity; LocalService + service SID remains a candidate only. Broker implementation and W14 authenticated IPC/service identity are not proven; Worker token provisioning/native acceptance is not proven.

WS/EV requirements WS-01..WS-04 and EV-01..EV-05 now trace to adversaries and native verification gates. No implementation PASS is claimed. ACL inheritance and actual account privileges require native Windows 10 build 19045 tests under each selected identity.

No service/account/ACL/privilege/key/process changes, no deployment, no native acceptance. W14 HTTP 503 and G1 remain CLOSED; PR #100 remains OPEN/DRAFT/UNMERGED.


## B2b.5V — Identity & Permission Verification Matrix (2026-12-11)

Added specification and test contract:
- File: docs/work-70/WP-CO-05_R04_B2B5V_IDENTITY_PERMISSION_MATRIX_20261211.md
- Commit: 56c31c445c9247fdd3bf4b9ef4129d9be52eb702

The document converts Threat Model WS-01..WS-04 and EV-01..EV-05 into:
- Explicit identity decision register for Core Authority, Broker, W14 and Worker.
- Required observations for account/logon type, service SID, TokenUser SID, groups/restricted SIDs, privileges, integrity level, session/logon identity and process creation identity.
- Resource/permission matrix for Broker IPC, Snapshot, Worker output, Evidence, SQLite receipts, machine policy, signing key, Job Object, SCM configuration and protected ACL/owner.
- Ancestor-to-leaf ACL inspection scope; effective access must be tested with actual process tokens, not inferred from leaf DACL or an unrelated interactive shell.
- Test IDs ID-01..ID-02, ACL-01..ACL-07, IPC-01..IPC-03, JOB-01..JOB-02 and EV-01..EV-05, including positive and negative controls.
- Explicit PASS/FAIL/BLOCKED/NOT RUN semantics and native acceptance preconditions.

Identity decisions remain BLOCKED / UNVERIFIED for Core topology, Broker, W14 and Worker. No account, service, ACL, privilege, key, process, deployment or runtime was changed. Native Windows 10 build 19045 acceptance remains NOT RUN.

CI #390 / run 48524829713 was rechecked:
- Ubuntu Python 3.12: 394 passed, 10 skipped.
- Windows hosted Python 3.12: 395 passed, 9 skipped.
- PowerShell acceptance-script parse: SUCCESS.
- Synthetic JUnit gate cases: SUCCESS.
- Privileged runner fail-closed check: SUCCESS.
This is scoped hosted CI evidence only; it does not prove actual service identities, inherited ACLs, privileged provisioning, Job Object containment, or native Windows 10 acceptance.

Current PR #100 was re-read after branch activity: OPEN / DRAFT / UNMERGED; head at verification time ddabd6cd3647a8b650f66c9eb102426d0a5c4965. The B2b.5V file commit advances the branch after that snapshot; re-read PR metadata before recording a later head SHA.

Disposition unchanged: W14 HTTP 503 and G1 CLOSED; Layer B BLOCKED; Layer C NOT RUN; no merge or deployment.


## B2b.5V / B2b.5W — Identity matrix and Core Grant source-binding remediation (2026-12-11)

### B2b.5V
- Added docs/work-70/WP-CO-05_R04_B2B5V_IDENTITY_PERMISSION_MATRIX_20261211.md.
- Commit: 56c31c445c9247fdd3bf4b9ef4129d9be52eb702.
- Defines identity register for Core Authority, Broker, W14 and Worker; required process-token/service observations; protected-resource permission matrix; ancestor-to-leaf ACL inspection; tests ID/ACL/IPC/JOB/EV; native PASS/FAIL/BLOCKED/NOT RUN rules.
- Actual identities and Core deployment topology remain BLOCKED / UNVERIFIED. No account or service was selected.

CI #390 / run 48524829713 was rechecked and completed SUCCESS:
- Ubuntu Python 3.12: 394 passed, 10 skipped.
- Windows hosted Python 3.12: 395 passed, 9 skipped.
- Windows PowerShell acceptance-script parse, synthetic JUnit gate and privileged-runner fail-closed check: SUCCESS.
- Hosted CI only; no native Win10 19045 identity/ACL/Job Object acceptance.

### B2b.5W
A correction was appended to the B2b.5U audit in commit 470c1ba7eac54a73dc55820f0ff48034e8b973bb. PR #48 includes a newer candidate WEE → Core Grant → W13/W12 Host online-validation path in 13/EXECUTION-HOST-INFRASTRUCTURE, with bridge and end-to-end tests. The prior statement that the WEE bridge had no online Grant path was too broad because it described the legacy root-level bridge. The newer candidate path is not proven to be the mounted production W14 runtime and is not integrated into R-04 Broker admission.

Confirmed remaining Core defect: GRANT_ISSUED did not snapshot Work execution binding; validate_grant_token resolved the current Work policy; record_run accepted a syntactically valid but mismatching source hash. Existing test expected HTTP 200 for a Grant issued with hash A and a run submitted with hash B.

An isolated stacked draft PR #101 was created:
- Branch: work/w1111-core-grant-source-pin-fix-20261211.
- PR: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/pull/101
- Base: PR #48 candidate branch work/w1111-core-execution-authority-v1-2.
- Tested commit: dcda53c228c7b414d1fa164aeef87507d342c5bf.
- Current head after adding a further legacy-grant regression test: 431187f0a61ee8c886ad648aba55e3755e78c87d.
- PR #101 remains OPEN / DRAFT / UNMERGED. PR #48 was not modified or merged.

Patch behavior:
- Snapshots Work name, workspace root, execution workspace, evidence root and source hash into the append-only GRANT_ISSUED event.
- Grant validation returns issuance-time fields and fails closed for legacy grants lacking the binding.
- record_run compares submitted source hash with the grant-bound digest using constant-time comparison.
- Mismatch appends RUN_REJECTED, does not append RUN_RECORDED, and returns HTTP 403.
- Matching digest records RUN_RECORDED.

CI runs for tested commit dcda53c...:
- Push run #156 / 48646860644: SUCCESS.
- Pull-request run #157 / 48646890515: SUCCESS.
- Core authority + Host authority + Core HTTP: 21 passed, 1 warning.
- W12 canonical Host: 6 passed.
- W13 Core-grant bridge / Host integration / WEE-W13-W12 E2E: 14 passed, 1 warning.
- 41 passed across the three pytest invocations in each run.
- The additional legacy-grant fail-closed test was added after these runs at head 431187f...; no completed workflow for that latest head has yet been observed. Do not claim that added test PASS.

New document: docs/work-70/WP-CO-05_R04_B2B5W_CORE_AUTHORITY_ENFORCEMENT_REMEDIATION_20261211.md, commit 716e78451ef980c6f23ceba243a160dbe86caede.

### Disposition
- B2b.5V specification: RECORDED; native identity/ACL acceptance BLOCKED.
- B2b.5W source-hash fix: isolated candidate; tested commit CI PASS; latest follow-up test pending CI.
- PR #100 remains OPEN / DRAFT / UNMERGED; no Core source imported.
- PR #48 and PR #101 remain OPEN / DRAFT / UNMERGED.
- Core → R-04 Broker verifier/mapping remains NOT IMPLEMENTED / BLOCKED.
- W14 HTTP 503 and G1 CLOSED; Layer B BLOCKED; Layer C NOT RUN.
- Native Windows 10 build 19045 acceptance NOT RUN.
- No service, account, ACL, privilege, key, process, deployment or production runtime was changed.


### CI evidence correction — PR #101 (2026-12-11)

The B2b.5W audit addendum was updated in commit a91b6d63c000370bb9710fe34a8a91a803e64b52:
- Push run #156 / 48646860644: SUCCESS.
- Pull-request run #157 / 48646890515: SUCCESS.
- 21 passed (Core authority/Host/Core HTTP) + 6 passed (W12 canonical Host) + 14 passed (W13 Grant bridge/Host integration/E2E) = 41 passed per run.
- These runs tested commit dcda53c228c7b414d1fa164aeef87507d342c5bf.
- Current PR #101 head is 431187f0a61ee8c886ad648aba55e3755e78c87d after adding a legacy-Grant fail-closed test. No completed CI run for this latest head is yet confirmed. Do not extend the earlier CI PASS to the added test.

PR #100 head at this journal update: a91b6d63c000370bb9710fe34a8a91a803e64b52, OPEN / DRAFT / UNMERGED.


### Final PR #101 head CI update — 2026-12-11

The follow-up legacy-Grant test is now verified on current PR #101 head 431187f0a61ee8c886ad648aba55e3755e78c87d:
- Pull-request run #159 / 48647144423: SUCCESS.
- Core authority + Host authority + Core HTTP: 22 passed, 1 warning.
- W12 canonical Host: 6 passed.
- W13 Grant bridge / Host integration / WEE-W13-W12 E2E: 14 passed, 1 warning.
- Total: 42 passed across three pytest invocations.
- GitHub job conclusion: SUCCESS. A post-job cache warning was present, but all test invocations completed and the workflow job remained successful.

B2b.5W current status is now HOSTED CI PASS at PR #101 head 431187f... (not merely pending). The patch remains an isolated draft stacked on PR #48 and is not merged. It does not complete R-04 Broker admission or native Win10 acceptance.
