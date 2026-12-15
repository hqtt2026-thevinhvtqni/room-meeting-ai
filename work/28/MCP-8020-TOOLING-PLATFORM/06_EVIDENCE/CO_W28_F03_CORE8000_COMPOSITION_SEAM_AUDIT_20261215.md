# Work 28 — F03 Core :8000 composition seam audit

**Date:** 2026-12-15 (UTC+07)  
**Reviewer/executor:** Co / AI-07  
**Branch inspected:** `co/w28-completion-integration-20261215`  
**Classification:** STATIC SOURCE AUDIT — NO PATCH / NO TEST / NOT RUNTIME VERIFIED

## Scope

Identify the actual Core HTTP composition point in the current Work 28 continuation branch before adding upload authority. No service was started, no port was probed, no credentials/configuration were read, and no source was changed outside this evidence record.

## Pinned source observations

| Path | Blob SHA | Observation |
|---|---|---|
| `room_hop_mcp/adapter/http_server.py` | `54cb3ecbce2e6b13083f31c14f0c1f0738f1457d` | FastAPI app factory accepts MeetingService and optional identity registries. Routes are /identities and Meeting lifecycle only. No ExecutionAuthority import, dependency, or upload route. |
| `room_hop_mcp/__main__.py` | `43adaa746f8e51a6ecce762a7b01694d0411d105` | Entrypoint runs the ROOM-HOP MCP adapter over stdio; it is not the Core HTTP :8000 composition entrypoint. |
| `core/execution_authority/http_server.py` | `6363c277ce410d3f5465f449b730199e06e5024c` | Separate stdlib HTTP server. Its default port is 8001 and it exposes generic execution-grants/execution-runs routes only. |
| `core/execution_authority/authority.py` | `bfb052fed0fde69767dd219f17a0b14ae6383560` | Generic Work/purpose execution grants; no upload capability, mapping/policy version binding, byte quota or one-time upload finalize permit API. |
| `work/28/MCP-8020-TOOLING-PLATFORM/04_CODE/sandbox_upload_finalize_permit_store_v1.py` | `f484afc3fd9178b9282db3e7114770da4986dac1` | Transactional SQLite permit persistence primitive exists, but its own module contract says it does not authenticate principals, issue Core grants, authorize operations, access files or register tools. |

The current branch tree contains `room_hop_mcp/__main__.py`, `room_hop_mcp/adapter/http_server.py`, and the separate `core/execution_authority/http_server.py`; it does not contain `room_hop_mcp/core_http_main.py` or a Core HTTP application composition file mounting upload authority. The branch tree is the bounded inspection scope; this does not assert that no alternate unmerged branch or local deployment contains such a composition point.

## Finding

**F03 remains BLOCKED.** The inspected branch does not expose a verified Core :8000 application seam into which the dedicated upload capability can safely be mounted. Adding a new sidecar route on :8001, modifying the stdio MCP server, or creating a second Core authority would violate the established boundary and is not an acceptable workaround.

The SQLite finalize permit store is useful as a persistence primitive, but it cannot be treated as Core authorization. The current generic execution grant cannot be relabeled as `sandbox.file.upload`.

## Safe next implementation boundary

1. Obtain the canonical Core :8000 source path and exact deployed/source revision from the PC intake or an approved Core branch/PR.
2. Trace its actual app factory and dependency wiring, then add the upload capability route only at that existing composition seam.
3. Derive principal from authenticated transport/service identity; derive Work, destination, mapping/version, policy version, revocation epoch and quota from Core-owned policy, never tool arguments.
4. Integrate transactional grant/reservation/permit state with explicit recovery semantics across the Core permit DB and Work 28 upload Ledger; do not claim cross-database atomicity.
5. Add HTTP boundary tests for forged identity/body fields, cross-Work, policy drift, revocation, expiry, quota, and concurrent one-time FINALIZE consumption.
6. Keep F04 registration disabled until F03 route and principal propagation are proven.

## Status

- F03: **BLOCKED — canonical Core :8000 composition seam not present in inspected branch snapshot**.
- F02 permit persistence: **candidate primitive exists; not Core authorization and not integrated**.
- F04: **BLOCKED** pending verified MCP 8030 provider seam.
- Execution Gate: **CLOSED**.
- Release: **NOT RELEASED**.


## 1A. Cross-branch reference check — W1111 PR #48 candidate
A separate read-only inspection of branch `work/w1111-core-execution-authority-v1-2` at HEAD `c70eb2b82f54a000a81263dc519078ddf105f075` found a candidate Core composition seam:

| Path | Blob SHA | Observation |
|---|---|---|
| `room_hop_mcp/core_http_main.py` | `d990dd2e152e487c678f67e27add4c0ac94fef53` | `build_app()` builds MeetingService and calls `create_http_app(service)`; module binds the Core HTTP process to 127.0.0.1:8000 by default. |
| `room_hop_mcp/adapter/http_server.py` | `48e05c0f5d8121e35ba9bea01ebd8f338529073c` | Optional ExecutionAuthority is loaded and passed to `mount_execution_authority_routes`; it is the additive mount seam. |
| `room_hop_mcp/adapter/execution_authority_http.py` | `8cb21fadf6bf2318f4884d368b77f2abf796b807` | Candidate generic execution-grant HTTP routes; no dedicated `sandbox.file.upload` capability or upload policy/permit operations. |

This is a **cross-Work candidate reference only**. It is on W1111 branch / PR #48, not the inspected Work 28 branch, and is not established as merged or deployed. Existing project governance identifies PR #48 as READ-ONLY reference; do not merge, cherry-pick, or transplant its files as an implementation shortcut. It can guide the later integration design only after the canonical Core source revision and ownership are reconciled by the authorized W1111/W14 process.

Accordingly, the precise finding is: **no verified Core :8000 composition seam exists in the current Work 28 branch snapshot; a separate unmerged W1111 candidate contains a possible seam, but is not an approved integration base.** F03 remains BLOCKED.
