# WORK 28 — CONTROLLED DOCUMENT REGISTER

**Canonical index for controlled Work 28 records and supporting evidence.**

| Code / Path | Type | Authority / purpose | Status |
|---|---|---|---|
| `BB-W28-20261103-001` — `00_ROOT/BIEN_BAN.md` | BB — Biên bản / Minutes | Governance reset and four-AI team decision | Current |
| `PL-W28-20261103-001` — `01_PLAN/WORK28_MASTER_EXECUTION_PLAN_V2.0.md` | PL — Kế hoạch / Plan | End-to-end scope, sequencing, owners, WP3 binary upload feature and acceptance | Updated 2026-11-04 |
| `AD-W28-20261103-001` — `03_ARCHITECTURE/WORK28_ARCHITECTURE_DECISION_V2.md` | Architecture decision | Authority boundaries, dual-MCP direction and WP3 binary upload security contract | Updated 2026-11-04 |
| `JRN-W28` — `00_ROOT/NHAT_KY_THI_CONG.md` | Journal | Chronological Work-wide execution record | Current |
| `STD-W28` — `00_ROOT/WORK_STRUCTURE_STANDARD.md` | Standard | Work 70-aligned documentation/storage rules | Current |
| `MAN-W28` — `00_ROOT/WORK_MANIFEST.md` | Manifest | Work identity, authority, status, roles and boundaries | Current |
| `HND-W28-20261123-001` — `06_EVIDENCE/VI_OWNER_HANDOFF_AUTO_E2E_20261123.md` | Owner handoff | Integrated WP2/WP5/WP1 CI evidence, live acceptance blockers, required owner dependencies and rollback | Current / LIVE ACCEPTANCE BLOCKED |

| `A2E-W28-20261104-001` — `01_PLAN/WORK28_AUTO_E2E_RUNBOOK_V2.0.md` | Auto E2E runbook | GitHub Actions pipeline, fail-closed stages, machine evidence gate and remaining live integration dependencies | Current |

## Supporting evidence classification

The existing files in `06_EVIDENCE/` and `10_AI_DEBUG_HANDOFF/` are retained. Their filenames and content may describe earlier AI assignments, proposed architecture, patch candidates, CI runs, diagnostics, reviews or handoffs. They are not automatically current instructions and do not change the approved four-AI team.

Classify legacy material as follows when it is inventoried:
- **DECISION:** still applicable only if consistent with the current manifest and architecture decision; otherwise superseded.
- **REVIEW / TECHNICAL_REPORT:** analysis or recommendations, not implementation proof.
- **TEST_EVIDENCE:** valid only for the exact commit, environment, command and scope recorded.
- **PATCH_CANDIDATE:** unmerged code proposal; not part of the canonical product until integrated on the branch.
- **HANDOFF:** context transfer; does not prove recipient acknowledgement.
- **LEGACY_ARCHIVE:** historical record preserved for traceability.

## Registration rules
Assign controlled codes only to official Work documents. Supporting evidence may retain descriptive filenames and be linked here by path. Do not invent historical approvals, test outcomes or AI acknowledgements. Update this register when new official documents are approved or when a legacy item is formally superseded.

| `A2E-W28-W32-ADOPTION-20261104-001` — `01_PLAN/WORK28_WORK32_PRODUCT_AUTO_E2E_ADOPTION_20261104.md` | Auto E2E adoption decision | Adaptation of Work 32 exact-SHA, product journey, evidence readback and immutable artifact pipeline to Work 28 security boundaries | Current |

| `RA-W28-20261121-001` — `06_EVIDENCE/RA-W28-20261121-001_REPO-ISSUE-PR-RECONCILIATION.md` | Repository-wide issue/PR reconciliation | P1 / Read order 31; stale Issue and PR triage, exact branch comparisons and disposition | RECORDED — PARTIAL CLEANUP |
| `XU-W28-WP3-F01-Q4-DESIGN-20261122-001` — `06_EVIDENCE/XU_WP3_F01_Q4_GRANT_DESIGN_REVISION_20261122.md` | Proposed security design | Revised upload capability grant contract for independent Ka review; no implementation authorization | PROPOSED / NOT APPROVED |
| `XU-W28-WP3-F01-Q4-DESIGN-20261122-001` — `06_EVIDENCE/XU_WP3_F01_Q4_GRANT_DESIGN_REVISION_20261122.md` | Proposed security design | Revised upload capability grant contract for independent Ka review | PROPOSED / NOT APPROVED — P0 review requested 2026-11-24 |

