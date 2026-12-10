# WP-CO-05 R-04 — B2b.5W Core Authority Enforcement Remediation

Date: 2026-12-11  
Status: SOURCE FIX CANDIDATE IMPLEMENTED ON ISOLATED STACKED PR; HOSTED CI PASS FOR TESTED COMMIT; FINAL FOLLOW-UP TEST NOT YET RE-RUN  
Task: 4 / WP-CO-05 / R-04  
Related: PR #48 (Core Authority candidate), PR #101 (isolated source-hash fix), PR #100 (R-04 Broker candidate)

## 1. Corrected architecture finding

A broader read of PR #48 identified a separate newer W13/W12 execution-host candidate stack under 13/EXECUTION-HOST-INFRASTRUCTURE. The earlier B2b.5U audit overgeneralized from the legacy root-level execution_host/wee_bridge.py and execution_host/host.py.

At PR #48 head c70eb2b82f54a000a81263dc519078ddf105f075, the newer candidate contains:
- WEE bridge obtains a short-lived Core Grant using a configured service credential, validates Grant ID/Work ID/purpose, and sends the bearer Grant to the Host.
- Host requires the bearer Grant and calls Core online before execution.
- Host uses Core-returned canonical Work paths and source binding, hashes the actual workspace before execution, and records the result back to Core.
- Integration tests exercise Core FastAPI routes and a localhost Host HTTP server; bridge tests verify Core denial prevents a Host network call.

Relevant source:
- 13/EXECUTION-HOST-INFRASTRUCTURE/04_CODE/execution_host/wee_bridge.py — blob 712170a82cdd8a3b910fe4cadca6f13b91f129a9.
- 13/EXECUTION-HOST-INFRASTRUCTURE/04_CODE/execution_host/server.py — blob b0d8308121a63332e1f0dcbff15e6f0da9c273e0.
- 13/EXECUTION-HOST-INFRASTRUCTURE/04_CODE/execution_host/host.py — blob 78a5620364c1e5da1e33033b5f1035509e2d0398.
- 13/EXECUTION-HOST-INFRASTRUCTURE/05_TEST/test_core_wee_w13_w12_e2e.py — blob 42e8e86002f62aac02fba8da244cecec6d1c29c3.
- 13/EXECUTION-HOST-INFRASTRUCTURE/05_TEST/test_wee_8031_bridge.py — blob e5e15c85a08ce5ee7bfc30f2775175b4bda8db27.

This is candidate code and test evidence only. It does not prove that this path is the mounted production W14 runtime, that Core is deployed/reachable in the target environment, or that the path is integrated into R-04 Broker admission.

## 2. Remaining confirmed defect: source hash is not bound to the Grant

At PR #48 source head c70eb2b82f54a000a81263dc519078ddf105f075:
- Work policy includes source_sha256.
- Grant issuance did not persist the Work execution binding into the immutable GRANT_ISSUED event.
- validate_grant_token() resolved execution binding fields from the current in-memory Work policy, so a later policy/config change could redefine an already-issued Grant.
- record_run() checked only SHA-256 syntax and appended the caller-supplied digest without comparing it with the Grant-bound Work source.
- The existing HTTP test issued a Grant for source hash A, submitted source hash B, and expected HTTP 200.

This is a deterministic source/test defect, not a claim of a live exploit.

## 3. Isolated remediation candidate

An isolated branch and stacked draft PR were created; PR #48 itself was not modified or merged.

