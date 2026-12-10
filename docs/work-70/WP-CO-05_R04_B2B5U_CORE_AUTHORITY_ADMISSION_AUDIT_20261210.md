# WP-CO-05 R-04 — B2b.5U Core Authority Admission Boundary Audit

Date: 2026-12-10
Task: 4
Target: PR #100 / R-04
Status: SOURCE TRACE COMPLETE; ADMISSION CONTRACT BLOCKED ON UPSTREAM AUTHORITY DEFECTS; NO INTEGRATION CLAIM

## 1. Executive finding

The R-04 typed IPC-to-journal adapter is a non-authoritative receipt adapter. It validates structural equality between `PeerBinding` and `Request`, computes unkeyed consistency digests, and persists lifecycle receipts. It does not establish that the Work Grant, Machine enrollment, policy, execution, snapshot, workspace root or Job identity were authorized by Core or verified by Windows.

A Core execution-authority implementation exists on separate PR #48 (branch `work/w1111-core-execution-authority-v1-2`, head `c70eb2b82f54a000a81263dc519078ddf105f075`). PR #48 is OPEN and UNMERGED. It is not part of PR #100 and must not be silently treated as an integrated dependency.

## 2. Exact upstream source evidence

Inspected PR #48 at head `c70eb2b82f54a000a81263dc519078ddf105f075`:

- `core/execution_authority.py`, blob `163b126178b67c6e0a3f68ba33eaf7b9e6d91503`.
- `room_hop_mcp/adapter/execution_authority_http.py`, blob `8cb21fadf6bf2318f4884d368b77f2abf796b807`.
- `execution_host/host.py`, blob `4a8f2fee6ab8f8a481c0224d0a16d0c1b49aace4`.
- `execution_host/wee_bridge.py`, blob `eec29b8f43d907e06551329f4ed9e350f51352dc`.
- `tests/test_execution_authority.py`, blob `4ea5158c07df1e66183a6fbe7a6f79042332605d`.
- `tests/test_execution_host_authority.py`, blob `f83ec99e1f95e5bc1ee4203b1e0dd608ba4e9d37`.

Core grant issuance binds Work ID, identity, purpose, max timeout, expiry and a bearer-token hash. The policy also returns configured workspace/evidence paths and `source_sha256`. The inspected Core authority does not bind Machine enrollment, W14 execution ID, R-04 lease generation, snapshot, workspace-root identity, Job Object identity, or a canonical R-04 request nonce into the grant record.

The grant is a bearer token validated online by Core. This is distinct from the R-04 local SQLite receipt chain; neither one substitutes for the other.

## 3. Confirmed upstream source-hash defect

In `core/execution_authority.py::record_run()`, the implementation:
1. validates the grant token;
2. loads the issued grant;
3. validates only that caller-supplied `source_sha256` has 64 lowercase hex characters;
4. appends the supplied value to `RUN_RECORDED`.

It does not compare the submitted source hash with the immutable `source_sha256` stored in the Work policy or grant issuance.

The HTTP route `POST /works/{work_id}/execution-grants/{grant_id}/runs` calls this method. The PR #48 test `test_http_grant_flow_is_authenticated_and_work_scoped` explicitly issues a grant with source hash `"a" * 64`, submits `"b" * 64`, and asserts HTTP 200 with the mismatching hash recorded. This is a deterministic regression demonstrating the missing binding check; it is not a claim of a live runtime exploit.

Disposition: upstream Core authority is NOT ACCEPTABLE as the R-04 admission authority until this defect is fixed and covered by a negative test. Do not work around it by trusting a returned `authorized: true` field or caller-supplied digest.

## 4. Confirmed integration gap

The inspected `execution_host/wee_bridge.py` still requires `authorized` in a caller-provided WorkContext and sends WorkContext JSON to `/execute`. It does not attach a Core grant ID, bearer token, purpose, source digest, or a fresh online validation result. The inspected legacy `execution_host/host.py` remains based on `validate_context()` and local execution. Therefore the Core grant service, W14 Host, and bridge are not proven to form one enforcement path.

