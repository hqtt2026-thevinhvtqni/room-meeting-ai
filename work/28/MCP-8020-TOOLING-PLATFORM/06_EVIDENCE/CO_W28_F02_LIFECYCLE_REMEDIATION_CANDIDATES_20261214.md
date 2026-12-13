# Work 28 F02 conservative lifecycle remediation candidates — 2026-12-14

**Owner:** Co  
**Status:** ISOLATED CANDIDATES CREATED / READBACK PENDING / NOT EXECUTED / NOT INTEGRATED.

## Changes created
1. Updated `04_CODE/sandbox_upload_handle_begin_v3_recovery_safe_candidate.py`: replaced every undefined `HandleBeginV2Error` reference with the locally defined `HandleBeginV3Error`.
2. Created `04_CODE/sandbox_upload_handle_abort_recovery_v3_store_candidate.py` from the V2 store candidate. Both ABORT and FINALIZE recovery now open the validated staging parent outside any broad FileNotFoundError catch. Only `_identity()` converts exact leaf-level ENOENT under an already-open parent FD to `None`. Parent-open failure propagates and leaves ABORTING/FINALIZING plus quota reservation intact.
3. Extended `05_TEST/test_sandbox_upload_begin_recovery_safe_v3_v4_static_contract.py` with source guards for the BEGIN exception symbol and absence of broad FileNotFoundError handlers in ABORT/FINALIZE recovery.

## Safety semantics
- ABORT recovery: only exact leaf absence under opened staging parent or successful identity-checked unlink + directory flush can permit terminal ABORTED transition. Work/parent unavailable, permission or I/O errors block.
- FINALIZE recovery: only exact leaf absence under opened staging parent or successful identity-checked unlink + directory flush can permit COMPLETED transition. Work/parent unavailable, permission or I/O errors retain FINALIZING, published identity and quota.
- BEGIN v3 now raises its defined exception type rather than NameError on validation/error branches.
- These candidates still depend on F01 trusted root/ancestor/lock namespace and fresh Core authorization. They are not registered in MCP and are not production code.

## Required execution
- Run static contract tests and compile checks on the exact GitHub SHA.
- Execute fault injection for Work/parent unavailable vs exact leaf ENOENT, permission/I/O failure, identity mismatch/replacement, unlink and fsync failures, restart/retry, quota/audit consistency and concurrent lifecycle calls.
- Verify shared lock provenance and all callsites under F01; obtain independent Ka security review and Vi QA.
- No source candidate is promoted to canonical branch before F01/F03 authority gates and independent review.

## Evidence boundary
Sandbox writes succeeded. No Python compile, pytest, SQLite execution, fault injection, crash/restart, multiprocess race, Core live authorization, MCP tools/list, binary transfer, Windows test, GitHub Actions run, deployment or release was performed. The added test file is still unexecuted. No PASS is claimed.

F01 BLOCKED; F02 PARTIAL / NOT VERIFIED; F03 BLOCKED; F04 BLOCKED; W10 NOT CONNECTED / NOT EXECUTED. Work 28 ACTIVE / INTEGRATION BLOCKED / NOT RELEASED. Execution Gate CLOSED.
