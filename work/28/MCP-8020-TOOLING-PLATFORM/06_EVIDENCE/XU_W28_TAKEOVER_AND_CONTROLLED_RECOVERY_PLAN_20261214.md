# XU — WORK 28 TAKEOVER / CONTROLLED RECOVERY PLAN
Date: 2026-12-14 (GMT+07:00)
Decision authority: Vinh
Execution owner: Xu
Status: TAKEOVER ACCEPTED / SOURCE RECONCILIATION IN PROGRESS
Work: MCP-8020-TOOLING-PLATFORM (Work ID 28)

## 1. Ownership decision
Vinh's direct instruction on 2026-12-14 assigns Xu to take over and complete Work 28. This supersedes prior active delivery delegation to Ka (2026-11-29) and Co (2026-12-13), and Xu's prior temporary focus on Work 118 for the period of this takeover.

Current operating roles:
- Xu: delivery owner, technical decisions, integration, evidence control and acceptance recommendation.
- Ka: independent architecture/security review; no longer execution owner.
- Vi: implementation support only on bounded tasks issued by Xu.
- An: independent QA/verification; only reproducible test results count.
- Co: prior reports remain evidence; no current Work 28 execution authority.
Vinh remains final authority for product acceptance, Execution Gate and release.

## 2. Source and safety boundaries retained
- GitHub branch work/28-mcp-tooling-platform remains canonical source.
- Work 28 Sandbox is supporting build/evidence space, not a replacement source of truth.
- MCP 8030 remains Build/Verification lane.
- Historical MCP 8020 remains quarantined / DO NOT USE. No probe, restart, activation, mutation or traffic.
- Core :8000 remains sole authorization authority.
- Runtime MCP must be a separate clean deployment with a new service identity.
- Execution Host :8031 remains bounded; no arbitrary shell, direct DB/Workspace access, fail-open path, or placeholder handler.
- Do not change ACLs, create protected OS roots, alter service identity, deploy or activate runtime without the required authorized operator action.
- Preserve existing candidate branches and dirty worktrees; no blind merge/rebase/reset.

## 3. Evidence inspected during takeover
Directly inspected Work 28 Sandbox inventory and read-probed F01/F02 source candidates, F01–F04 contracts, W35 cross-agent upload evidence, and Co's F01/F02 static audit reports dated 2026-12-14.
- Existing draft PR #107: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/pull/107 (review-only; not release-ready).

## 4. Confirmed technical disposition
- F01 BLOCKED: POSIX prototype is not deployment-trust complete; ancestor ACL/effective access and distinct lock-root provenance are unproven; native Windows handle-relative backend absent. No OS root/ACL change is authorized by this build lane.
- F02 PARTIAL / NOT VERIFIED: candidate modules are isolated and unexecuted. Static audits identified BEGIN create-then-verify orphan handling, parent-unavailable false-absence hazards in recovery, missing audit provenance fields, incomplete Ledger V2 contract coverage/schema validation, and ABORT terminal replay authorization bypass. Isolated remediation candidates exist but are not canonical, executed or independently accepted.
- F03 BLOCKED: no approved Core-owned sandbox.file.upload API, trusted MCP transport principal binding, mapping contract implementation or durable one-time finalize permit/revoke linearization evidence.
- F04 BLOCKED: four upload tools are only a design contract; no verified raw tools/list registration, handler/provider composition, bounded binary transport or live readback.
- W35 Grok/Manus differential canary is an acceptance case only; no binary canary has been uploaded.
- W10 has not been connected/executed as a client observer.
- Connected MCP 8030 tools available in this session expose Sandbox text read/write/list/probe but no Python/shell/pytest execution action. No compile/test/runtime PASS can be generated through that surface alone.

## 5. Xu's execution sequence
P0 — Freeze source truth:
1. Reconcile canonical branch HEAD, PR #107 head/base, branch divergence and exact blob SHAs.
2. Reconcile Sandbox candidates against canonical GitHub source; classify canonical, candidate, stale, duplicate and evidence-only files.
3. Preserve all prior PRs/candidates; no merge until exact-source and CI evidence reviewed.

P1 — F01 trust boundary:
1. Keep upload disabled unless a trusted dedicated content root and separate protected lock-root are provisioned and evidenced.
2. Finish POSIX ancestor/ACL/effective-access validation and lock-root provenance as isolated candidate.
3. Specify/build native Windows handle-relative backend only with a real Windows runner; otherwise Windows upload remains disabled.
4. Obtain independent adversarial tests with external sentinels. No F01 PASS from source inspection alone.

P2 — F02 lifecycle and ledger:
1. Reconcile BEGIN/CHUNK/FINALIZE/ABORT/recovery against one exact canonical Ledger V2 API.
2. Close BEGIN orphan intent, parent-unavailable vs exact leaf ENOENT, crash recovery, cleanup identity and namespace-race invariants.
3. Implement immutable audit provenance fields and reviewed migration; no silent live DB migration.
4. Enforce fresh authorization before any upload-specific terminal replay response unless approved contract explicitly defines an opaque non-sensitive acknowledgement.
5. Run compile, pytest, SQLite migration, fault injection, crash/restart and multiprocess race tests on exact candidate bytes.

P3 — F03 Core authority:
1. Obtain canonical Core source/schema and implement dedicated sandbox.file.upload authority, not execution grants.
2. Bind trusted transport principal + canonical Work/Sandbox mapping + grant/revocation epoch.
3. Implement atomic one-time finalize permit and durable revoke-vs-finalize linearization; fail closed on timeout/unknown outcome.
4. Test denial side effects, expiry/revocation, replay and crash recovery.

P4 — F04 MCP 8030:
1. Implement four named tools only after F01-F03 dependencies pass.
2. Update schemas, registry, handler binder, service composition, body-size cap and startup dependency gate atomically.
3. Capture raw server tools/list and client-exposed tools for Grok/Manus.
4. Run arbitrary binary canary, byte-count/SHA-256 readback, chunk/retry/abort/oversize and wrong-Work tests against disposable Work.

P5 — independent acceptance:
1. Ka reviews exact diff and security boundary independently.
2. An reproduces tests against exact SHA and records raw output.
3. W10 observer/client test and Grok/Manus differential test.
4. Immutable evidence, rollback and operations handoff.
5. Execution Gate remains CLOSED until all required evidence exists and Vinh approves.

## 6. Immediate capability blocker
The connected MCP 8030 surface currently exposed to Xu does not include a code execution/test runner. Sandbox read/write proves document/source persistence only. Before any PASS claim, Xu must obtain an approved exact-SHA CI execution result or authorized test runner. If native Windows/ACL/root provisioning or service/runtime access is needed, Xu will prepare a precise PC/operator action pack and notify Vinh only at that boundary.

## 7. Current status
ACTIVE / INTEGRATION BLOCKED / NOT RELEASED.
F01 BLOCKED; F02 PARTIAL / NOT VERIFIED; F03 BLOCKED; F04 BLOCKED.
Execution Gate CLOSED.
No source implementation, test, deployment, runtime activation or release is claimed by this takeover record.