PR #48 is itself open/unmerged, and its feature branch must not be confused with the source state of PR #100 or the deployed Core/W14 runtime.

## 5. Required B2b.5U admission contract

Before any R-04 request can be admitted, the future trusted Broker boundary must obtain an online Core validation response over an authenticated private channel and validate, at minimum:

- Core issuer / authority identity and API protocol version;
- Grant ID, Work ID, service identity, purpose, expiry and active/revoked status;
- immutable source SHA-256 and Work policy revision;
- caller identity authorized for the Work and purpose;
- explicit execution ID and request nonce binding;
- Machine enrollment ID and policy epoch resolved from authoritative registries, not copied from the request;
- R-04 lease ID/generation and one-time ACQUIRE request binding;
- Snapshot ID and measured content digest;
- Workspace root identity and protected namespace profile;
- Job Object identity/configuration acquired and verified by Broker;
- maximum timeout and allowed operation set;
- freshness/replay semantics and revocation behavior.

Core Grant admission and Windows Broker enforcement are separate proof domains:
- Core proves that a service identity may request a bounded Work/purpose operation.
- Broker proves that the actual Windows process, token, snapshot, ACLs and Job Object enforce the approved execution boundary.
- SQLite receipt proves what the local journal committed, not that Core or Windows authorization occurred.

Any missing, stale, mismatched, unverifiable, or revoked claim must return BLOCKED before worker creation. No caller boolean, JSON field, unkeyed hash, receipt ID, or W14 assertion may substitute for the corresponding authority evidence.

## 6. Required upstream corrections / gates

PR #48 owner must:
1. Pin source SHA-256 immutably into the issued grant record (or a policy revision whose digest is immutable for the grant lifetime).
2. Make `record_run()` compare submitted digest to the grant-bound digest and reject mismatch.
3. Add tests for wrong source digest, policy revision drift, expired/revoked grant, wrong Work, wrong purpose, and grant replay.
4. Ensure the Host validates the same grant-bound digest against the actual source tree immediately before execution and binds the result to the same execution ID.
5. Replace caller-controlled `authorized` with online Core grant validation on the actual Host request path.
6. Update the WEE bridge to pass grant material securely (never log/store raw bearer token) and remove boolean-only authorization.
7. Demonstrate the routes are mounted in the exact Core entrypoint and that the runtime reports Core authority configured and reachable.

R-04 integration then requires a separately reviewed Broker-side Core verifier, with typed response validation and mapping from Core grant claims to the durable `PeerBinding`. It must not import a candidate Core module from PR #48 without explicit source reconciliation and independent review.

## 7. Decision

- B2b.5Q–S and B2b.5T receipt/digest mechanics remain scoped local-journal evidence.
- R-04 Broker/Journal adapter remains a typed reference adapter, not the privileged Broker.
- Core Authority admission is BLOCKED by upstream source-hash mismatch and missing Host/bridge integration.
- No Core code from PR #48 was changed or merged.
- No PR #48 branch was rebased or imported into PR #100.
- No grant was issued, no credential/token was read, and no runtime endpoint was called.
- No worker dispatch, service installation, privilege/ACL change, deployment or merge was performed.

## 8. Current CI and PR evidence

PR #100 head at inspection: `e00cfd623f24a23e75186e148aec803fc1448ff3`, OPEN / DRAFT / UNMERGED.

CI #386 / run `48522972711` on that head: SUCCESS.
- Ubuntu Python 3.12: 394 passed / 10 skipped.
- Windows hosted Python 3.12: 395 passed / 9 skipped.
- Windows acceptance-script parse, synthetic JUnit gate, and privileged-runner fail-closed checks: SUCCESS.
- The Ubuntu workflow intentionally skips privileged native acceptance steps; hosted Windows still does not provide LocalSystem Win10 build 19045 acceptance.

PR #48: OPEN / UNMERGED, head `c70eb2b82f54a000a81263dc519078ddf105f075`. The source defect and integration gap above are based on read-only source/test inspection, not execution of PR #48's test suite in this turn.

## 9. Status