| `BB-W28-20261126-004` — `00_ROOT/BIEN_BAN.md` | Governance handoff decision | Ka assumes delegated W28 operational ownership; Xu focuses W118; independent security review remains a separate gate | Current — P0 |
| `PL-W28-20261103-001` — `01_PLAN/WORK28_MASTER_EXECUTION_PLAN_V2.0.md` | Master plan governance addendum | 2026-11-26 ownership and P0 execution authority addendum | Updated 2026-11-26 — v2.1 |

| `F01-W28-20261126-001` — `06_EVIDENCE/F01-W28-20261126-001_HANDLE_ANCHORED_FILESYSTEM_REMEDIATION_DESIGN.md` | P0 security remediation design | End-to-end handle-anchored filesystem requirements for Linux and Windows; includes lifecycle threat matrix and native adversarial tests | DESIGN BASELINE — NOT IMPLEMENTED / NOT RELEASE-APPROVED |


| `CO-W28-20261213-001` — `06_EVIDENCE/CO_W28_CANONICAL_SOURCE_AND_CANDIDATE_RECONCILIATION_20261213.md` | Technical source reconciliation | Canonical GitHub/Sandbox/PR/catalog/workflow delta audit; identifies unsafe candidate merges and F01–F04 integration gaps | RECORDED — STATIC AUDIT ONLY |
| `CO-W28-20261213-002` — `06_EVIDENCE/CO_W28_W10_WINDOWS_RUNTIME_VALIDATION_BOUNDARY_AND_TEST_MATRIX_20261213.md` | Runtime integration test boundary | Defines W10 as bounded Windows runtime test client/observer; 16-case matrix, authority boundary and evidence requirements | RECORDED — NOT EXECUTED / NOT CONNECTED |
| `CO-W28-20261213-003` — `06_EVIDENCE/CO_W28_F02_CANDIDATE_DELTA_RECONCILIATION_20261213.md` | Candidate source delta reconciliation | Corrects stale F02 lock-fsync finding and records newer PREPARED-BEGIN recovery candidate without promoting static source to PASS | RECORDED — SANDBOX READBACK ONLY |


| `CO-W28-20261213-004` — `06_EVIDENCE/CO_W28_F02_BEGIN_CREATE_FAILURE_ORPHAN_FINDING_20261213.md` | F02 high-severity source finding | Identifies create-then-verify failure path that can abort PREPARED intent while leaving unbound staging entry; specifies fail-closed recovery and fault-injection tests | OPEN — NOT PATCHED / NOT EXECUTED |


| `CO-W28-20261213-005` — `06_EVIDENCE/CO_W28_CANONICAL_F03_F04_IMPLEMENTATION_GAP_20261213.md` | Canonical source inventory | Confirms bounded absence of dedicated Core upload authority and F04 binary tools from inspected canonical GitHub branch; defines safe build sequence | RECORDED — SOURCE INVENTORY ONLY |

| `CO-W28-20261214-006` — `06_EVIDENCE/CO_W28_F02_BEGIN_ORPHAN_REMEDIATION_DESIGN_20261214.md` | F02 remediation design | Exact create-then-verify failure analysis, fail-closed BEGIN correction and seven executable fault-injection acceptance tests | DESIGN RECORDED — SOURCE PATCH NOT APPLIED / TESTS NOT EXECUTED |

| `CO-W28-20261214-007` — `06_EVIDENCE/CO_W28_F01_POSIX_ANCESTRY_LOCKROOT_AND_WINDOWS_GAP_AUDIT_20261214.md` | F01 security source audit | Identifies incomplete POSIX ancestor trust chain, caller-supplied lock-root provenance, identity-free unlink API and absent native Windows backend in Sandbox inventory | STATIC AUDIT — NOT PATCHED / NOT TESTED |

| `CO-W28-20261214-008` — `06_EVIDENCE/CO_W28_F02_CLEANUP_CALLSITE_AND_TEST_EXECUTION_CAPABILITY_AUDIT_20261214.md` | F01/F02 cleanup callsite and test capability audit | Traces identity-checked and pathname cleanup callsites, records BEGIN orphan persistence, distinguishes static from behavioral tests, and confirms no connected test runner in this session | STATIC AUDIT — NOT PATCHED / NOT EXECUTED |

