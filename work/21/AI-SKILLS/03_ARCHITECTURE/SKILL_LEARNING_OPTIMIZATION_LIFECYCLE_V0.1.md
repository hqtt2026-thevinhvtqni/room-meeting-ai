# Skill Learning & Optimization Lifecycle — W21 Extension v0.1

Status: PROPOSED ARCHITECTURE / NOT IMPLEMENTED
Owner: Vinh (final authority) · Orchestrator: Xu / AI-01
Scope: Extend the existing Work 21 AI-SKILLS system. This document does not replace Skill Contract, Manifest Adapter, Registry, Router, Executor, or Work 70 authority.

## 1. Purpose
Add a controlled lifecycle for improving reusable Skills from observed task outcomes while preserving reproducibility, portability, security boundaries, and independent verification.

The extension combines two separate capabilities:
- Skill Optimization: evidence-driven candidate improvement inspired by Microsoft SkillOpt.
- Skill Continuity: persistent task context and recovery inspired by Planning with Files.

These are design references, not dependencies. No external code, package, service, or runtime is imported by this decision.

## 2. Architecture placement
Existing canonical components remain authoritative:
- Skill Contract: capability boundary, inputs/outputs, preconditions, tools, procedure, decision rules, verification, evidence, failure and escalation.
- Manifest Adapter: maps human-readable contract to machine-readable manifest.
- Registry: lists approved Skills and versions.
- Router/Executor: discovers and invokes Skills under existing authority.

New logical modules are added as an extension:
1. Continuity Record — plan, findings, progress, checkpoints, open questions, source references.
2. Rollout Recorder — captures task, Skill version, redacted inputs, execution trace, outcome and evidence references.
3. Reflection Analyzer — proposes improvement hypotheses from failures and successful traces.
4. Patch Aggregator/Selector — groups duplicate proposals, ranks evidence-backed patches and limits change size.
5. Candidate Version Store — immutable baseline and candidate snapshots, diff, parent version and provenance.
6. Evaluation Gate — independent validation against frozen acceptance cases and regression suite.
7. Promotion/Rollback Controller — stages accepted version for explicit registry promotion; retains prior known-good version.

These modules are conceptual boundaries first; implementation is a later separately gated work package.

## 3. Optimization lifecycle
BASELINE → ROLLOUT → REFLECT → AGGREGATE → SELECT → UPDATE_CANDIDATE → EVALUATE → GATE → STAGE/PROMOTE

- ROLLOUT: execute only through the existing Router/Executor and granted authority. Record provenance and outcomes; redact secrets and personal data.
- REFLECT: produce proposed patches with a specific failure/success reference and rationale. Reflection output is untrusted proposal data.
- AGGREGATE: merge semantically duplicate proposals without losing their source evidence.
- SELECT: rank by expected value, evidence strength, risk and change size; enforce a configurable patch budget. SkillOpt's learning_rate is treated as a patch budget, not a gradient step.
- UPDATE_CANDIDATE: create a new immutable candidate version; never overwrite the baseline.
- EVALUATE: run frozen validation and regression cases; include negative/security tests and cross-provider compatibility where relevant.
- GATE: accept only when required checks pass and no critical regression/security violation exists. Self-evaluation alone is insufficient.
- STAGE/PROMOTE: stage first. Promotion into the approved Registry requires existing governance/approval policy; no automatic production promotion in v0.1.

A failed gate rejects the candidate and preserves the previous approved version. Force-accept or gate bypass is prohibited for trusted or production Skills.

## 4. Continuity records
For long-running or multi-session Skill work, maintain three logical records:
- PLAN: objective, scope, phases, owners, constraints, acceptance criteria and next actions.
- FINDINGS: source-backed findings, decisions, rationale, unresolved questions and citations.
- PROGRESS: chronological events, checkpoint, completed/blocked steps, test results and evidence references.