- B2b.5U source trace: DONE.
- Core grant source-hash binding: BLOCKED.
- Core ↔ W14 Host ↔ WEE bridge: NOT INTEGRATED / NOT PROVEN.
- Core ↔ R-04 Broker admission: NOT IMPLEMENTED.
- R-04 typed receipt adapter: CI PASS at scoped test level.
- Native Windows 10 build 19045 LocalSystem: NOT RUN.
- W14 HTTP 503 hard gate: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.
- Protected execution: DENY / NOT RELEASED.

[KÝ: XU | COORDINATOR]


## 10. Correction — separate W13/W12 Core-grant execution path found in PR #48 (2026-12-11)

A broader changed-file inventory and source trace of PR #48 found a newer W13/W12 execution-host candidate stack under the numbered directories. The earlier Section 4 statement was too broad because it inspected the legacy root-level execution_host/wee_bridge.py and execution_host/host.py without accounting for this separate candidate path.

Additional exact source evidence at PR #48 head c70eb2b82f54a000a81263dc519078ddf105f075:
- 13/EXECUTION-HOST-INFRASTRUCTURE/04_CODE/execution_host/wee_bridge.py, blob 712170a82cdd8a3b910fe4cadca6f13b91f129a9.
- 13/EXECUTION-HOST-INFRASTRUCTURE/04_CODE/execution_host/server.py, blob b0d8308121a63332e1f0dcbff15e6f0da9c273e0.
- 13/EXECUTION-HOST-INFRASTRUCTURE/04_CODE/execution_host/host.py, blob 78a5620364c1e5da1e33033b5f1035509e2d0398.
- 13/EXECUTION-HOST-INFRASTRUCTURE/05_TEST/test_core_wee_w13_w12_e2e.py, blob 42e8e86002f62aac02fba8da244cecec6d1c29c3.
- 13/EXECUTION-HOST-INFRASTRUCTURE/05_TEST/test_wee_8031_bridge.py, blob e5e15c85a08ce5ee7bfc30f2775175b4bda8db27.
- Core source remains core/execution_authority.py, blob 163b126178b67c6e0a3f68ba33eaf7b9e6d91503.

Corrected findings:
1. The newer WEE bridge obtains a short-lived Core grant using its configured service credential, validates the returned Grant ID/Work ID/purpose, and sends the bearer Grant to the execution host. It does not forward caller-provided workspace paths or the caller's authorized boolean as authority.
2. The newer W13/W12 Host server requires the Grant bearer token, calls Core online through CoreAuthorityClient before execution, uses Core-returned canonical Work paths and source hash, hashes the actual workspace before execution, and records the run back to Core.
3. The PR #48 candidate includes bridge tests for Core denial/no Host call and an end-to-end test that exercises a real Core FastAPI TestClient with a localhost Host HTTP server. These are candidate source/test evidence, not proof that this stack is the mounted production W14 runtime or deployed Core route.
4. The legacy root-level execution_host/wee_bridge.py and execution_host/host.py remain separate older paths and must not be conflated with the newer 13/ W13/W12 stack.
5. The source-hash defect in Core record_run() remains confirmed and independent: the grant issuance event does not snapshot the Work source binding; validate_grant_token() resolves source_sha256 from the current in-memory Work policy; record_run() validates only hash syntax and appends a caller-supplied mismatch. The existing test still issues source hash "a"*64, submits "b"*64, and expects HTTP 200.

Updated integration disposition:
- PR #48 contains a candidate WEE → Core Grant → W13/W12 Host online validation path and local integration tests.
- That path is not yet proven to be the active/mounted W14 runtime, is not integrated into PR #100, and has not been accepted as the R-04 Broker admission boundary.
- Core grant-bound source hash remains BLOCKED until the issuance-time binding is immutable, mismatches are rejected and audited, and policy drift is covered by regression tests.
- The separate R-04 Broker still needs its own reviewed Core verifier and mapping from Grant claims to durable PeerBinding/lease/snapshot/Job identity. The candidate W13/W12 tests do not prove those R-04 bindings.

