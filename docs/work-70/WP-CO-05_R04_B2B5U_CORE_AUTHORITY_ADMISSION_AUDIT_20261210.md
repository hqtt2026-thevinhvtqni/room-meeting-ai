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