- Branch: work/w1111-core-grant-source-pin-fix-20261211.
- PR #101: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/pull/101
- Base: work/w1111-core-execution-authority-v1-2 (PR #48 candidate branch).
- Tested source/test commit: dcda53c228c7b414d1fa164aeef87507d342c5bf.
- Current PR #101 head after a further legacy-grant regression test: 431187f0a61ee8c886ad648aba55e3755e78c87d.
- PR #101 remains OPEN / DRAFT / UNMERGED.

### 3.1 Source changes

1. At Grant issuance, append Work binding fields to GRANT_ISSUED: work_name, workspace_root, execution_workspace, evidence_root and source_sha256.
2. validate_grant_token() returns those fields from the verified issuance event, not from the mutable current Work policy.
3. A legacy Grant without an issuance-time binding fails closed with execution_grant_policy_binding_missing; no fallback to today's policy is allowed.
4. record_run() revalidates the bearer Grant, validates submitted digest syntax, and compares submitted source_sha256 with the immutable Grant-bound digest using hmac.compare_digest().
5. On mismatch, append RUN_REJECTED with grant/work/identity, reason, expected digest and submitted digest; do not append RUN_RECORDED; return PermissionError so the HTTP route denies with 403.
6. Matching source digest continues to record RUN_RECORDED.

No bearer token is written to RUN_REJECTED.

### 3.2 Regression tests

Added:
- Grant binding is snapshotted at issuance; changing in-memory Work policy after issuance does not change the validated Grant source hash or workspace path.
- Direct source-hash mismatch raises execution_source_hash_mismatch and appends RUN_REJECTED only.
- HTTP source-hash mismatch returns 403; matching hash returns 200.
- A follow-up test at current PR #101 head checks that legacy grants without issuance-time binding fail closed.

## 4. CI evidence and exact scope

Two GitHub Actions runs completed SUCCESS for tested commit dcda53c228c7b414d1fa164aeef87507d342c5bf:
- Push run #156 / 48646860644: SUCCESS.
- Pull-request run #157 / 48646890515: SUCCESS.

Each run reported:
- Core authority + Host authority + Core HTTP tests: 21 passed, 1 warning.
- W12 canonical host tests: 6 passed.
- W13 Core-grant bridge, Core-grant Host integration and WEE/W13/W12 end-to-end tests: 14 passed, 1 warning.
- Aggregate test cases: 41 passed across the three pytest invocations.
- Job conclusion: SUCCESS.

Important limitation: the additional legacy-grant fail-closed test was added after those two runs, at current PR #101 head 431187f0a61ee8c886ad648aba55e3755e78c87d. No completed CI run has yet been observed for that latest head. The source code itself is unchanged from the tested commit; the added test remains NOT RUN in CI until a workflow run for the latest head is confirmed.

The hosted tests establish the candidate code contracts and the in-process/localhost integration path only. They do not establish production deployment, mounted route provenance, Windows service identity, native ACLs, LocalSystem behavior, Job Object containment, or Windows 10 build 19045 acceptance.

## 5. R-04 admission still requires separate work

Even after PR #101 is reviewed and merged into its candidate parent, it does not complete R-04 admission. The R-04 Broker still needs a separately reviewed verifier and a typed mapping from verified Core Grant claims to:
- durable PeerBinding and lease ID/generation;
- one-time ACQUIRE request ID/nonce and canonical request digest;
- Machine enrollment and policy epoch;
- Snapshot ID/content digest and Workspace root identity;
- Broker-authenticated W14 peer identity;
- Job Object identity and actual Worker token;
- operation-specific authorization, revocation and replay/UNKNOWN behavior.

No untrusted caller boolean, caller-selected SID, WorkContext JSON, unkeyed digest, or local receipt may replace Core or Windows authority evidence.

## 6. Required review gates for PR #101

- Verify immutable issuance-time binding is included in every newly issued Grant.
- Verify legacy grants fail closed and require re-issuance.
- Verify source mismatch returns 403, records RUN_REJECTED and never records RUN_RECORDED.
- Verify matching digest records RUN_RECORDED.
- Verify Work path and source binding do not drift during the Grant lifetime.
- Verify expiry/revocation and Work/purpose/identity mismatch remain fail-closed.
- Re-run the workflow on the latest PR #101 head and inspect all test invocations.
- Independent review of append-only audit semantics, concurrent policy mutation and Grant lifecycle race conditions.

## 7. Current disposition

- B2b.5W source-hash remediation: IMPLEMENTED AS ISOLATED CANDIDATE.
- Tested commit dcda53c...: HOSTED CI SUCCESS.
- Current PR #101 head 431187f...: FOLLOW-UP LEGACY TEST NOT YET CI-VERIFIED.
- PR #48: OPEN / DRAFT / UNMERGED; not modified or merged.
- PR #101: OPEN / DRAFT / UNMERGED; stacked on PR #48.
- PR #100: OPEN / DRAFT / UNMERGED; no Core code imported.
- Core → W13/W12 online Grant path: candidate integration tests PASS; production deployment/mounting NOT PROVEN.
- Core → R-04 Broker admission: NOT IMPLEMENTED / BLOCKED.
- W14 HTTP 503 and G1: CLOSED.
- Layer B: BLOCKED. Layer C: NOT RUN.
- Native Windows 10 build 19045 acceptance: NOT RUN.
- No service, account, ACL, privilege, key, process, deployment or production runtime was changed.

[KÝ: XU | COORDINATOR]


## 8. Latest-head CI verification update (2026-12-11)

The follow-up legacy-Grant fail-closed test is now included in the current PR #101 head and has completed CI:
- Current PR #101 head: 431187f0a61ee8c886ad648aba55e3755e78c87d.
- Pull-request workflow run #159 / 48647144423: SUCCESS.
- Core authority + Host authority + Core HTTP tests: 22 passed, 1 warning.
- W12 canonical Host tests: 6 passed.
- W13 Core-grant bridge, Host integration and WEE/W13/W12 E2E tests: 14 passed, 1 warning.
- Total: 42 passed across the three pytest invocations.
- GitHub job conclusion: SUCCESS.

This supersedes the earlier statement that the legacy-grant test was awaiting CI. The workflow log includes a post-job cache warning, but the GitHub Actions job and workflow run concluded SUCCESS; the three pytest invocations completed with the counts above.

Current disposition: PR #101 source-hash patch and legacy-grant fail-closed regression are HOSTED CI PASS at head 431187f...; still OPEN / DRAFT / UNMERGED. This does not prove native Windows acceptance or R-04 Broker admission.
