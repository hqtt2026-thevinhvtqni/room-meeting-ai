# Xu — F02 isolated candidate integration (review-only)
Date: 2026-12-14 (GMT+07:00)
Work: 28 / MCP-8020-TOOLING-PLATFORM
Branch: xu/w28-f02-integration-candidate-20261214
Base: a07ceae5f702faf20ca7deefb91b2b5477c7a7f7
Status: CANDIDATE SOURCE STAGED / CI NOT YET VERIFIED / NOT RELEASE-READY

## Purpose
Stage the previously isolated Work 28 Sandbox F01/F02 upload implementation modules and their focused tests into one clean branch based on the current canonical Work 28 branch. This is a review and CI candidate only. It does not activate upload, authorize runtime use, or change the release gate.

## Included source groups
- POSIX filesystem backend and handle adapter.
- SQLite Ledger V2 store, migration and publish plan.
- Durable publication adapter and publication implementation.
- Ledger V2 lifecycle bridge.
- BEGIN v1/v2/v3, PREPARED recovery v3/v4, CHUNK v1/v2 and ABORT v1/v2/v3 candidate modules.
- Focused filesystem, adapter, ledger, migration, publish, lifecycle and recovery tests.
- The contradictory static assertion in test_sandbox_upload_begin_recovery_safe_v3_v4_static_contract.py was corrected: created_identity-is-None is valid in ambiguous committed-session reconciliation; the test now asserts that exception handlers themselves never unlink or terminalize PREPARED intent.

## Provenance
All source/test content was read from Work 28 Sandbox through MCP 8030 read-probe, except the corrected static test, which was read from the reviewed Co candidate branch. GitHub blobs were created from the exact retrieved UTF-8 content and assembled into this branch. No bytecode, desktop.ini, pycache or unrelated files were copied.

## Known limitations and stop conditions
1. This is still isolated candidate code. No source has been wired into the MCP 8030 service registry/provider composition.
2. F01 remains BLOCKED: root ancestry/effective ACL and separate lock-root trust are not proven; native Windows handle-relative backend is absent. Windows upload remains disabled.
3. F02 remains PARTIAL / NOT VERIFIED until exact-SHA CI, SQLite migration, fault injection, crash/restart, concurrency and independent review pass.
4. F03 remains BLOCKED: no dedicated Core-owned sandbox.file.upload grant, trusted transport principal binding or atomic one-time finalize permit.
5. F04 remains BLOCKED: four MCP upload tools are not registered/wired and binary transport is not verified.
6. Static contract tests are not substitutes for behavioral lifecycle tests. CI results must be inspected on the exact candidate head.
7. Historical MCP :8020 remains quarantined / DO NOT USE. No service activation, runtime deployment, OS ACL/root mutation or production action is authorized by this candidate.

## Acceptance sequence
- Exact-SHA Linux tests and compile.
- F02 behavioral fault-injection, SQLite migration and concurrency tests.
- Independent Ka security review and An QA reproduction.
- F01 Linux trust proof plus native Windows implementation and adversarial tests.
- F03 Core upload authority and F04 MCP 8030 registry/handler/provider integration.
- Only then disposable runtime E2E and Grok/Manus binary canary with byte count + SHA-256.
- Execution Gate remains CLOSED until Vinh's final approval.

No PASS or release is claimed by this record.


## Exact-SHA CI result — workflow run #546

- Workflow run: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/49189096446
- Exact tested merge/source SHA: `171522b3df279141a4b9d2880a9409d202885b66` (PR #108 head `5b7e27b957eb5f381ff627ba8b4ea9cf49fa4242`).
- Unit/regression job: PASS — 392 unittest tests; full pytest suite 462 passed, 238 subtests passed.
- Execution Host lifecycle Linux: PASS.
- Execution Host lifecycle Windows: PASS.
- Immutable source artifact build + extracted artifact install/retest: PASS.
- Automatic E2E gate report: job PASS; CI preconditions PASS; report explicitly keeps deployed MCP → Core → Runtime E2E BLOCKED, overall status BLOCKED, Execution Gate CLOSED and release NOT_RELEASED.
- Artifacts: source archive `work28-source-artifact-171522b3df279141a4b9d2880a9409d202885b66` (2,388,191 bytes; SHA-256 `9e700a5c489dff0c7d7deecd885b698336e3820ab2331cb5875ba1f54b1aebcb`); Auto E2E report artifact ID `16707103860` (SHA-256 `7d2e682b41e9f737d8d50197e764b5db3804b603adccd52553bee609bd0f3a25`).

This establishes CI preconditions for the isolated candidate only. It does not establish F01 deployment trust, F02 runtime fault/recovery acceptance, F03 Core upload authorization, F04 MCP 8030 registration/handler integration, Grok/Manus binary transport, or release approval.