A separate stacked draft PR #101 was opened from PR #48's exact head to isolate the source-hash correction:
- Branch: work/w1111-core-grant-source-pin-fix-20261211.
- PR #101: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/pull/101.
- PR #101 base: work/w1111-core-execution-authority-v1-2.
- Source change snapshots Work binding fields, including source_sha256, in GRANT_ISSUED; validation reads the issuance-time snapshot and fails closed for legacy grants missing it; record_run compares the submitted digest with the grant-bound digest; mismatch appends RUN_REJECTED and does not append RUN_RECORDED.
- Tests cover issuance-time binding stability, direct mismatch rejection/audit, HTTP 403 on mismatch, and successful matching-hash recording.
- PR #101 is OPEN / DRAFT / UNMERGED. Its CI result has not yet been confirmed. No merge or deployment.

This correction narrows the earlier integration-gap statement; it does not remove the source-hash blocker or establish production runtime integration.


## 11. CI update for isolated source-hash remediation (2026-12-11)

The earlier Section 10 correction was written before CI completed. Updated evidence:
- PR #101 tested commit dcda53c228c7b414d1fa164aeef87507d342c5bf.
- Push run #156 / 48646860644: SUCCESS.
- Pull-request run #157 / 48646890515: SUCCESS.
- Core authority + Host authority + Core HTTP tests: 21 passed, 1 warning.
- W12 canonical Host tests: 6 passed.
- W13 Core-grant bridge, Host integration and WEE/W13/W12 E2E tests: 14 passed, 1 warning.
- Total: 41 passed across the three pytest invocations per run.

The tested commit includes the issuance-time Work binding snapshot, fail-closed Grant validation from the immutable issuance record, source-hash equality check, RUN_REJECTED audit event, direct mismatch test and HTTP 403 regression.

A further legacy-Grant regression test was then added at PR #101 current head 431187f0a61ee8c886ad648aba55e3755e78c87d. No completed workflow for that latest head has yet been observed. Therefore:
- The source-hash remediation at tested commit dcda53c... has scoped hosted CI PASS.
- The additional legacy-Grant test at current head 431187f... remains NOT CI-VERIFIED.
- PR #101 remains OPEN / DRAFT / UNMERGED; no merge or deployment.

PR #100 latest head after B2b.5V, B2b.5W documents and Build Journal update: 7cff558b860f28acc3223e0d932acfd9346fbf03, OPEN / DRAFT / UNMERGED.

This CI update does not establish native Windows 10 build 19045 acceptance or R-04 Broker admission. The latter still requires a separately reviewed Core verifier and binding to R-04 lease, machine, snapshot, workspace and Job Object identities.


## 12. Latest PR #101 head CI — legacy Grant fail-closed test verified (2026-12-11)

The latest PR #101 head 431187f0a61ee8c886ad648aba55e3755e78c87d completed Pull Request workflow run #159 / 48647144423 with conclusion SUCCESS:
- Core authority + Host authority + Core HTTP tests: 22 passed, 1 warning.
- W12 canonical Host tests: 6 passed.
- W13 Core-grant bridge, Host integration and WEE/W13/W12 E2E tests: 14 passed, 1 warning.
- 42 passed across the three pytest invocations.
- The added legacy-Grant test confirms that a grant lacking issuance-time Work binding fails closed rather than resolving from the current policy.

The workflow log contains a post-job cache warning; GitHub reports the job and workflow as SUCCESS and all three pytest invocations completed with the counts above.

Updated source-hash disposition:
- PR #101 head 431187f...: scoped hosted CI PASS for immutable issuance-time binding, mismatch rejection/audit, matching-hash recording, policy-drift resistance and legacy-grant fail-closed behavior.
- PR #101 remains OPEN / DRAFT / UNMERGED, stacked on PR #48.
- PR #48 remains OPEN / DRAFT / UNMERGED; no merge/deployment occurred.
- R-04 Broker admission remains NOT IMPLEMENTED / BLOCKED; no Core source has been imported into PR #100.
- Native Windows 10 build 19045 acceptance remains NOT RUN.
