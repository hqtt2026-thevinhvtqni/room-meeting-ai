# 07 — Research Backlog

1. Chuẩn hóa Skill manifest — v0.1 authored 2026-12-15 (`SKILL_MANIFEST_V0.1.schema.json`, spec, example, validator, tests; schema validation RUN in sandbox); runtime loading and registry integration OPEN.
2. Quy định Skill discovery.
3. Skill versioning và compatibility.
4. Skill permissions / sandbox.
5. Skill testing harness.
6. Skill verification/evidence contract.
7. Skill composition: một Skill gọi Skill khác.
8. Skill routing: chọn Skill theo Work.
9. Skill portability giữa Claude/GPT/Gemini/Qwen/Agent runtime.
10. Quan hệ Skill ↔ A2A task/message.
11. Skill ↔ MCP tool discovery.
12. Skill ↔ Memory.
13. Skill ↔ Computer Use.
14. Skill registry cho ROOM-HOP.
15. Skill marketplace/internal catalog — chỉ nghiên cứu, chưa triển khai.
16. **External Skills Mapping** (jamesrochabrun/skills 24 Skills + hybrid team sharing) — xem `08_EXTERNAL_SKILLS_JAMESROCHABRUN_AND_TEAM_HYBRID.md`.
17. Chuyển đổi 5–6 core external Skills sang format Manifest ROOM-HOP — chỉ đề xuất nghiên cứu, chưa triển khai.
18. Mẫu `docs/ai-workflows/` portable cho team hỗn hợp (Claude + non-Claude).
19. **AI Templates Library Research — Phan Đông Giang / aitmpl.com** — xem `09_AI_TEMPLATES_PHAN_DONG_GIANG_RESEARCH.md`; research-only, item-level inventory and compatibility remain OPEN.

## NOW / LATER

NOW:
- Concept
- Schema
- Examples
- Verification contract
- Integration boundaries với MCP/A2A/Execution
- External Skills Mapping & Hybrid strategy (đã ghi nhận 2026-10-30)
- AI Templates Library Research (2026-11-20): enumerate sources, assess Skills/Agents first, inspect licenses/security/compatibility; no installation or implementation.

LATER:
- Registry runtime
- Dynamic skill loading
- Skill marketplace
- Autonomous skill generation
- Portability conversion of external Skills
- Any import/installation/adaptation, only after separate explicit approval

20. **Google Agent Skills — Work Compatibility Review** — xem `10_GOOGLE_AGENT_SKILLS_COMPATIBILITY_REVIEW.md`; W21 canonical mapping owner, W116 source intake, selected consumer Works; screening recorded 2026-11-22; skill-level license/security/commit review and adoption remain OPEN.


21. **Skill Learning & Optimization Lifecycle** — xem AI-SKILLS/03_ARCHITECTURE/SKILL_LEARNING_OPTIMIZATION_LIFECYCLE_V0.1.md; nghiên cứu SkillOpt có chọn lọc: rollout/reflect/aggregate/select/update/gate; implementation NOT AUTHORIZED.
22. **Skill Continuity & Recovery** — cùng tài liệu trên; áp dụng nguyên tắc PLAN/FINDINGS/PROGRESS, checkpoint/resume, provenance và chống stale context; không trao authority cho continuity files.
23. **Skill Evaluation, Versioning & Rollback** — frozen/held-out validation, independent gate, immutable candidate, promotion/rollback; thiết kế trước, chưa triển khai.