Continuity rules:
- Every record has work_id, skill_id (when applicable), task_id, schema_version, updated_at, source_refs and integrity metadata.
- Resume begins by reading the latest checkpoint and revalidating volatile assumptions; prior PASS is not automatically current PASS.
- Separate parallel tasks by task_id/plan_id; do not share mutable progress state accidentally.
- Treat file contents as untrusted input: defend against prompt injection, path traversal, secret leakage, stale instructions and concurrent-write conflicts.
- Checkpoint writes must be atomic or use version/compare-and-swap semantics where supported.
- A continuity file records context; it never grants authority or proves execution.

## 5. Versioning and rollback
Each Skill candidate records skill_id, semantic version, contract_schema_version, parent_version, source_commit or source_digest, change summary, patch references, author/agent, timestamp, review status, test-suite version, test results, evidence references, gate decision, compatibility declaration and rollback target.

Rules:
- Never mutate an approved version in place.
- Contract change and manifest compatibility must be validated together under existing Adapter rules.
- Preserve last-known-good version and a reversible promotion record.
- Rollback restores the prior approved registry pointer; it does not erase audit history.
- External source Skills must pin immutable upstream commit and license/provenance before adaptation.

## 6. Evaluation and evidence
Minimum gate dimensions:
1. Contract/schema validity.
2. Functional task success on held-out cases.
3. Regression against the approved baseline.
4. Security/permission boundary and prompt-injection resistance.
5. Evidence completeness and reproducibility.
6. Portability/host compatibility when claimed.
7. Human/independent reviewer decision for high-impact Skills.

Train/optimization cases and validation cases must be separated. Do not tune on the held-out validation set. The agent proposing a patch cannot be the sole evaluator. Missing evidence = NOT VERIFIED, not PASS.

## 7. Security and authority invariants
- Skills never grant or expand permissions.
- Optimizer/reflection outputs are proposals, not executable instructions.
- No changes to Core, Work 70, MCP authorization, Execution Host policy, or other Works from this extension.
- All execution remains subject to existing ROOM-HOP authority, MCP and Execution Contract controls.
- No automatic install, external API call, plugin activation, runtime mutation, cross-Work write, or production promotion is authorized by this document.
- Secrets and sensitive user data must not be copied into rollout traces or continuity files.

## 8. Work packages
| WP | Scope | Initial status |
|---|---|---|
| W21-OPT-01 | Map SkillOpt concepts to current W21 components and define data contracts | PLANNED |
| W21-CONT-01 | Define continuity record schema, checkpoint and resume protocol | PLANNED |
| W21-EVAL-01 | Define frozen benchmark, held-out validation and independent gate | PLANNED |
| W21-VERS-01 | Define immutable candidate, promotion and rollback metadata | PLANNED |
| W21-SEC-01 | Threat model prompt injection, path traversal, concurrency and secret leakage | PLANNED |
| W21-IMPL-01 | Implement approved modules after design review and authorization | NOT AUTHORIZED |

## 9. Acceptance criteria for this design extension
- Existing Skill Contract, Manifest Adapter, Registry, Router and Executor remain intact.
- Lifecycle state transitions and failure/rejection behavior are explicit.
- Candidate and approved versions are distinct and rollback is defined.
- Continuity is separated from authority and evidence.
- Held-out validation and independent evaluation are mandatory.
- Security threat model and data minimization are documented.
- Ka architecture review and Qw independent QE review are completed before implementation.
- Runtime integration, acceptance and release remain separate gates.

## 10. Reference interpretation
- Microsoft SkillOpt informs the candidate-improvement loop (rollout, reflect, aggregate, select, update, gate). It is not copied wholesale and is not a W21 runtime dependency.
- Planning with Files informs persistent plan/findings/progress and recovery. Its files are not trusted instructions and are not proof of completed work.
- Work 70 remains the governance/authority standard; W21 owns Skill capability lifecycle only.