| `CO-W28-20261214-009` — `06_EVIDENCE/CO_W28_F02_PREPARED_RECOVERY_QUARANTINE_SEMANTICS_20261214.md` | F02 recovery semantics correction | Corrects v3 docstring overclaim: unbound staging file triggers quarantine-required exception, no actual quarantine; defines fail-closed BEGIN and quota semantics plus executable test gaps | STATIC AUDIT — NOT PATCHED / NOT EXECUTED |

| `CO-W28-20261214-010` — `06_EVIDENCE/CO_W28_F02_RECOVERY_PARENT_UNAVAILABLE_FALSE_ABSENCE_20261214.md` | F02 recovery safety finding | Identifies broad FileNotFoundError handling that conflates unavailable Work/staging parent with confirmed missing leaf and may release PREPARED reservation without proving absence | HIGH — OPEN / NOT PATCHED / NOT TESTED |

| `CO-W28-20261214-011` — `06_EVIDENCE/CO_W28_GITHUB_ACTIONS_EXACT_SHA_DISPATCH_CAPABILITY_AUDIT_20261214.md` | CI execution capability audit | Confirms workflow_dispatch and exact-SHA jobs are configured, but current connected GitHub interface cannot dispatch; no run exists for current Co SHA | CONFIGURATION READBACK — NOT DISPATCHED / NO CI RESULT |
| CO-W28-20261214-012 | 06_EVIDENCE/CO_W28_F02_CONSOLIDATED_REMEDIATION_WORK_PACKAGE_20261214.md | 2026-12-14 | Co | Consolidated F02 remediation for BEGIN create-then-verify orphan and recovery parent-unavailable false absence; executable acceptance matrix | RECORDED / SOURCE READBACK / NO PATCH / NOT TESTED |
| CO-W28-20261214-013 | 04_CODE/sandbox_upload_handle_begin_intent_recovery_v4_candidate.py; 06_EVIDENCE/CO_W28_F02_RECOVERY_V4_CANDIDATE_DELTA_20261214.md | 2026-12-14 | Co | Isolated F02 recovery v4 candidate separates Work/parent availability failures from exact leaf ENOENT; no compile/test/wiring | CANDIDATE CREATED / READBACK VERIFIED / NOT TESTED / NOT INTEGRATED |
| CO-W28-20261214-014 | 04_CODE/sandbox_upload_handle_begin_v3_recovery_safe_candidate.py; 06_EVIDENCE/CO_W28_F02_BEGIN_V3_RECOVERY_SAFE_CANDIDATE_DELTA_20261214.md | 2026-12-14 | Co | Conservative BEGIN remediation preserves PREPARED + quota on ambiguous create/verify failure; delegates cleanup to authorized recovery | CANDIDATE CREATED / READBACK VERIFIED / NOT TESTED / NOT INTEGRATED |
| CO-W28-20261214-015 | 05_TEST/test_sandbox_upload_begin_recovery_safe_v3_v4_static_contract.py | 2026-12-14 | Co | Static AST/source contract for BEGIN v3 and recovery v4 safety invariants; runtime tests remain mandatory | CREATED / NOT EXECUTED |

| `CO-W28-20261214-016` — `06_EVIDENCE/CO_W28_F02_CHUNK_ABORT_FINALIZE_LIFECYCLE_AUDIT_20261214.md` | F02 lifecycle source audit | Identifies ABORT/FINALIZE recovery false-absence paths and undefined BEGIN v3 exception references; records CHUNK/durable-publish source observations and required executable tests | HIGH FINDINGS — OPEN / NOT PATCHED / NOT TESTED |

| `CO-W28-20261214-017` — `06_EVIDENCE/CO_W28_F02_LIFECYCLE_REMEDIATION_CANDIDATES_20261214.md` | F02 isolated remediation delta | Fixes BEGIN v3 undefined exception references; adds ABORT/FINALIZE recovery v3 that fails closed on parent-open errors; extends static source guards | CANDIDATES CREATED — NOT EXECUTED / NOT INTEGRATED |

| `CO-W28-20261214-018` | `06_EVIDENCE/CO_W28_F02_LEDGER_AUDIT_PROVENANCE_REVIEW_20261214.md` | 2026-12-14 | Co | Finds audit schema omission of grant/revocation/state-transition provenance and terminal ABORT replay authorization ambiguity | HIGH FINDING OPEN / DESIGN REVIEW REQUIRED |

