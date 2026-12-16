# Work 21 — Document Register
Status: INITIAL INVENTORY — NOT COMPLETE
Rule reference: Work 70 DOC-056; preserve legacy files until controlled migration is approved.

| Document / record | Current path | Classification | Status |
|---|---|---|---|
| Work Manifest | AI-SKILLS/00_ROOT/WORK_MANIFEST.md | Governance | Updated baseline |
| Work Structure Standard | AI-SKILLS/00_ROOT/WORK_STRUCTURE_STANDARD.md | Governance | Existing |
| README | README.md | Overview | Existing |
| Concept | 01_CONCEPT.md | Discovery | Existing |
| Agent Stack | 02_AGENT_STACK.md | Architecture/context | Existing |
| Skill Schema | 03_SKILL_SCHEMA.md | Architecture | Existing |
| Multi-agent | 04_MULTI_AGENT.md | Architecture | Existing |
| Skill examples | 05_SKILL_EXAMPLES.md | Reference | Existing |
| ROOM-HOP application | 06_ROOM_HOP_APPLICATION.md | Architecture/context | Existing |
| Research backlog | 07_RESEARCH_BACKLOG.md | Plan/research | Updated — item 19 added |
| External skills research | 08_EXTERNAL_SKILLS_JAMESROCHABRUN_AND_TEAM_HYBRID.md | Research | Existing |
| AI Templates library research | 09_AI_TEMPLATES_PHAN_DONG_GIANG_RESEARCH.md → GitHub `work/21-ai-skills:work/21/09_AI_TEMPLATES_PHAN_DONG_GIANG_RESEARCH.md` | Research | Created — research only; merged to main via PR #62; exact readback PASS |
| Work Dashboard | AI-SKILLS/08_DASHBOARD/ | Dashboard | Scaffold created |
| Dashboard Preview | AI-SKILLS/09_DASHBOARD_PREVIEW/ | Preview | Storage scaffold only |
| Build mapping | AI-SKILLS/05_BUILD/ | Build mapping | Scaffold created |
| Test records | AI-SKILLS/05_TEST/ | Verification | Existing; not rerun |
| Evidence | AI-SKILLS/06_EVIDENCE/ | Evidence | Existing; not revalidated |
| Release | AI-SKILLS/07_RELEASE/ | Release | Existing; no release claim |
| Debug handoff | AI-SKILLS/10_AI_DEBUG_HANDOFF/ | Debug lifecycle | Existing |

This register is an initial inventory, not a complete numbered DOC register. Document IDs, bilingual filenames and official document codes must be reconciled in a later controlled pass.


## GitHub synchronization scope — 2026-11-20
- Repository: hqtt2026-thevinhvtqni/room-meeting-ai
- Branch: work/21-ai-skills
- Base: main @ 70ae3fb762bd4719facbf9448919aa2ab9516429
- Mapping: Sandbox root-level records → work/21/; Sandbox AI-SKILLS/ → work/21/AI-SKILLS/
- Exact-readback verified on main after PR #62 merge: README, 07_RESEARCH_BACKLOG, 09_AI_TEMPLATES research note, WORK_MANIFEST, DOCUMENT_REGISTER, BIEN_BAN_W21, NHAT_KY_THI_CONG_W21 (7/7).
- Scope is partial record synchronization; remaining Work 21 files/folders not yet reconciled or claimed synchronized.

- Merge: PR #62 merged to main; merge commit `2095c1181daaee49dc58390fc2ca7a6576336155`.
- Full Work 21 tree parity: NOT VERIFIED; only the 7 listed records are synchronized.

| Google Agent Skills compatibility review | 10_GOOGLE_AGENT_SKILLS_COMPATIBILITY_REVIEW.md | External source review / Work mapping | Screening recorded 2026-11-22; skill-level verification and adoption OPEN |


| Skill Learning & Optimization Lifecycle | AI-SKILLS/03_ARCHITECTURE/SKILL_LEARNING_OPTIMIZATION_LIFECYCLE_V0.1.md | Architecture extension | Created 2026-12-15; design only; implementation not authorized |

| Lifecycle Contracts v0.2 Validator | AI-SKILLS/05_TEST/validate_lifecycle_contracts_v02.py | Test / validation utility | Authored; execution NOT RUN |
| Lifecycle Contracts v0.2 Validation Dependency | AI-SKILLS/05_TEST/requirements-validation.txt | Test dependency | Optional jsonschema dependency; installation NOT VERIFIED |
| Lifecycle Contracts v0.2 Validator README | AI-SKILLS/05_TEST/LIFECYCLE_CONTRACTS_V0.2_VALIDATOR_README.md | Test instructions / limitations | Authored; execution NOT RUN |

| Lifecycle Evidence Integrity Verifier | AI-SKILLS/05_TEST/verify_lifecycle_evidence_v02.py | Offline evidence verification utility | Authored; execution NOT RUN |
| Lifecycle Evidence Integrity Tests | AI-SKILLS/05_TEST/test_lifecycle_evidence_v02.py | Unit tests | 13 test methods authored; execution NOT RUN |
| WP-21-CONTRACT-04 Evidence Integrity | AI-SKILLS/05_TEST/WP-21-CONTRACT-04_EVIDENCE_INTEGRITY.md | Scope and limitations | Authored; execution NOT RUN |

