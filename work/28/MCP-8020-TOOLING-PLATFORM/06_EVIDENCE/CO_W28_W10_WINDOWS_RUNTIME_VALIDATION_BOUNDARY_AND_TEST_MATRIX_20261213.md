# W28 × W10 — Windows Runtime Validation Boundary and Test Matrix
Date: 2026-12-13 (Asia/Ho_Chi_Minh)
Owner: Co — W28 Technical Delivery Owner / Lead Implementer
Status: INTEGRATION PLAN / NOT EXECUTED / NOT ACCEPTANCE EVIDENCE
Related work: W28 MCP Tooling Platform; W10 Computer Agent

## 1. Purpose and decision

Use W10 Computer Agent as a bounded Windows-side runtime validation client for W28 upload lifecycle, not as an authorization authority, upload backend, or substitute for the W28 service. W10 may generate requests, observe responses, inspect approved process/listener metadata, and collect evidence only through its currently authorized API/operations.

This document is a test boundary and execution plan. It does not claim W10 is connected to W28, that any upload endpoint is live, or that any test has run.

## 2. Readback basis

The following W10 Sandbox artifacts were read:
- `COMPUTER-AGENT/05_TEST/integration/W10_API_COMPATIBILITY_TEST_PLAN_20261206.md`
- `COMPUTER-AGENT/06_EVIDENCE/W10_CROSS_WORK_API_CONTRACT_INVENTORY_20261206.md`
- `COMPUTER-AGENT/06_EVIDENCE/W10_UPSTREAM_DEPENDENCY_RECHECK_20261206.md`

The W28 F04 contract read:
- `MCP-8020-TOOLING-PLATFORM/03_ARCHITECTURE/KA_W28_F04_MCP8030_BINARY_UPLOAD_HANDLER_CONTRACT_V1_20261208.md`

The W10 inventory classifies its local Bearer token as a W10-local API credential, not a Core grant. It also says its route/runtime and cross-Work integrations are not LIVE-VERIFIED. The W10 API compatibility plan is a test specification, not executed evidence. The F04 contract is DESIGN CANDIDATE / NOT REGISTERED / NOT WIRED / NOT VERIFIED.

## 3. Authority and safety boundary

1. Core :8000 remains the sole authorization authority. Each upload operation must be authorized by the dedicated `sandbox.file.upload` capability through the approved F03 adapter; W10's local API token is never a substitute.
2. W10 is a test client/observer only. It must not mint grants, assert trusted principal identity, fabricate a finalize permit, bypass Core, or mutate W28 ledger/database directly.
3. W10 must not use arbitrary shell or unrestricted PowerShell as an upload test mechanism. Existing W10 write/PowerShell restrictions remain unchanged unless separately approved by the W10 owner and ROOM-HOP authority.
4. W10 must not write directly into the W28 Sandbox or canonical repository as a substitute for the upload API.
5. Do not probe, start, restart, activate, modify or route traffic to historical MCP :8020. Test only a separately deployed runtime MCP target after its service identity, source revision, listener and route are independently attested.
6. No upload test is permitted against production or a shared user directory. Use an isolated disposable canary root and external sentinel files.
7. Missing/ambiguous Core decision, trusted transport principal, root/backend identity, ledger state, or runtime provenance means BLOCKED before filesystem mutation.

## 4. W10 role by phase

| Phase | W10 contribution | Required precondition |
|---|---|---|
| Static/API discovery | Read approved runtime health and MCP tools/list metadata; record endpoint and source identity | Separate runtime MCP target is provisioned and its endpoint is supplied by its owner |
| Contract validation | Send bounded valid/invalid JSON fixtures and verify stable status/error envelope | Frozen F04 schema and F03 trusted-context integration |
| Binary roundtrip | Upload deterministic binary fixtures and compare byte count + SHA-256 after independent readback | F01 backend + F02 durable lifecycle + F03 authorization + F04 handler are integrated |
| Negative security | Exercise wrong Work, revoked/expired grant, caller-authored identity, traversal, oversized body and replay | Dedicated disposable environment, approved test grants and sentinel |
| Recovery/concurrency | Exercise interrupted chunks, retries, concurrent chunk/finalize/abort and restart recovery | Durable ledger/recovery implementation and safe disposable environment |
| Runtime provenance | Capture process identity, service identity, exact source SHA, config fingerprint and listener ownership | Read-only attestation path is approved and available |
| Evidence handoff | Export raw request/response summaries, logs, hashes, timestamps and test result | Evidence schema and secret-redaction policy are frozen |

## 5. W28 × W10 test matrix

All cases start as NOT RUN. A W10 MOCK result is never promoted to SANDBOX or LIVE.