| CO-W28-20261214-019 | 03_ARCHITECTURE/CO_W28_F02_AUDIT_PROVENANCE_SCHEMA_V4_PROPOSAL_20261214.md | 2026-12-14 | Co | Proposed immutable audit provenance fields, transition binding, migration strategy and acceptance tests; pending Ka review and Xu/Vinh ABORT replay decision | DESIGN PROPOSAL — NOT APPROVED / NOT IMPLEMENTED / NOT TESTED |
| CO-W28-20261214-020 | 06_EVIDENCE/CO_W28_F02_LEDGER_CONTRACT_DELTA_AUDIT_20261214.md | 2026-12-14 | Co | Static delta audit against Ka F02 Ledger API contract; records missing recovery API, replay audit omission and incomplete existing-schema validation | FINDINGS OPEN — NOT PATCHED / NOT TESTED |

| `XU-W28-TAKEOVER-20261214-001` — `06_EVIDENCE/XU_W28_TAKEOVER_AND_CONTROLLED_RECOVERY_PLAN_20261214.md` | Governance / controlled recovery plan | Vinh's direct takeover by Xu; current roles, confirmed F01–F04 blockers, source/runner constraints and execution sequence | CURRENT — TAKEOVER ACCEPTED / RELEASE BLOCKED |


