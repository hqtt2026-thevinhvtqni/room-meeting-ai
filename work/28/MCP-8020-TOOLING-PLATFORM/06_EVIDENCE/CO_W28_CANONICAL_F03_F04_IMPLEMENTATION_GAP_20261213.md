# W28 F03/F04 — Canonical GitHub implementation gap audit
Date: 2026-12-13 (Asia/Ho_Chi_Minh)
Owner: Co — End-to-end Technical Delivery Owner / Lead Implementer
Status: CANONICAL BRANCH SOURCE INVENTORY / NO IMPLEMENTATION CLAIM

## 1. Scope and method

Inspected the canonical GitHub branch `work/28-mcp-tooling-platform` using repository directory listings and code search. Compared the observed source inventory to the F03 Core upload authorization contract and F04 binary upload handler tool contract. This is a source inventory, not a runtime probe.

## 2. F03 — dedicated Core upload authority

Canonical repository inventory under `core/` contains general Core modules and `core/execution_authority/{authority.py,http_server.py,store.py}`. The W28 adapter source `mcp8020_core_authority_authorizer_v1.py` explicitly implements execution identity + per-Work authorization only.

Repository code search on the canonical branch returned zero matches for:
- `sandbox.file.upload`
- `finalize_permit`

No dedicated upload grant issue/status/revoke/complete API, upload-specific persistent schema, trusted MCP 8030 upload principal binding, or atomic revoke-vs-finalize permit implementation was identified in this source inventory.

**Disposition:** F03 remains **BLOCKED / NOT IMPLEMENTED**. Do not adapt execution grants, W12/W13 tokens, or `CoreAuthorityAuthorizer` into upload authority. Core owner approval and a dedicated durable authority design/implementation are required before F03 can be built safely.

## 3. F04 — binary upload handler and tool registration

Canonical W28 `04_CODE/` contains the existing v54 execution/sandbox/catalog/server modules but no upload-named implementation module. Repository code search for `sandbox_upload` and `sandbox_upload_begin_v1` returned zero matches. Canonical `05_TEST/` likewise contains v54/catalog/execution tests, but no dedicated binary upload lifecycle suite was present in the directory inventory.

The four F04 tools are not established in canonical GitHub source:
- `sandbox_upload_begin_v1`
- `sandbox_upload_chunk_v1`
- `sandbox_upload_finalize_v1`
- `sandbox_upload_abort_v1`

Sandbox contains isolated upload candidate files, but they are not in the canonical branch and are not proven registered or wired to a service. The existing v54 registration/catalog/server cannot be treated as F04 implementation.

**Disposition:** F04 remains **BLOCKED / NOT IMPLEMENTED / NOT REGISTERED / NOT WIRED**.

## 4. Safe implementation sequence

1. Resolve F01 approved dedicated root, service identity, ancestor/ACL trust and native Windows handle-relative backend.
2. Close F02 candidate findings (including BEGIN create-then-verify orphan case), execute Linux lifecycle/fault-injection tests and independent review.
3. Obtain Core owner approval and implement F03 as a dedicated upload authority contract/store/API, including trusted service principal, mapping, quota, revocation epoch and atomic one-time finalize permit. Keep execution grants separate.
4. Implement F04 binary handler with strict bounded transport, trusted server context, exact schemas, four tools, provider composition and runtime tools/list parity.
5. Only then create a separate non-production service identity/runtime MCP deployment and run W10 Windows tests; never activate historical MCP :8020.
6. Open PR with code/test changes that trigger the workflow, then inspect exact-SHA CI and separate runtime evidence. No merge or release until Ka security review and An independent QA pass.

## 5. Current evidence boundary

- GitHub canonical branch inventory/search only; no code changes made to F03/F04.
- No live Core API request, no service process inspection, no MCP tools/list, no upload request and no W10 PC invocation.
- No compile, pytest, CI or Windows adversarial test was run by this audit.
- Search absence is bounded to the inspected canonical branch and search terms; it is not a claim that no private/untracked implementation exists elsewhere on Vinh's PC.

## 6. Disposition

F03 **BLOCKED**; F04 **BLOCKED**. F01 **BLOCKED**; F02 **PARTIAL / NOT VERIFIED**.
Work28 remains ACTIVE / INTEGRATION BLOCKED / NOT RELEASED; Execution Gate CLOSED.

**Signed:** Co — End-to-end Technical Delivery Owner / Lead Implementer
