# W28 Co Takeover — Canonical Source and Candidate Reconciliation
Date: 2026-12-13 (GMT+07:00)
Owner: Co — End-to-end Technical Delivery Owner / Lead Implementer
Evidence class: GitHub source inspection + Sandbox readback; static only.

## 1. Canonical source baseline
- Repository: hqtt2026-thevinhvtqni/room-meeting-ai
- Canonical base branch: work/28-mcp-tooling-platform
- Baseline before governance amendment: 3271896052962ce188994e07ac687a429f8048de
- Governance amendments for Vinh's direct Co authorization were committed to the canonical branch and verified by fetching both WORK_MANIFEST.md and NHAT_KY_THI_CONG.md.
- Dedicated Co implementation branch created from the updated canonical branch: co/w28-end-to-end-delivery-20261213.
- The GitHub branch is the source of truth. Sandbox remains supporting material only.

## 2. Material source divergence
The Sandbox contains 2026-12-08 F01–F04 contracts and a set of upload lifecycle candidates (POSIX handle backend/adapter, V2 ledger store, intent-first BEGIN, CHUNK, ABORT/recovery and durable publication helpers). The canonical GitHub branch at baseline did not contain those newer F01–F04 contract files or the corresponding V2 source candidates. The Sandbox also contains duplicate filenames, __pycache__ artifacts and desktop.ini entries. Therefore, do not bulk-copy the Sandbox tree or treat it as canonical.

## 3. GitHub candidate branches / PRs
- PR #85 (open/draft): 29 commits ahead / 0 behind the pre-amendment canonical base. Contains legacy pathname-based upload engine plus Linux handle primitive and tests. Its own PR body says F01 BLOCKED, F02 PARTIAL/NOT VERIFIED, F03/F04 BLOCKED; no integrated service or Windows native backend.
- PR #84 (open/draft): 5 ahead / 2 behind; candidate upload engine and workflow edits. Diverged; not safe to merge wholesale.
- PR #78 (open/draft): 73 ahead / 29 behind; F02/recovery candidate, explicitly pathname-based F01 blocker, Core and binary transport not integrated. Not safe to merge wholesale.
- PR #76 and #75 (open/draft): execution grant/transport hardening candidates, not dedicated upload authorization. Their PR bodies explicitly retain live Core authority / caller-context blockers. They must not be treated as F03 upload authority.
- Closed historical PRs #77, #82 and #83 remain evidence only; do not resurrect or merge without exact source review.

## 4. Current v54 runtime composition findings
- Current v54 catalog is a 54-tool design catalog. The four F04 names sandbox_upload_begin_v1, sandbox_upload_chunk_v1, sandbox_upload_finalize_v1 and sandbox_upload_abort_v1 are not present.
- V54Service binds only catalog tools marked IMPLEMENTED to configured providers; NOT_IMPLEMENTED tools return a truthful NOT_IMPLEMENTED response. No upload lifecycle provider is composed.
- The v54 MCP adapter is named room-hop-work28-mcp8020-v54 and is a protocol adapter, not a safe deployment target. Historical MCP :8020 remains quarantined / DO NOT USE. Do not register or start this adapter on the historical listener.
- Existing catalog tests verify catalog structure and declared status, not live registration or runtime upload.

## 5. Workflow evidence lane
- Existing .github/workflows/work28-mcp-tooling.yml runs unit/regression tests, pytest and Linux/Windows Execution Host lifecycle jobs on pull_request path changes.
- The workflow's push branch filter names only work/28-mcp-tooling-platform. Co's branch must be validated through a PR targeting that canonical branch.
- No workflow run was returned for the governance-only commit. No test result is claimed.

## 6. Build decision
1. Keep Co branch based on current canonical branch; do not merge PRs #84/#85/#78 wholesale.
2. Treat Sandbox F01–F04 artifacts as candidates requiring exact file-by-file provenance and source review before promotion.
3. Implement one canonical handle-only upload composition. Do not mix the legacy pathname engine with the V2 ledger/retained-handle candidates.
4. F03 must use a dedicated Core-owned upload capability and trusted server-side transport principal; execution grants and caller-supplied identity are not upload authority.
5. F04 must be added to the approved Build/Verification :8030 service/provider composition with bounded binary transport, exact tools/list parity and SHA-256 readback. Do not activate the historical :8020 adapter.
6. Native Windows support must remain disabled unless a handle-relative backend and adversarial tests are implemented and pass. Linux candidate tests do not prove Windows safety.
7. Require independent security review, independent QA, exact-SHA CI, runtime E2E, rollback and operational handoff before production use.

## 7. Explicit non-claims
No source implementation was changed in this audit. No compile, pytest, CI run, live Core authorization, MCP tools/list capture, binary upload, SHA-256 roundtrip, PC service mutation, deployment or release was performed. Status remains ACTIVE / INTEGRATION BLOCKED / NOT RELEASED; Execution Gate CLOSED.