| \`XU-W28-F02-ABORT-CRASH-ATOMICITY-CI-20261214-001\` — \`06_EVIDENCE/XU_W28_F02_ABORT_CRASH_ATOMICITY_CI_20261214.md\` | F02 behavioral SQLite ABORT crash/rollback evidence | Records process-exit/reopen, exactly-once quota release, injected transaction rollback and exact-SHA CI #557 (479 passed, 238 subtests) | CI PASS FOR TESTED SCOPE ONLY — F02 PARTIAL / NOT VERIFIED; deployed E2E BLOCKED |


| \`XU-W28-F02-POSIX-LEDGER-RECOVERY-CI-20261214-001\` — \`06_EVIDENCE/XU_W28_F02_POSIX_LEDGER_RECOVERY_CI_20261214.md\` | F02 POSIX filesystem + SQLite lifecycle recovery integration evidence | Seven actual POSIX/SQLite ABORT/FINALIZE recovery cases; exact-SHA CI #562 full suite 486 passed / 238 subtests, immutable artifact retest 404 tests OK | CI PASS FOR TESTED TEMPORARY POSIX SCOPE ONLY — F02 PARTIAL / NOT VERIFIED; deployed E2E BLOCKED |


| \`XU-W28-F02-POSIX-PROCESS-EXIT-CI-20261214-001\` — \`06_EVIDENCE/XU_W28_F02_POSIX_PROCESS_EXIT_CI_20261214.md\` | F02 POSIX process-exit crash recovery evidence | Three subprocess exit boundaries while upload lock held: publish-before-identity, identity+staging cleanup-before-COMPLETED, and ABORT unlink-before-terminal commit; exact-SHA CI #567 full suite 489 passed / 238 subtests, artifact retest 407 tests OK | CI PASS FOR SELECTED TEMPORARY POSIX PROCESS-EXIT SCOPE ONLY — F02 PARTIAL / NOT VERIFIED; deployed E2E BLOCKED |


| \`XU-W28-F02-DURABLE-ABSENCE-FSYNC-CI-20261214-001\` — \`06_EVIDENCE/XU_W28_F02_DURABLE_ABSENCE_FSYNC_CI_20261214.md\` | F02 durable-absence fsync remediation and fault-injection evidence | Recovery now fsyncs validated staging parent even after exact leaf ENOENT; ABORT/FINALIZE injected unlink-fsync failure tests; exact-SHA CI #572 full suite 491 passed / 238 subtests, artifact retest 409 tests OK | CI PASS FOR TESTED POSIX FAILURE WINDOWS ONLY — F02 PARTIAL / NOT VERIFIED; deployed E2E BLOCKED |


| \`XU-W28-F02-CROSS-PROCESS-LOCK-CI-20261214-001\` — \`06_EVIDENCE/XU_W28_F02_CROSS_PROCESS_LOCK_CI_20261214.md\` | F02 cross-process upload lock serialization evidence | Two independent processes contend for same upload lock; exact-SHA CI #577 full suite 492 passed / 238 subtests, artifact retest 410 tests OK | CI PASS FOR TESTED TEMPORARY POSIX LOCK SCOPE ONLY — F02 PARTIAL / NOT VERIFIED; deployed E2E BLOCKED |


| \`XU-W28-F02-BEGIN-RECOVERY-V4-CI-20261214-001\` — \`06_EVIDENCE/XU_W28_F02_BEGIN_RECOVERY_V4_CI_20261214.md\` | F02 PREPARED BEGIN v4 recovery and durable-absence fsync evidence | Five POSIX/SQLite behavioral tests including fsync-failure retry; exact-SHA CI #582 full suite 497 passed / 238 subtests, artifact retest 415 tests OK | CI PASS FOR TESTED BEGIN V4 RECOVERY SCOPE ONLY — F02 PARTIAL / NOT VERIFIED; deployed E2E BLOCKED |


| \`XU-W28-F02-BEGIN-INTENT-FIRST-CI-20261214-001\` — \`06_EVIDENCE/XU_W28_F02_BEGIN_INTENT_FIRST_CI_20261214.md\` | F02 intent-first BEGIN v3 + recovery v4 integration evidence | Three live BEGIN cases (new session, idempotent retry, unbound staging quarantine) plus five recovery cases; exact-SHA CI #588 full suite 500 passed / 238 subtests, artifact retest 418 tests OK | CI PASS FOR TESTED BEGIN HANDLER/RECOVERY SCOPE ONLY — F02 PARTIAL / NOT VERIFIED; deployed E2E BLOCKED |


| `XU-W28-F02-CHUNK-LIFECYCLE-V2-CI-20261214-001` — `06_EVIDENCE/XU_W28_F02_CHUNK_LIFECYCLE_V2_CI_20261214.md` | F02 CHUNK V2 behavioral POSIX/SQLite evidence | Five behavioral cases for contiguous chunks, replay, geometry/size rejection, corrupted readback, commit-failure retry and auth-before-filesystem; exact CI #592 full pytest 505 passed / 238 subtests, artifact retest 423 tests OK | CI PASS FOR TESTED TEMPORARY POSIX/SQLITE HANDLER SCOPE ONLY — F02 PARTIAL / NOT VERIFIED; deployed E2E BLOCKED |


| `XU-W28-F02-FULL-LIFECYCLE-COMPOSITION-CI-20261214-001` — `06_EVIDENCE/XU_W28_F02_FULL_LIFECYCLE_COMPOSITION_CI_20261214.md` | F02 full candidate handler composition evidence | BEGIN→CHUNK→FINALIZE exact byte/SHA readback; BEGIN→partial CHUNK→ABORT cleanup/quota; incomplete chunks reject finalize; exact CI #595 full pytest 508 passed / 238 subtests, artifact retest 426 tests OK | CI PASS FOR TESTED TEMPORARY POSIX/SQLITE HANDLER COMPOSITION ONLY — F02 PARTIAL / NOT VERIFIED; deployed E2E BLOCKED |


| `XU-W28-F03-UPLOAD-CAPABILITY-TRANSACTIONAL-DESIGN-20261214-001` — `06_EVIDENCE/XU_W28_F03_UPLOAD_CAPABILITY_TRANSACTIONAL_DESIGN_20261214.md` | F03 source-traced capability and one-time permit design | Dedicated `sandbox.file.upload` contract, Core-derived principal, exact Work/destination/mapping/policy/revocation binding, transactional permit consume and crash-recovery design; no code or runtime route implemented | DESIGN ONLY — F03 BLOCKED / NOT IMPLEMENTED / NOT RUNTIME APPROVED |


| `XU-W28-F03-DESIGN-CI-READBACK-20261214-001` — `06_EVIDENCE/XU_W28_F03_UPLOAD_CAPABILITY_TRANSACTIONAL_DESIGN_20261214.md` | F03 design source trace and CI readback | Core source confirms generic grant/JSONL limitations; transactional upload capability design; exact CI #598 508 passed / 238 subtests, artifact retest 426 tests OK | DESIGN ONLY / CI VALIDATES BRANCH SNAPSHOT; F03 BLOCKED / NOT IMPLEMENTED |


| `XU-W28-F04-MCP8030-REGISTRATION-GAP-AUDIT-20261214-001` — `06_EVIDENCE/XU_W28_F04_MCP8030_REGISTRATION_GAP_AUDIT_20261214.md` | F04 source-traced MCP 8030 registration gap audit | Reviewed repository tree and registry/factory sources: legacy factory is explicitly MCP :8020; four upload names absent; no MCP 8030 entrypoint/registry/registration source found in reviewed snapshot; CI #602 508 passed / 238 subtests, artifact retest 426 tests OK, Linux/Windows lifecycle SUCCESS | SOURCE GAP CONFIRMED IN REVIEWED SNAPSHOT — F04 BLOCKED; deployed E2E BLOCKED; Execution Gate CLOSED |


| `XU-W28-F03-ATOMIC-FINALIZE-PERMIT-STORE-20261214-001` — `06_EVIDENCE/XU_W28_F03_ATOMIC_FINALIZE_PERMIT_STORE_CANDIDATE_20261214.md` | F03 isolated SQLite single-use FINALIZE permit persistence candidate | Token digest only; exact grant/principal/Work/upload/destination/mapping/policy/revocation/bytes/SHA binding; atomic ISSUED→CONSUMED transaction; append-only audit; eight new tests committed, exact-SHA CI pending | IMPLEMENTATION CANDIDATE ONLY — F03 overall BLOCKED / NOT CORE-INTEGRATED |

| `CO-W28-20261215-001` — `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` | Continuation source review | Exact-SHA CI run/artifact reconciliation; source-traced F01 POSIX-only boundary, F02 candidate integration gap, F03 Core upload authority gap, F04 MCP :8030 registration gap; PC dependency and gate disposition | RECORDED — CANDIDATE CI VERIFIED; F01/F03/F04 BLOCKED; RELEASE NOT APPROVED |

| CO-W28-20261215-021 | `06_EVIDENCE/CO_W28_F03_CORE8000_COMPOSITION_SEAM_AUDIT_20261215.md` | F03 Core composition seam audit | Traces current W28 branch Core HTTP/MCP entrypoints; records W1111 PR #48 :8000 composition as READ-ONLY unmerged reference only; distinguishes :8001 generic execution authority and isolated SQLite permit persistence | STATIC SOURCE AUDIT — F03 BLOCKED / NO PATCH / NO TEST |
| CO-W28-20261215-022 | 2026-12-15 | F02 BEGIN recovery lock tuple revalidation | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §13 | Source hardening + static regression guard; test execution pending; candidate only; no runtime acceptance. Code commit `c9ed4a1daad529e39ea70329eb5bc6451f493932`, test commit `019f47383781a13bc11ef70035be67482ddbb920`. |
| CO-W28-20261215-023 | 2026-12-15 | F02 CHUNK forward-progress guard | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §14 | Rejects zero-length/excess CHUNK to protect cursor/completeness; static contract updated; execution pending; candidate only. Code `48677bbe3b03b5ec12c028aec62e83c74458a508`, test `d99e3e45b5d8d842ab3cfdb7031a71d0a80f39b5`. |
| CO-W28-20261215-024 | 2026-12-15 | F02 BEGIN destination authority binding | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §15 | Session parent/leaf must resolve exactly to authorized destination; traversal/alternate separators rejected; static regression tests added, execution pending. Code `ad3720778c02af18fa5c121d5423dc75f8a2eb76`, tests `3eadaf2235a79916dfc69f3c4fcb3eeec3a469bb`. |

| CO-W28-20261215-023 | 2026-12-15 | F02 audit provenance gap review | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §16 | Source review: event-time audit omits grant/session/mapping/policy/revocation tuple; migration and runtime authorization binding remain required. No PASS. |

| CO-W28-20261215-025 | 2026-12-15 | F02 SQLite audit provenance schema V4 | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §17 | Adds transactional V3→V4 audit-column migration, event-time grant/session/mapping/policy/revocation tuple persistence, Python + SQLite insert enforcement, identity-substitution guard, and static migration/provenance tests. Test execution pending; fresh Core re-authorization binding remains unresolved; F02 candidate only, no PASS. Source `aafda919fc083bfb8831940810b2200a83c6fa42`, correction `cb80caa773999ae2aaae3542dc8b1bc64d68eeb6`, DB guard `44258a0d6852824e9ad345f986ad1e74560aa4fd`; tests `3b245c0e21ed1551cb9e7391ec1b1b96e757e8d0`, `a106cb9ca628a7fcbe0d75c8e7c35e1da5b69a22`, `6b672f4e9709feb2e33d33cd050cbe9c2eefda05`; evidence `2c937fedc0cb036c5a52f2d1ae45f56c7a00882e`. |

| CO-W28-20261215-026 | 2026-12-15 | F02 verified Core authority-context handoff gap | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §18 | Traced boolean-only FINALIZE/recovery authorization and CHUNK row-only callback; V4 audit currently snapshots persisted ledger context, not a proven fresh Core decision. Typed immutable context handoff remains required; no PASS. |

| CO-W28-20261215-027 | 2026-12-15 | F02 immutable Core authority-context handoff candidate | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §19 | Typed frozen, expiring Core authority tuple now required by CHUNK/FINALIZE/ABORT/recovery ledger mutations; context compared against locked DB row before mutation; CHUNK compares callback row with current ledger before file write. Static tests authored/read back, not executed. Trusted Core producer/service composition and runtime proof remain outstanding; F02 candidate only. |

| CO-W28-20261215-028 | 2026-12-15 | F02 BEGIN authority closure and Core response TTL correction | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §20 | BEGIN reserve/staging/session/abort and PREPARED recovery now require typed fresh Core context and compare persisted authority tuple before mutation; authorization response TTL separated from grant expiry. Static/behavioral test fixtures updated but NOT EXECUTED. Core producer and active service composition remain unproven; F02 candidate only. |

| CO-W28-20261215-029 | 2026-12-15 | F02 ABORT/FINALIZE recovery authority propagation | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §21 | Updated V3 recovery consumers for tuple-returning fresh Core authorization, context-bound identity/terminal writes and FINALIZING retry-safe binding comparison; full POSIX test fixture and static contracts updated; three older handlers explicitly marked superseded. Tests NOT EXECUTED; Core producer/runtime still unproven. |

| CO-W28-20261215-030 | 2026-12-15 | F02 V4 audit-schema reopen validation | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §22 | Adds fail-closed V4 audit authority-column validation on reopen and static schema-contract tests. Not executed; migration/runtime still unverified. |

| CO-W28-20261215-031 | 2026-12-15 | F03 FINALIZE permit-store reopen and clock validation | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §23 | Permit store now fails closed on incomplete V1 table columns or missing append-only audit triggers; injected clock values validated; regression tests authored/read back only. Core authorization and route remain absent; F03 blocked. |

| CO-W28-20261215-032 | 2026-12-15 | F02 FINALIZE recovery exact identity revalidation | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §24 | Recovery revalidates immutable authority/publication binding and exact final device/inode before terminal completion; static regression assertion added. Not executed; F02 candidate only. |

| CO-W28-20261215-033 | 2026-12-15 | Co continuation review handoff | Draft PR [#122](https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/pull/122) and `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §25 | Exposes 68-file W28 candidate delta for independent review only; GitHub reported draft, unmerged and mergeable=false at creation. No tests/runtime claimed; gate remains closed. |