| Skill Manifest v0.1 Schema | AI-SKILLS/03_ARCHITECTURE/SKILL_MANIFEST_V0.1.schema.json | Architecture / data contract | Authored 2026-12-15; schema check PASS (jsonschema 4.26, sandbox) |
| Skill Manifest v0.1 Spec | AI-SKILLS/03_ARCHITECTURE/SKILL_MANIFEST_SPEC_V0.1.md | Design / verification contract | Authored 2026-12-15; design only; runtime loading NOT IMPLEMENTED |
| Skill Manifest v0.1 Example | AI-SKILLS/03_ARCHITECTURE/SKILL_MANIFEST_EXAMPLE_V0.1.json | Bundled example manifest | Validates with zero errors in sandbox |
| Skill Manifest v0.1 Validator | AI-SKILLS/05_TEST/validate_skill_manifest_v01.py | Validation utility | Authored; CLI PASS on bundled example in sandbox |
| Skill Manifest v0.1 Tests | AI-SKILLS/05_TEST/test_skill_manifest_v01.py | Unit tests | 15 test methods; PASS in sandbox (Python 3.12, jsonschema 4.26) |
| WP-21-SKILL-05 Skill Manifest | AI-SKILLS/05_TEST/WP-21-SKILL-05_SKILL_MANIFEST_V0.1.md | Scope and limitations | Authored; validation RUN in sandbox; runtime NOT RUN |

| Skill Package work-record-filing | AI-SKILLS/05_BUILD/skills/work-record-filing/SKILL.md | Portable skill entry point (LLM-loadable) | Authored 2026-12-15; package integrity tests PASS in sandbox; runtime load NOT RUN |
| Skill Package Manifest | AI-SKILLS/05_BUILD/skills/work-record-filing/skill-manifest.json | Manifest conforming to v0.1 schema | Validates with zero errors in sandbox |
| Skill Package Journal Template | AI-SKILLS/05_BUILD/skills/work-record-filing/references/journal-entry-template.md | Reference template | Authored |
| Skill Package OpenAI Adapter | AI-SKILLS/05_BUILD/skills/work-record-filing/agents/openai.yaml | Model adapter config | Authored; NOT deployed |
| Skill Package Tests | AI-SKILLS/05_TEST/test_work_record_filing_skill.py | Package integrity unit tests | 9 test methods; PASS in sandbox |

| Skill Runtime v0.1 | AI-SKILLS/05_BUILD/runtime/skill_runtime_v01.py | Offline skill loader, tool binding, executor | Authored 2026-12-15; 20 unit tests PASS in sandbox; live MCP wiring NOT RUN |
| Skill Runtime v0.1 Contract | AI-SKILLS/05_BUILD/runtime/SKILL_RUNTIME_V0.1.md | Loader/tool-binding/executor contract and MCP boundary | Authored; runtime NOT WIRED to live MCP |
| Skill Runtime v0.1 Tests | AI-SKILLS/05_TEST/test_skill_runtime_v01.py | Runtime unit tests | 33 test methods; PASS in sandbox |

| WP-21-CONTRACT-05 Runtime Concurrency | AI-SKILLS/05_TEST/WP-21-CONTRACT-05_RUNTIME_CONCURRENCY_V0.1.md | Phase-1 mechanisms + Phase-2 verification criteria | Implemented; 33 runtime tests + execution log PASS in sandbox; wiring NOT AUTHORIZED |
| WP-21-CONTRACT-05 Execution Log | AI-SKILLS/06_EVIDENCE/WP-21-CONTRACT-05_RUNTIME_TESTS_LOG_20261215.md | Test execution log (evidence) | 70/70 tests OK, exit 0, Python 3.12, run 2026-12-15 |

| Review Handoff WP-21-CONTRACT-05 | AI-SKILLS/05_TEST/REVIEW_HANDOFF_WP-21-CONTRACT-05.md | Ka/Qw review checklist + wiring minutes draft | Authored 2026-12-15; all review items NOT VERIFIED; wiring draft NOT SIGNED |

| Skill Discovery & Persistence v0.1 | AI-SKILLS/05_BUILD/runtime/skill_discovery_persistence_v01.py | Discovery index + append-only rollout record store + contracts v0.2 bridge | Authored 2026-12-15 under delegated build; 10 unit tests + E2E PASS in sandbox |
| WP-21-CONTRACT-06 Discovery & Persistence | AI-SKILLS/05_TEST/WP-21-CONTRACT-06_DISCOVERY_PERSISTENCE_V0.1.md | Scope, mechanisms, review note (K9/Q7 added to open gate) | Authored; wiring NOT AUTHORIZED |
| WP-21-CONTRACT-06 Execution Log | AI-SKILLS/06_EVIDENCE/WP-21-CONTRACT-06_DISCOVERY_PERSISTENCE_TESTS_LOG_20261215.md | Test execution log (evidence) | 80/80 tests OK, exit 0, Python 3.12, run 2026-12-15 |
