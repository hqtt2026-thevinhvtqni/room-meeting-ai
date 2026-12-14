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
