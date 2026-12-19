# WORK MANIFEST — WORK 28

- **Work ID:** 28
- **Work name:** MCP Tooling Platform
- **Canonical path:** `work/28/MCP-8020-TOOLING-PLATFORM/`
- **Repository:** `hqtt2026-thevinhvtqni/room-meeting-ai`
- **Branch:** `work/28-mcp-tooling-platform`
- **Status:** ACTIVE / INTEGRATION BLOCKED / NOT RELEASED
- **Execution Gate:** CLOSED
- **Authority:** Vinh
- **Delegated Work 28 operational owner / coordinator:** Ka (per Vinh's direct instruction, 2026-11-26)
- **Last governance update:** 2026-11-26

## Mission

Build and verify a secure, reusable MCP tooling platform for ROOM-HOP. The platform must support the complete controlled lifecycle from discovery and planning through implementation, tests, review, evidence, and release handoff. Core :8000 remains the sole authorization and application authority. The platform must not create a parallel authority or unrestricted execution path.

## Active Work 28 execution roles — governance decision 2026-11-26

| AI | Role | Accountability |
|---|---|---|
| Ka | Delegated operational owner / delivery coordinator | Owns remediation F01–F04, implementation dispatch, integration, evidence control, acceptance coordination and handoff within Vinh's authority |
| Vi | Implementation contributor | Implements scoped changes only when dispatched and bounded by Ka; provides exact commit, tests and handoff evidence |
| An | Independent QA / verification | Independently reproduces tests and acceptance evidence; retains authority to report PASS/BLOCKED for QA scope |
| Xu | No active Work 28 assignment | Stops Work 28 implementation/operational coordination and focuses on Work 118 per Vinh's 2026-11-26 instruction |

Co remains excluded from Work 28. This active role map supersedes conflicting historical role assignments without rewriting them. Ka's operational ownership does not waive independent security review: Ka must not self-certify an independent review of changes Ka implemented. A separate independent security disposition remains a release gate and is not assigned by this decision.

## Source-of-truth and execution rules

1. GitHub branch `work/28-mcp-tooling-platform` is the canonical source for code, controlled documents and reviewable changes.
2. Reconcile the current branch HEAD and affected file SHAs before every write. Do not overwrite concurrent changes.
3. GitHub Actions is the reproducible CI evidence lane. Sandbox/MCP 8030 is a supporting build/verification environment; it is not a competing source of truth.
4. Record commit SHA, workflow run, exact test scope, exit/result, and any divergence. CI PASS is not runtime E2E PASS.
5. Do not claim an AI has received or executed an assignment unless there is an observable task acknowledgement or execution artifact. The role assignment in this manifest is governance, not proof of dispatch.
6. All work follows READ → TRACE → ANALYZE → DECIDE → BUILD → RUN → VERIFY → HANDOFF. Keep the canonical Work journal current.
7. Preserve historical reports. Classify them as evidence, review, test output, decision, handoff or archive; do not create competing official minutes or journals.

## Architecture boundaries

- **Core :8000:** sole source of authorization, Work identity/context and application policy.
- **MCP Build/Verification :8030:** remains the supported Build/Verification MCP lane.
- **Runtime MCP:** rebuild as a separate, new Runtime MCP target. The historical MCP :8020 listener is quarantined and DO NOT USE; never probe, restart, activate, modify or route traffic to it.
- **Execution Host :8031:** approved execution boundary only; it must enforce the Core-authorized contract and OS-level containment. No MCP-to-arbitrary-shell path.
- No direct Workspace/DB access, Core bypass, duplicate Core/runtime authority, fail-open execution, fake handlers or placeholder PASS responses.

## Canonical Work records

- Official minutes: `00_ROOT/BIEN_BAN.md`
- Master plan: `01_PLAN/WORK28_MASTER_EXECUTION_PLAN_V2.0.md`
- Architecture decision: `03_ARCHITECTURE/WORK28_ARCHITECTURE_DECISION_V2.md`
- Work-wide execution journal: `00_ROOT/NHAT_KY_THI_CONG.md`
- Document register and evidence classification: `00_ROOT/WORK_DOCUMENT_REGISTER.md`
- Technical evidence: `06_EVIDENCE/`
- AI review / patch / validation handoffs: `10_AI_DEBUG_HANDOFF/` (supporting artifacts only, not official minutes or journal)

## Acceptance and release

Work 28 remains NOT RELEASED until all required contracts, tool registration, security boundaries, Linux and Windows tests, Core-authorized end-to-end execution, independent review, evidence traceability, deployment/rollback and operational handoff are verified. The execution gate remains CLOSED until the release criteria are met and Vinh's approval is recorded where required.

**No document write, source edit, unit test, or CI run alone constitutes product acceptance.**


## Governance amendment — 2026-12-13 (Vinh direct authorization to Co)

Vinh explicitly authorizes Co to take end-to-end technical ownership and execution responsibility for Work 28: architecture reconciliation, implementation, integration, automated testing, GitHub synchronization, E2E verification, deployment preparation, operational documentation and delivery through a usable release. This direct authorization supersedes the prior clause excluding Co and the prior Ka-dispatch-only implementation model for the active delivery period. Historical role tables and records remain preserved.

| AI | Current W28 role under this authorization | Accountability |
|---|---|---|
| Co | End-to-end Technical Delivery Owner / Lead Implementer | Directly owns technical execution, source changes, integration, test automation, CI, release preparation, rollback and operational handoff. May make routine technical decisions within W28 without asking Vinh each time. |
| Ka | Independent architecture/security reviewer | Reviews security boundaries and material implementation changes independently; does not block routine implementation by absence. |
| An | Independent QA / verification | Independently reproduces acceptance tests and records PASS/BLOCKED; does not certify unrun tests. |
| Vi | Optional implementation support | May contribute only where explicitly coordinated by Co; no conflicting parallel candidate or duplicate implementation. |
| Xu | No standing W28 execution assignment | Architecture input only if requested; no dependency on Xu for routine delivery. |

Vinh remains the final authority for product acceptance and any decision that changes ROOM-HOP-wide authority or policy. Co is authorized to implement and prepare deployment within the existing approved architecture, but this does not waive security, test, provenance, rollback or service-identity gates.

Non-negotiable boundaries remain:
- Core :8000 is the sole authorization/application authority; no parallel authority or execution-grant reuse as upload authority.
- MCP Build/Verification :8030 remains the approved build lane.
- Historical MCP :8020 remains quarantined / DO NOT USE. Never probe, restart, activate, modify or route traffic to it. Runtime MCP must be a separate clean deployment with a new service identity and proven source/process identity.
- Execution Host :8031 remains the approved execution boundary; no arbitrary shell, direct DB/Workspace access, fail-open path or fake handler.
- Sandbox is supporting evidence, not canonical source. GitHub branch `work/28-mcp-tooling-platform` remains the canonical source. Reconcile HEAD and file SHA before every write; preserve concurrent work and historical PRs.
- No PASS without executed, reproducible evidence. CI, Sandbox readback and runtime E2E are separate evidence classes.
- No production activation until required Linux/Windows, authorization, transport, security, independent QA, rollback and operational checks are actually satisfied. If a required action needs access to Vinh's PC or a live service unavailable to Co, report the exact blocker and provide the smallest executable handoff; never imply deployment occurred.

**Status at authorization:** ACTIVE / INTEGRATION BLOCKED / NOT RELEASED; Execution Gate CLOSED.


## Governance amendment — 2026-12-14 (Vinh direct takeover by Xu)

Vinh directly instructed Xu to take over and complete Work 28. This amendment supersedes the 2026-11-26 Ka operational delegation and the 2026-12-13 Co end-to-end delivery delegation for the active delivery period. Historical assignments and reports remain preserved as historical evidence.

| AI | Current role | Accountability |
|---|---|---|
| Xu | Delivery owner / technical decision owner | Owns execution sequence, source reconciliation, implementation coordination, integration, evidence, acceptance recommendation and handoff |
| Ka | Independent architecture/security reviewer | Reviews Xu/Vi implementation diffs and security boundaries independently; not execution owner |
| Vi | Bounded implementation support | Implements exact scoped tasks dispatched by Xu |
| An | Independent QA / verification | Reproduces exact-SHA tests and records raw results; no unexecuted PASS |
| Co | Historical evidence contributor only | Prior reports remain evidence; no current execution authority |

Vinh remains final authority for product acceptance, Execution Gate transition and release. All existing source-of-truth, Core authority, MCP 8030, MCP 8020 quarantine, runtime identity, Windows/native validation and release controls remain unchanged. Xu must not claim compile/test/runtime PASS from Sandbox read/write or static source inspection. Work 28 remains ACTIVE / INTEGRATION BLOCKED / NOT RELEASED; Execution Gate CLOSED.


## Governance amendment — 2026-12-19 (Work 70 Owner–CEO baseline adopted)

This amendment adopts the Owner–CEO governance baseline standardized in Work 70. It supersedes conflicting historical operational-role tables for the active period; historical records remain preserved as history.

- **Vinh — Work Owner / Sole Final Authority:** owns Work 28 and retains final product acceptance, release approval, Execution Gate transition, and all Core-owner decisions.
- **Xu / AI-01 — CEO / Delegated Work 28 Operational Executive:** accountable for end-to-end Work 28 operations under Vinh's delegation: execution sequence, role/task assignment, technical coordination, source reconciliation, bounded implementation decisions, integration readiness, evidence quality, risk escalation and handoff. Xu must report material risks, blockers, policy conflicts and release recommendations to Vinh.
- **Ka — F01 implementation accountable:** protected upload namespace and filesystem containment within the approved F01 boundary. Independent review of Ka's own implementation must be performed by another reviewer.
- **Cla — F02 implementation accountable:** upload lifecycle, durable ledger/recovery, crash consistency and matching behavioral tests.
- **Co — F03 implementation accountable:** Core-authorized upload lifecycle/typed receipt integration within the approved DEC-01..05 contracts.
- **Xu — F04 integration accountable:** unified registry/server composition and trusted transport-context boundary; no V54 or caller-supplied grant-token bypass.
- **Qw — Independent QA:** verifies exact source/test identities and independently reproduces acceptance evidence; cannot approve unrun tests.
- **Vi / An — bounded support only when assigned by Xu:** no conflicting parallel candidate or self-approval.

Organizational role assignment is not evidence of agent identity, capability, ACK, dispatch, repository access, credentials, runtime permission or completed work. Each must be evidenced separately.

Xu's CEO delegation does not grant authority to change Core source/schema/API/DDL/configuration, principal registry, credentials, signing keys, trust roots, or Core authorization policy; open the Execution Gate; activate MCP 8020; perform PC/OS/ACL/service/deployment operations; merge or release; or override Vinh's final acceptance. Such actions require the relevant explicit authorization and verified operator capability.

**Current execution routing:** F01 Ka and F02 Cla proceed as the critical path; F03 Co follows the frozen Core contracts and F01/F02 interfaces; F04 Xu composes only after trusted provider interfaces exist; Qw independently verifies. This routing does not assert dispatch or ACK.

**Status unchanged:** F01 BLOCKED; F02 PARTIAL / NOT VERIFIED; F03 BLOCKED; F04 BLOCKED; Integration BLOCKED; MCP 8020 QUARANTINED / DO NOT USE; Runtime NOT AUTHORIZED; Execution Gate CLOSED; Release NOT RELEASED.