| ID | Class | Scenario | Required assertion | Status |
|---|---|---|---|---|
| W28-W10-01 | STATIC | Runtime MCP health + source/process identity | Exact service identity, source revision, listener and config are bound; no inference from port alone | BLOCKED — runtime target not attested |
| W28-W10-02 | STATIC | MCP tools/list | Four upload tools and exact schemas are present only when all dependencies are ready | BLOCKED — F04 not registered |
| W28-W10-03 | CONTRACT | Begin valid request | Core authorizes dedicated upload capability; response returns opaque upload_id and bounded metadata only | BLOCKED — F03/F04 |
| W28-W10-04 | CONTRACT | Chunk valid arbitrary binary | Strict base64, size, offset, index and per-chunk SHA-256 checks; no content echo | BLOCKED — F01/F02/F04 |
| W28-W10-05 | CONTRACT | Finalize valid upload | One-time Core finalize permit is required; server derives tuple from ledger; readback hash matches | BLOCKED — F02/F03/F04 |
| W28-W10-06 | CONTRACT | Abort valid upload | Fresh Core authorization and identity-checked staging cleanup; no arbitrary path input | BLOCKED — F01/F02/F03 |
| W28-W10-07 | NEGATIVE | Caller supplies principal/grant/capability/Sandbox key | Unknown fields rejected; trusted transport context only | BLOCKED — F03/F04 |
| W28-W10-08 | NEGATIVE | Wrong Work / destination traversal / absolute or UNC path | Deny before filesystem mutation; outside-root sentinel unchanged | BLOCKED — F01/F03 |
| W28-W10-09 | NEGATIVE | Expired/revoked grant or Core timeout | DENIED/CONFLICT/TIMEOUT/BLOCKED as specified; no fallback and no finalize | BLOCKED — F03 |
| W28-W10-10 | NEGATIVE | Oversized body/chunk/file | Reject at bounded transport/schema layer before unbounded allocation/provider call | BLOCKED — F04 transport |
| W28-W10-11 | REPLAY | Duplicate chunk with same tuple vs changed bytes | Exact replay idempotent; changed replay conflicts; ledger state remains consistent | BLOCKED — F02 |
| W28-W10-12 | CONCURRENCY | Concurrent chunk/finalize/abort | Stable per-upload serialization; exactly one valid terminal transition | BLOCKED — F02 |
| W28-W10-13 | RECOVERY | Process restart during begin/chunk/finalize | Durable reconciliation is deterministic; ambiguous state blocks; no orphan publish | BLOCKED — F02 |
| W28-W10-14 | BINARY | Zero-byte, NUL, invalid UTF-8, mixed binary fixture | Byte-exact content and SHA-256; no text transcoding | BLOCKED — F04 |
| W28-W10-15 | PROVENANCE | Re-read final object and external sentinels | Final object hash/size matches; external sentinel hashes unchanged; exact service/source identity captured | BLOCKED — F01/runtime |
| W28-W10-16 | CROSS-CLIENT | Independent clients upload under distinct authorized principals/Works | No cross-Work visibility, collision or identity substitution | BLOCKED — F03/F04 |

## 6. Minimum evidence record per executed case

- test ID and class; exact test-runner source commit and SHA-256;
- exact W28 runtime MCP source commit, per-file hashes, process/service identity, config fingerprint and listener;
- Core API revision and authorization decision reference (redacted; never log token/proof);
- test principal and canonical Work mapping (non-secret identifiers only);
- fixture size and SHA-256; request/response with secrets and file bytes redacted;
- before/after ledger state snapshot through an approved read-only evidence interface;
- upload_id, request/correlation ID, idempotency key, state transition and timestamps;
- external sentinel hashes before/after;
- raw logs, exit code, outcome, limitation, reviewer and journal reference.

A case cannot be PASS if any required source, runtime, authorization, state or sentinel evidence is missing.

## 7. W10 readiness / access decision

The current W10 materials are useful as a test framework and API contract inventory. They do not establish a live W28 endpoint or W10-to-W28 transport. Existing W10 restrictions must remain in place. W10 should initially run as an authenticated client against a dedicated test endpoint, not as a local file writer. If a future test needs a local runner or host operation, Co must provide an exact allowlisted operation and bounded arguments; no arbitrary command execution is requested.

No direct W10 tool/Computer Agent control interface is available to this Co session. Therefore Co can prepare the contract, code, fixtures and evidence schema, but cannot truthfully claim to have invoked W10 on Vinh's PC. A live PC run must be initiated through the approved W10 API/agent path after the runtime target and permissions are ready.

## 8. Stop conditions

Stop before mutation if:
- historical MCP :8020 is the only available endpoint;
- F01 dedicated root, lock-root and platform backend are not proven;
- F02 durable ledger/recovery is not integrated;
- F03 dedicated Core upload authorization and trusted principal are absent;
- F04 handler/schema/provider/server composition or body cap is absent;
- W10 token is proposed as upload authority;
- exact runtime identity, disposable canary or external sentinel is missing.

## 9. Current disposition

- W10 as a future Windows runtime test client: **APPROVED DESIGN DIRECTION; NOT CONNECTED**.
- W10 live invocation from this session: **NOT AVAILABLE / NOT PERFORMED**.
- W28 F01: **BLOCKED**; F02: **PARTIAL / NOT VERIFIED**; F03: **BLOCKED**; F04: **BLOCKED**.
- No compile, pytest, CI, live Core authorization, runtime MCP tools/list, binary upload, Windows adversarial test, deployment or release was performed by this document.
- Work 28 remains ACTIVE / INTEGRATION BLOCKED / NOT RELEASED; Execution Gate CLOSED.

**Signed:** Co — End-to-end Technical Delivery Owner / Lead Implementer
