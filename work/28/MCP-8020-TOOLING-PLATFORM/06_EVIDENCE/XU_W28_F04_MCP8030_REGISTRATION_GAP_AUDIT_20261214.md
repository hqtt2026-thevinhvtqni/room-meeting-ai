# Work 28 F04 — MCP 8030 Upload Registration Source Gap Audit

Date: 2026-12-14
Candidate source commit reviewed: b724848e9dea5384d64dcb24d1349fc1bd9f6b2d
PR: #108 (Draft / review-only)

## Purpose

Determine whether the four binary upload operations are registered on the intended MCP 8030 Build MCP server, without activating a service or touching the quarantined MCP :8020 listener.

## Source evidence

1. The repository tree at the reviewed commit contains the Work 28 legacy registry and factory at:
   - `work/28/MCP-8020-TOOLING-PLATFORM/04_CODE/mcp8020_unified_registry_v1.py`
   - `work/28/MCP-8020-TOOLING-PLATFORM/04_CODE/mcp8020_unified_server_v1.py`
2. The registry source explicitly describes itself as a unified MCP :8020 registry. Its `EXPECTED_TOOL_NAMES` is composed of `LEGACY_18 + GITHUB_3 + EXTENSION_10` and does not include:
   - `sandbox_upload_begin_v1`
   - `sandbox_upload_chunk_v1`
   - `sandbox_upload_finalize_v1`
   - `sandbox_upload_abort_v1`
3. The factory creates `Server("room-hop-work28-mcp8020")`, exposes only the registry's `TOOL_SPECS` in `list_tools`, and dispatches only handlers resolved from the declared providers.
4. The separate `mcp_tool_registration_v1.py` is an existing FastMCP registration helper for runtime/sandbox/GitHub/discovery tools. It does not accept an upload provider and registers none of the four upload operations.
5. The candidate tree contains the isolated upload lifecycle modules under the Work 28 `04_CODE` directory, but no MCP 8030 server entrypoint, 8030 registry/factory, or upload-tool registration source was found in the reviewed repository tree.
6. CI #602 run `49221222813` on PR head `b724848e9dea5384d64dcb24d1349fc1bd9f6b2d` completed all five jobs successfully. Its automatic gate report explicitly sets deployed MCP → Core → Runtime E2E to BLOCKED because there is no verified live MCP 8030 process identity/tools-list parity, trusted deployed Core principal/WorkContext evidence, approved Runtime/Execution Host attestation, or protected-evidence readback chain.

## Findings

- F04: BLOCKED — the four upload tools are not proven registered on MCP 8030.
- The existing MCP 8020 registry/factory is not an acceptable substitute and remains quarantined / DO NOT USE.
- CI #602 proves the candidate source/test snapshot only: 508 pytest tests and 238 subtests passed; 426 unittest tests passed; Linux and Windows Execution Host lifecycle jobs passed; immutable source artifact build/extract/retest passed.
- A green CI job that creates the Auto E2E report does not mean deployed E2E passed. The report's overall status is BLOCKED, Execution Gate CLOSED, Release NOT_RELEASED.

## Required next implementation boundary

1. Identify and verify the canonical MCP 8030 source repository, entrypoint, service identity, startup path and exact provider injection point.
2. Implement a dedicated upload provider adapter that calls the F01/F02 lifecycle through F03 Core-issued authorization; never trust principal, Work ID, destination, quota or permit values supplied by MCP tool arguments.
3. Register the four exact names only on the verified MCP 8030 instance.
4. Add schema/handler parity tests and assert the exact four names in live `tools/list` from the intended process identity.
5. Prove request-to-protected-evidence readback with trusted Core principal/WorkContext, Runtime and Execution Host attestation, byte count, SHA-256, cleanup and audit evidence.
6. Keep MCP :8020 quarantined; no listener, service, ACL, root or production change is authorized by this audit.

## Status

F04 BLOCKED / SOURCE REGISTRATION ABSENT IN REVIEWED REPOSITORY SNAPSHOT.
Execution Gate CLOSED. Release NOT_RELEASED. PR #108 remains Draft and unmerged.
No service was started and no production/runtime state was changed.