| CO-W28-20261215-034 | 2026-12-15 | Exact-head workflow status readback | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §26 | Current PR #122 head is mergeable=true but draft/unmerged; exact-head push workflow query returned zero runs. No CI or test PASS. |

| CO-W28-20261215-035 | 2026-12-15 | Final continuation SHA and workflow absence | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §27 | Pins final continuation head and confirms zero push workflow runs for that exact SHA; PR #122 remains draft/unmerged. |

| CO-W28-20261215-036 | 2026-12-15 | F03 FINALIZE permit schema semantic-integrity checks | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §28 | Reopen validation now verifies grant/upload unique-index semantics and actual append-only trigger behavior, not just names; tamper regression tests authored/read back only. F03 remains blocked. |

| CO-W28-20261215-037 | 2026-12-15 | F04 MCP :8020 quarantine-boundary regression guard | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §29 | Adds static tests preventing upload operation names from entering legacy :8020 registry/helper; does not register :8030 tools. Not executed; F04 blocked. |

| CO-W28-20261215-038 | 2026-12-15 | DEC-15/R4/R42/R23/R58 controlling-evidence reconciliation | `06_EVIDENCE/CO_W28_CONTINUATION_SOURCE_REVIEW_20261215.md` §30 | Reconciles latest Sandbox governance; PR #122 marked non-authoritative/do-not-merge; exact-byte R4 SHA blocked by newline normalization; no source edits after reconciliation. |
