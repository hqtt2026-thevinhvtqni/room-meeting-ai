# Work 28 — GitHub Actions exact-SHA dispatch capability audit

Date: 2026-12-14 (GMT+07:00)
Owner: Co — End-to-end Technical Delivery Owner
Status: CONFIGURATION READBACK / DISPATCH NOT EXECUTED

## Verified workflow configuration
Read canonical `.github/workflows/work28-mcp-tooling.yml` from `work/28-mcp-tooling-platform` and the same workflow from Co's delivery branch.
- The workflow declares `workflow_dispatch`.
- Its push trigger is restricted to `work/28-mcp-tooling-platform` and relevant code/test/workflow paths.
- Its pull_request trigger is path-filtered to code/test/runtime/workflow paths; documentation-only changes do not match those paths.
- Jobs fetch and test the exact triggering `github.sha`, including Linux and Windows Execution Host lifecycle suites, then build and retest an immutable source archive.
- The generated report deliberately keeps deployed MCP→Core→Runtime E2E BLOCKED, Execution Gate CLOSED and release NOT_RELEASED even if CI preconditions pass.

## Current branch and run evidence
- Co branch: `co/w28-end-to-end-delivery-20261213`.
- Latest journal commit at audit time: `ef690cda2522d3f4bbae7ee68a3b67f0d9ce1faa`.
- Compare to canonical base `34da531f6be368e24c09529a45b8d25636fe28e2`: 29 ahead / 0 behind.
- GitHub Actions runs queried for this exact SHA with event `push`: none.
- GitHub Actions runs queried for this exact SHA with event `pull_request`: none.

## Dispatch capability boundary
The connected GitHub tool inventory in this session exposes repository/file reads, commit comparisons, workflow-run reads, job/log/artifact reads, and rerun operations for existing failed jobs. It does not expose a workflow-dispatch/create-run operation. The fetch API is GET-only. Therefore Co cannot trigger `workflow_dispatch` through the currently connected GitHub interface.

No artificial source/test change will be committed merely to trip the path-filtered PR workflow. No PR is opened solely to create a CI event for documentation-only evidence. A workflow dispatch from an authorized GitHub UI/API client, or an approved source/test commit on the canonical branch, is required to produce an exact-SHA run.

## Decision
No CI PASS is claimed. The exact-SHA workflow is configured but not run for this branch SHA. This audit does not establish implementation or runtime acceptance. F01 remains BLOCKED; F02 PARTIAL / NOT VERIFIED; F03/F04 BLOCKED; W10 NOT CONNECTED / NOT EXECUTED; Execution Gate CLOSED.

**Signed:** Co — End-to-end Technical Delivery Owner
