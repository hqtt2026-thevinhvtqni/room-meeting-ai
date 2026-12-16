

## W21-20261025-TRANSFER-GPT-WORK-RECORDS
- Work: 21 — AI-SKILLS (đã đọc WORK_MANIFEST.md qua MCP).
- Người thực hiện / lập hồ sơ: Vi — CODER.
- Thời gian thực hiện: 2026-10-25T19:39:21+07:00 đến thời điểm lập hồ sơ; giờ bắt đầu là mốc kiểm tra Work, không phải thời điểm của lệnh người dùng.
- Thời gian lập hồ sơ: 2026-10-25T19:40:38+07:00.
- Nguồn yêu cầu: Người dùng yêu cầu “Chuyển skill vào room qua mcp vào work 21”.
- Mức nguồn: ĐÃ XÁC MINH TRỰC TIẾP.
- Phạm vi: sao chép skill vào Sandbox Work 21 qua ROOM-HOP MCP 8030; không phải kích hoạt runtime.
- Kết quả: tạo 3 tệp dưới roomhop-skills/gpt-work-records/ gồm SKILL.md, references/templates.md, agents/openai.yaml. Đọc lại từng tệp bằng sandbox_read, nội dung khớp chính xác bản nguồn.
- Trạng thái: DONE cho sao chép và xác minh 3 tệp; tích hợp loader/runtime NOT RUN trong tác vụ này; chưa có An PASS/Ka APPROVE.
- Bằng chứng: 3 đường dẫn trên là tệp thực đã đọc lại; nguồn gốc skill gpt-work-records từ Skills cá nhân. Công cụ create trả status=ok, operation=create cho cả 3; read trả status=ok và content khớp bản nguồn cho cả 3.
- Bước tiếp theo: dùng SKILL.md và references/templates.md khi lập hồ sơ Work; nếu cần tự động nạp vào runtime phải kiểm tra hợp đồng loader riêng.

### Nhật ký thao tác
READ: liệt kê Work 21; đọc manifest, transcript và metadata mẫu. BUILD: tạo 3 tệp skill theo đường dẫn đã nêu. VERIFY: đọc lại và so sánh chính xác nội dung, đạt 3/3. HANDOFF: lập biên bản, nhật ký, transcript. Trạng thái lưu các hồ sơ được kiểm tra đọc lại sau thao tác ghi; mục này không tự chứng nhận kết quả của lần đọc tương lai.
[KÝ: VI | CODER]


## W21-20261030-EXTERNAL-SKILLS-JAMESROCHABRUN-HYBRID
- Work: 21 — AI-SKILLS.
- Người thực hiện: Grok (MCP 8030).
- Thời gian: 2026-10-30.
- Yêu cầu: Quy hoạch phân tích jamesrochabrun/skills + chiến lược Hybrid team (nhiều người không dùng Claude) vào Work 21.
- Thao tác:
  1. List works → xác nhận work_id=21 (AI-SKILLS).
  2. List files Work 21.
  3. Read README.md, 01_CONCEPT.md, 07_RESEARCH_BACKLOG.md, BIEN_BAN, NHAT_KY.
  4. Create `08_EXTERNAL_SKILLS_JAMESROCHABRUN_AND_TEAM_HYBRID.md`.
  5. Update `07_RESEARCH_BACKLOG.md` (thêm 16-18).
  6. Append BIEN_BAN_W21.md + NHAT_KY_THI_CONG_W21.md.
- Kết quả: DONE ghi nhận research. Chưa chạy conversion hay tạo mẫu docs.
- Bằng chứng: Các lệnh create/write/append trả status=ok.
[KÝ: GROK]


## W21-20261107-WORK70-NORMALIZATION-DASHBOARD-FIRST
- Work: 21 — AI-SKILLS.
- Thời gian: 2026-11-07 11:04–11:06 (+07:00), ghi nhận theo thời điểm thực hiện trong phiên.
- Điều phối: Xu / AI-01.
- Reviewer được phân công ở baseline: Ka / AI-02 (kiến trúc); Qw / AI-05 (QE độc lập, chưa thực hiện trong lượt này).
- Yêu cầu: Chuẩn hóa Work 21 theo Work 70, ưu tiên Work Dashboard.
- READ: Liệt kê trực tiếp Sandbox Work 21 và Work 70; đọc Work 21 manifest, README, Work Structure Standard; đọc Work 70 manifest, DOC-085 và Dashboard README/schema/reference.
- DECISION: Giữ nguyên toàn bộ dữ liệu gốc. Dùng AI-SKILLS/00_ROOT làm vùng hồ sơ Work hiện hữu; không tạo 00_GOVERNANCE vì Work 70 quy định 00_ROOT. Không di chuyển source. Phân biệt Work Dashboard với Product Dashboard theo DOC-085.
- BUILD: Tạo AI-SKILLS/08_DASHBOARD/{README.md,index.html,WORK_STATUS.json,WORK_STATUS.schema.json}; tạo AI-SKILLS/09_DASHBOARD_PREVIEW/README.md; tạo AI-SKILLS/05_BUILD mapping area và BUILD_MAPPING_REGISTER.md. 05_BUILD chỉ là lớp mapping, source gốc vẫn ở các thư mục hiện tại.
- VERIFY: Tất cả thao tác create trả status=ok. Chưa hoàn tất read-after-write toàn bộ file; chưa chạy schema validator, browser E2E hoặc Qw review.
- Trạng thái: DASHBOARD SCAFFOLD CREATED; BUILD MAPPING SCAFFOLD CREATED; STRUCTURAL NORMALIZATION IN PROGRESS; NOT PASS; NOT ACCEPTED; NOT RELEASED.
- Giới hạn: Sandbox độc lập, chưa đồng bộ GitHub; snapshot local, không phải Core live. WP/phase dashboard là baseline điều hướng sơ bộ cần đối chiếu với tài liệu nguồn và được Qw kiểm chứng.
- Bước tiếp theo: readback tất cả file mới; kiểm tra JSON/schema và dashboard; hoàn thiện manifest/document register/nhật ký theo DOC-056; sau đó mới lập kế hoạch đồng bộ GitHub qua nhánh/PR được phép.
[KÝ: XU | AI-01 — COORDINATION]


## W21-20261107-WORK70-NORMALIZATION-MANIFEST-REGISTER
- READ/ANALYZE: Đối chiếu lại cấu trúc Work 21 hiện hữu với Work 70; xác nhận Work 21 có các thư mục source riêng, nên không được di chuyển để ép cây thư mục đồng dạng.
- BUILD: Cập nhật AI-SKILLS/00_ROOT/WORK_MANIFEST.md với authority, source mapping, lifecycle baseline, hai loại Dashboard, preservation rules và acceptance criteria; tạo AI-SKILLS/00_ROOT/DOCUMENT_REGISTER.md làm inventory ban đầu.
- VERIFY: Đọc lại Dashboard JSON bằng sandbox_read_probe và parse JSON trong lượt này. Kết quả: valid_json=true; work_id=21; đủ 9 phases; current_phase tồn tại; gate fields hợp lệ; WP có owner/reviewer; source_mode=local_snapshot; không có progress_percent tự suy diễn.
- READBACK: Các file Dashboard, schema, HTML, mapping register, preview README và nhật ký đều trả status=ok khi đọc lại. Nội dung đã có; chưa xác nhận render trên browser.
- Trạng thái: PASS chỉ cho kiểm tra cấu trúc JSON và read-after-write của các file đã liệt kê; toàn Work normalization vẫn IN_PROGRESS. Schema validator thực thụ, browser E2E, Qw review, GitHub sync và release: NOT RUN / NOT VERIFIED.
- Bước tiếp theo: chạy schema validation + browser E2E, kiểm tra nội dung manifest/register, giao Ka review kiến trúc và Qw review độc lập; sau đó mới đồng bộ GitHub theo quy trình branch/PR.
[KÝ: XU | AI-01]


## W21-20261120-AI-TEMPLATES-PHAN-DONG-GIANG-RESEARCH-ONLY
- Time: 2026-11-20 (UTC+07).
- Actor: Xu / AI-01.
- Scope: intake and recording of Phan Đông Giang AI Templates library into existing Work 21 — AI-SKILLS for research only.
- READ:
  - sandbox_list_works: status=ok, count=71; Work ID 21 exists as AI-SKILLS, manifest_exists=true.
  - sandbox_list(work_id=21): read current file inventory; confirmed existing canonical nested project area AI-SKILLS/ and existing root research records.
  - sandbox_read_probe: read AI-SKILLS/00_ROOT/WORK_MANIFEST.md, AI-SKILLS/00_ROOT/DOCUMENT_REGISTER.md, README.md, 07_RESEARCH_BACKLOG.md, 08_EXTERNAL_SKILLS_JAMESROCHABRUN_AND_TEAM_HYBRID.md, BIEN_BAN_W21.md, NHAT_KY_THI_CONG_W21.md and WORK_STRUCTURE_STANDARD.md.
  - Direct page read: https://phandonggiang.com/ai-templates; observed 11 category labels and Claude Code & ChatGPT Codex positioning. Catalog area indicated loading; item-level inventory not obtained.
- ANALYZE:
  - Work 21 already owns AI Skills research and portable reusable skill capability; new standalone Work would duplicate scope.
  - Existing Work 21 has a prior external skills research note, so this library is added as a separate research note and backlog item, not as a new Work.
- DECIDE:
  - Use Work 21 (AI-SKILLS), no new Work ID.
  - Research-only boundary. No installation, execution, code import, runtime change, MCP/plugin activation, GitHub synchronization, or changes to other Works.
- BUILD:
  - Create 09_AI_TEMPLATES_PHAN_DONG_GIANG_RESEARCH.md.
  - Update 07_RESEARCH_BACKLOG.md with item 19 and NOW priority.
  - Update AI-SKILLS/00_ROOT/DOCUMENT_REGISTER.md.
- VERIFY:
  - Write acknowledgements/read-after-write are pending in this entry until exact readback completes.
  - No source-item enumeration, static security review, license review, compatibility test, installation, runtime test or independent QE performed.
- Status: DONE only for research intake artifact creation after successful readback; item-level research OPEN; implementation NOT AUTHORIZED.
- Next: enumerate actual upstream items; inspect source/version/license/security; compare against W21 schema and existing skills; submit shortlist for Vinh's decision.


### Read-after-write verification — 2026-11-20 (UTC+07)
- Exact `sandbox_read_probe` returned status=ok for all five changed records:
  1. `09_AI_TEMPLATES_PHAN_DONG_GIANG_RESEARCH.md`
  2. `07_RESEARCH_BACKLOG.md`
  3. `AI-SKILLS/00_ROOT/DOCUMENT_REGISTER.md`
  4. `BIEN_BAN_W21.md`
  5. `NHAT_KY_THI_CONG_W21.md`
- Verification: 5/5 records readable after write; required research title, backlog item 19, document-register row and minutes/journal entry observed in returned content.
- Result: PASS for Sandbox write/readback of the five records only. Not a PASS for catalog completeness, item-level research, compatibility, security, license, installation, runtime, QE, GitHub parity or Work acceptance.


## W21-20261120-GITHUB-INITIAL-SYNC
- Time: 2026-11-20 (UTC+07).
- Actor: Xu / AI-01.
- Scope: Establish canonical GitHub mapping and synchronize the current Work 21 research/governance records, following Vinh's explicit instruction.
- READ:
  - GitHub room-meeting-ai/main HEAD: 70ae3fb762bd4719facbf9448919aa2ab9516429.
  - Exact fetch of anticipated work/21/* paths returned 404; GitHub indexed search did not find the new research note.
  - W21 Manifest readback said exact GitHub mapping/commit must be pinned before synchronization.
  - W112 Execution Journal events 007–015 record W21 as NOT SYNCED and explicitly prohibit manufacturing an unowned target path.
- DECIDE:
  - Owner instruction now authorizes creation/synchronization.
  - Create dedicated branch `work/21-ai-skills` from main SHA 70ae3fb762bd4719facbf9448919aa2ab9516429.
  - Map Sandbox `AI-SKILLS/` → GitHub `work/21/AI-SKILLS/`; Sandbox root-level Work records → GitHub `work/21/`; research note → `work/21/09_AI_TEMPLATES_PHAN_DONG_GIANG_RESEARCH.md`.
  - Keep main unchanged; use auditable branch and PR.
- BUILD:
  - Branch creation acknowledged by GitHub.
  - Update W21 Manifest, Document Register and research note to record the mapping and clarify that record synchronization does not authorize installation/implementation.
  - Synchronize README, research backlog, research note, Manifest, Document Register, Biên bản and Nhật ký.
- VERIFY:
  - Exact-path GitHub fetch/readback and content equality are pending.
  - PR creation/merge is pending; do not claim full Work parity.
- Boundary: Research/governance records only. No package install, script execution, MCP/plugin activation, runtime/config change, main write, merge, product implementation or acceptance claim.
- Status: IN PROGRESS until all intended files are read back and the PR is created.
- Next: exact GitHub readback; update this journal with per-file commits/blob SHAs and PR details; compare branch tree to declared sync scope.


### GitHub exact readback — 2026-11-20
- Branch: `work/21-ai-skills`; base main SHA `70ae3fb762bd4719facbf9448919aa2ab9516429`.
- Exact UTF-8 content comparison: 7/7 Sandbox records equal GitHub branch records.
- Paths and GitHub blob SHAs:
  - `work/21/README.md` — `453e732651f88c14291b33a1d23eb448cb1cec6a`
  - `work/21/07_RESEARCH_BACKLOG.md` — `10e197ce9c44a18bab3b1926a26cd51dd5d205f1`
  - `work/21/09_AI_TEMPLATES_PHAN_DONG_GIANG_RESEARCH.md` — `732f6c246eca57db17d8146e8add54f384955991`
  - `work/21/AI-SKILLS/00_ROOT/WORK_MANIFEST.md` — `1d9fe285402fb5cfe6f85c62070f58f73a9f6550`
  - `work/21/AI-SKILLS/00_ROOT/DOCUMENT_REGISTER.md` — `ded95adcf93c42e78475252e32ca0b1c9c7f13c0`
  - `work/21/BIEN_BAN_W21.md` — `9d435d4ba2e176ecae2d1d6e7e3c50eb18d6dad4`
  - `work/21/NHAT_KY_THI_CONG_W21.md` — `08368fec53d71f3ce015848eab6819a0ee7be4b2`
- Result: PASS — exact content equality for these 7 paths on the feature branch.
- Limitation: This is PARTIAL synchronization of scoped records. Remaining Work 21 files/folders are not yet inventoried or synchronized; no full-tree parity claim.
- Main unchanged; no merge; no installation, runtime, test, QE, acceptance or release operation.
- Next: update register/journal with readback result, open draft PR, inspect PR metadata and final branch state.


### PR creation and handoff — 2026-11-20
- Created draft PR #62: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/pull/62.
- Repository: hqtt2026-thevinhvtqni/room-meeting-ai; head `work/21-ai-skills`; base `main`; base SHA `70ae3fb762bd4719facbf9448919aa2ab9516429`.
- PR state at creation: OPEN, DRAFT, UNMERGED; changed_files=7; additions=495; deletions=0; commits=10; mergeable=false.
- No merge, no direct main write, no runtime or product changes.
- Status: PARTIAL SYNC — seven scoped records exact-readback verified; remaining Work 21 tree not reconciled. PR awaits review; merge not authorized/performed.
- Next: reconcile remaining Work 21 tree and obtain independent review before any merge decision.


### PR #62 merge and main verification — 2026-11-20
- PR #62: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/pull/62; successfully merged to main.
- Merge commit / observed main HEAD: `2095c1181daaee49dc58390fc2ca7a6576336155`.
- Exact-path fetch from main confirmed all 7 scoped files exist and are readable:
  - `work/21/README.md` — blob `453e732651f88c14291b33a1d23eb448cb1cec6a`
  - `work/21/07_RESEARCH_BACKLOG.md` — blob `10e197ce9c44a18bab3b1926a26cd51dd5d205f1`
  - `work/21/09_AI_TEMPLATES_PHAN_DONG_GIANG_RESEARCH.md` — blob `732f6c246eca57db17d8146e8add54f384955991`
  - `work/21/AI-SKILLS/00_ROOT/WORK_MANIFEST.md` — blob `1d9fe285402fb5cfe6f85c62070f58f73a9f6550`
  - `work/21/AI-SKILLS/00_ROOT/DOCUMENT_REGISTER.md` — blob `273c87e610e2ed85f2c0c12a49f2b798bd39f7cf`
  - `work/21/BIEN_BAN_W21.md` — blob `ae76506cf871a89cc010e95526d219733a2a0e72`
  - `work/21/NHAT_KY_THI_CONG_W21.md` — blob `2d3412f9b4b139b118facdb0178ebfb30f4c6e15`
- Status: PASS for seven scoped files present/readable on main. This is PARTIAL synchronization; full Work 21 tree parity remains NOT VERIFIED. No tests/QE/acceptance/release claim.
- Next: reconcile remaining Work 21 file inventory and synchronize only after mapping/preservation review.

## 2026-11-20 08:01 +07 — Xu / AI-01 — Tiếp nhận kế hoạch taxonomy LLM 120 concepts
- Phạm vi: Bổ sung kế hoạch chuyển nguồn cheat sheet 120 khái niệm LLM thành taxonomy song ngữ cho W21.
- Phương pháp: Giữ cấu trúc nguồn 4 nhóm × 30 mục; xác định trường dữ liệu, 4 tầng học tập và kiểm soát chất lượng.
- Kết quả: Tạo `AI-SKILLS/02_EXTENSION/LLM_120_CONCEPTS_BILINGUAL_LEARNING_TAXONOMY_PLAN.md`; liên kết nguồn gốc và ownership tại W116.
- Trạng thái: DONE cho kế hoạch; TRANSCRIPTION NOT STARTED / NOT VERIFIED. Chưa tuyên bố hoàn thành glossary hoặc năng lực học viên.
- Bước tiếp theo: Phiên âm đủ 120 mục từ ảnh gốc; kiểm tra tên tiếng Anh và số thứ tự; sau đó mới bổ sung giải thích song ngữ và bài tập.
- Giới hạn: Sandbox-only; chưa đồng bộ GitHub, chưa có kiểm tra độc lập.

## 2026-11-20 08:02 +07 — Xu / AI-01 — Phiên âm chỉ mục 120 khái niệm từ ảnh nguồn
- Phạm vi: Phiên âm tên tiếng Anh và thứ tự 120 mục theo đúng 4 nhóm hiển thị trong ảnh Vinh cung cấp.
- Kết quả: Tạo `AI-SKILLS/02_EXTENSION/LLM_120_CONCEPTS_SOURCE_INDEX_V0.1.md` gồm 4 nhóm, mỗi nhóm 30 mục; giữ nguyên thứ tự nguồn.
- Kiểm soát: Đây là source index/transcription draft, chưa phải glossary song ngữ, chưa có giải thích kỹ thuật, chưa xác minh độc lập. Các điểm có thể cần rà soát được giữ nguyên thay vì tự ý sửa.
- Trạng thái: DONE cho bản phiên âm đầu tiên; technical review, Vietnamese translation, examples and assessments PENDING.
- Bước tiếp theo: đối chiếu đủ 120 mục với ảnh gốc; bổ sung giải thích song ngữ và liên kết concept-to-skill; sau đó gửi review độc lập.


## W21-20261122-GOOGLE-AGENT-SKILLS-COMPATIBILITY-SCREEN
- Time: 2026-11-22 07:09 (+07) session timestamp.
- Actor: Xu / AI-01.
- Method: READ → TRACE → ANALYZE → DECIDE → BUILD → VERIFY (recording only).
- READ: Sandbox list_works returned 73 Works; checked presence of W21, W116, W17, W22, W19, W102, W103, W05, W09, W10, W14, W23, W30, W32, W50 and W118. Read W21 manifest, skill contract, registry, minutes, journal, backlog and document register; read W116 resource evaluation standard and Work mapping precedent; read W17 manifest/capability matrix, W22 manifest and W50 APDS. Inspected upstream google/skills README and index listing.
- ANALYZE: W21 already owns reusable/portable/verifiable Agent Skills and has a Skill Contract/Registry; W116 already owns external source intake/provenance. Creating W119 would duplicate existing ownership. Consumer Works must retain their own scope and approval boundaries.
- DECIDE: W21 remains central mapping owner; W116 source intake; W17/W22/W19/W102/W103/W23 are high-relevance consumers; W05/W09/W10/W14/W32/W118/W30 conditional; W50/W70 governance references only. No cross-Work changes authorized by this screen.
- BUILD: Created `10_GOOGLE_AGENT_SKILLS_COMPATIBILITY_REVIEW.md`; appended backlog item 20; appended Document Register row; appended W21 minutes and this journal entry.
- VERIFY: Create/append tool acknowledgements returned below; exact read-after-write verification still pending. No individual upstream skill file, per-skill license, immutable commit, hash, dependency or static security review was completed. No runtime or integration test was run.
- Status: DONE only for screening document/record creation after readback; Work compatibility mapping RECORDED; skill-level verification NOT RUN; consumer adoption NOT APPROVED; runtime integration NOT AUTHORIZED; Work 21 NOT PASS / NOT ACCEPTED / NOT RELEASED.
- Next: read back all five changed records; then enumerate P0 upstream skill candidates and pin source commit before static license/security/schema review.


## W21-20261215-SKILL-LEARNING-OPTIMIZATION-NORMALIZATION
- READ: sandbox_list_works xác nhận Work ID 21 = AI-SKILLS, manifest_exists=true; sandbox_list trả inventory thực tế của Work 21.
- READ evidence: sandbox_read_probe đọc trực tiếp WORK_MANIFEST, DOCUMENT_REGISTER, SKILL_CONTRACT, SKILL_MANIFEST_ADAPTER, 07_RESEARCH_BACKLOG, WORK_STATUS.json, BIEN_BAN_W21 và NHAT_KY_THI_CONG_W21.
- Baseline facts: Skill Contract quy định Skill không cấp authority; Adapter yêu cầu consistency giữa SKILL.md và manifest; backlog đã có các hạng mục portability, testing, verification/evidence, Registry và external skill research. Dashboard baseline cho biết Work chưa được nghiệm thu/phát hành.
- DECIDE: mở rộng kiến trúc bằng lifecycle cải tiến Skill và continuity; không thay thế thành phần hiện hữu, không triển khai dependency SkillOpt/PWF.
- BUILD: tạo architecture extension và append các hồ sơ quản trị/backlog.
- VERIFY: read-after-write sẽ được ghi nhận riêng sau khi công cụ trả nội dung đọc lại. Không coi acknowledgement ghi file là PASS.
- Boundaries: không sửa code/runtime, không tự động promote Skill, không thay đổi Work 70/Core/MCP/Execution Host, không cross-Work write, không GitHub sync.
- Status: DESIGN ONLY; implementation NOT AUTHORIZED; independent review PENDING; acceptance/release NOT CLAIMED.


## W21-20261215-SKILL-MANIFEST-V01
- Work: 21 — AI-SKILLS (backlog item 1; NOW items Schema, Examples, Verification contract).
- Người thực hiện: Vibe (AI agent), thi công theo chỉ thị Vinh ("xây dựng tiếp"); vai trò CODER/RESEARCH tạm thời, không phải vai trò Xu/An/Ka/Qw chính thức.
- Thời gian: 2026-12-15T09:12+07:00 (UTC+07).
- Nguồn yêu cầu: chỉ thị người dùng; kế thừa chuỗi PR #111–#120 (lifecycle contracts v0.2, validator, evidence integrity).
- READ: đọc main @ aca19d7 (work/21 full tree), AGENTS.md (quy tắc 06), WORK_STATUS.json, 07_RESEARCH_BACKLOG, DOCUMENT_REGISTER, schemas và validator v0.2 hiện hữu.
- DECIDE: xây Skill Manifest v0.1 theo nguyên tắc Work 21 (evidence-first; Skill không cấp authority; Skill không thay thế Tool/MCP); bổ sung validator stdlib-mirror để chạy được môi trường không có jsonschema.
- BUILD:
  - `AI-SKILLS/03_ARCHITECTURE/SKILL_MANIFEST_V0.1.schema.json` (Draft 2020-12, additionalProperties:false, authority.grants_execution const false).
  - `AI-SKILLS/03_ARCHITECTURE/SKILL_MANIFEST_SPEC_V0.1.md` (spec + giới hạn).
  - `AI-SKILLS/03_ARCHITECTURE/SKILL_MANIFEST_EXAMPLE_V0.1.json` (ví dụ bundled).
  - `AI-SKILLS/05_TEST/validate_skill_manifest_v01.py` (jsonschema + semantic guardrails + CLI).
  - `AI-SKILLS/05_TEST/test_skill_manifest_v01.py` (15 unit tests).
  - `AI-SKILLS/05_TEST/WP-21-SKILL-05_SKILL_MANIFEST_V0.1.md` (phạm vi, giới hạn).
  - Append DOCUMENT_REGISTER; cập nhật backlog item 1.
- VERIFY (RUN trong sandbox Python 3.12, jsonschema 4.26):
  - `python -m unittest -v test_skill_manifest_v01.py` → 15/15 OK, exit 0.
  - `python validate_skill_manifest_v01.py ../03_ARCHITECTURE/SKILL_MANIFEST_EXAMPLE_V0.1.json` → PASS, exit 0.
  - `Draft202012Validator.check_schema(SCHEMA)` → PASS.
  - Read-back: các file ghi đã đọc lại bằng công cụ file khi commit; xác minh độc lập (An/Ka/Qw) chưa thực hiện.
- Boundaries: không chạy runtime, không nạp skill vào loader, không ghi registry, không sửa Work khác, không thay đổi lifecycle contracts v0.2, không merge PR.
- Status: DONE cho schema/spec/example/validator/tests và validation RUN trong sandbox; runtime integration NOT IMPLEMENTED; independent QE PENDING; acceptance/release NOT CLAIMED.
- Next:QE độc lập review manifest spec; map manifest_schema_version vào candidate_version contract; quyết định registry field cho manifest; đến hạn đối chiếu external skills (jamesrochabrun, Phan Đông Giang) với schema v0.1.


## W21-20261215-SKILL-PACKAGE-WORK-RECORD-FILING
- Work: 21 — AI-SKILLS (đóng gói Skill Manifest v0.1 thành skill dùng được cho các LLM; kế tiếp W21-20261215-SKILL-MANIFEST-V01).
- Người thực hiện: Vibe (AI agent), thi công theo chỉ thị Vinh ("tiếp tục xây dựng cho thành kỹ năng của room để các LLM sử dụng"); vai trò CODER/RESEARCH tạm thời.
- Thời gian: 2026-12-15T09:25+07:00 (UTC+07).
- READ: SKILL_MANIFEST_V0.1.schema.json, spec, example, validator, biên bản W21-20261025 (quy ước package roomhop-skills: SKILL.md + references + agents/openai.yaml).
- DECIDE: đóng gói theo cấu trúc skill portable đa LLM: SKILL.md (frontmatter name/description, đúng format Agent Skills) là entry point; skill-manifest.json conform v0.1; agents/openai.yaml adapter cho OpenAI Agents SDK; targets: claude-code, codex, gemini-cli, openai-agents, room-hop-runtime. Đặt tại AI-SKILLS/05_BUILD/skills/work-record-filing/ (05_BUILD là mapping/coordination, không đè 03_ARCHITECTURE).
- BUILD:
  - `AI-SKILLS/05_BUILD/skills/work-record-filing/SKILL.md`
  - `AI-SKILLS/05_BUILD/skills/work-record-filing/skill-manifest.json`
  - `AI-SKILLS/05_BUILD/skills/work-record-filing/references/journal-entry-template.md`
  - `AI-SKILLS/05_BUILD/skills/work-record-filing/agents/openai.yaml`
  - `AI-SKILLS/05_TEST/test_work_record_filing_skill.py` (9 integrity tests)
  - Append DOCUMENT_REGISTER.
- VERIFY (RUN trong sandbox Python 3.12, jsonschema 4.26):
  - `python -m unittest -v test_work_record_filing_skill.py` → 9/9 OK, exit 0 (manifest validates; frontmatter khớp manifest; đủ sections; tool refs xuất hiện trong SKILL.md; authority = false).
  - `python validate_skill_manifest_v01.py ../05_BUILD/skills/work-record-filing/skill-manifest.json` → PASS, exit 0.
  - Regression: test_skill_manifest_v01 (15) và test_lifecycle_evidence_v02 (13) → OK.
  - Independent QE (An/Ka/Qw) chưa review; không claim acceptance.
- Boundaries: không nạp skill vào runtime thật, không deploy openai.yaml, không ghi registry, không sửa lifecycle contracts, không cross-Work write. SKILL.md cấp quyền: không — skill chỉ mô tả phương pháp.
- Status: DONE cho package + integrity tests RUN trong sandbox; runtime load/deploy NOT RUN; independent QE PENDING; acceptance/release NOT CLAIMED.
- Next: binding tool://sandbox_read và tool://sandbox_append vào runtime ROOM-HOP thật; loader contract cho runtime; QE review SKILL.md và manifest; thêm adapter cho Gemini/Codex nếu cần.


## W21-20261215-SKILL-RUNTIME-V01
- Work: 21 — AI-SKILLS (runtime cho skill package; kế tiếp W21-20261215-SKILL-PACKAGE-WORK-RECORD-FILING).
- Người thực hiện: Vibe (AI agent), thi công theo chỉ thị Vinh ("Runtime"); vai trò CODER tạm thời.
- Thời gian: 2026-12-15T09:35+07:00 (UTC+07).
- READ: room_hop_mcp (core_http_main, adapter), execution_host (host, models), skill package work-record-filing, lifecycle contracts v0.2 schema, verify_lifecycle_evidence_v02 (quy tắc path escape).
- DECIDE: runtime đặt trong Work 21 (05_BUILD/runtime), stdlib-only, không sửa room_hop_mcp/execution_host; binding tool tường minh theo manifest permissions; executor thực thi đúng procedure 3 bước với read-back byte-for-byte; sinh rollout record draft đúng shape contracts v0.2.
- BUILD:
  - `AI-SKILLS/05_BUILD/runtime/skill_runtime_v01.py` (loader, bind_file_tools, format_journal_entry, execute_work_record_filing, draft_rollout_record).
  - `AI-SKILLS/05_BUILD/runtime/SKILL_RUNTIME_V0.1.md` (hợp đồng loader/runtime + biên giới tích hợp MCP).
  - `AI-SKILLS/05_TEST/test_skill_runtime_v01.py` (20 tests).
  - Append DOCUMENT_REGISTER.
- VERIFY (RUN trong sandbox Python 3.12):
  - `python -m unittest -v test_skill_runtime_v01.py` → 20/20 OK, exit 0.
  - Phủ: load package (valid/invalid/frontmatter mismatch), binding (read/write, absolute path, traversal, missing file, read-only scope), format entry, executor (DONE + read-back, BLOCKED khi thiếu journal, MISMATCH khi tamper, PASS không evidence bị chặn, skill lạ bị chặn), rollout record shape v0.2.
  - Regression: test_skill_manifest_v01 (15) + test_work_record_filing_skill (9) + test_lifecycle_evidence_v02 (13) → OK.
- Boundaries: KHÔNG sửa room_hop_mcp/, execution_host/, core/; KHÔNG wire MCP 8030 thật; KHÔNG ghi registry; KHÔNG promote/rollback; rollout record chỉ là draft, chưa submit qua validator persists.
- Status: DONE cho runtime offline + 20 tests RUN PASS trong sandbox; live MCP wiring NOT RUN (cần ủy quyền riêng vì chạm core); independent QE PENDING; acceptance/release NOT CLAIMED.
- Next: ủy quyền và thực hiện wiring `bind_file_tools` semantics vào MCP sandbox adapter (8030) hoặc execution_host; QE review runtime; submit rollout record draft qua validate_lifecycle_contracts_v02 khi có persistence.


## W21-20261215-CONTRACT-05-RUNTIME-CONCURRENCY
- Work: 21 — AI-SKILLS (WP-21-CONTRACT-05; thực hiện quyết định Vinh trong Biên bản `W21-20261215-DECISION-RUNTIME-PHASES`).
- Người thực hiện: Vibe (AI agent), thi công theo chỉ thị Vinh; vai trò CODER tạm thời.
- Thời gian: 2026-12-15T09:50+07:00 (UTC+07).
- READ: quyết định Vinh (3 giai đoạn), skill_runtime_v01.py, SKILL_RUNTIME_V0.1.md, lifecycle contracts v0.2.
- DECIDE: bổ sung File Lock, atomic append, idempotency key, entry identity/digest, verify_journal; executor nhận `root` tường minh và dùng `resolve_scoped_path` dùng chung với binding; giữ nguyên ranh giới không wiring.
- BUILD:
  - `skill_runtime_v01.py`: JournalFileLock (O_CREAT|O_EXCL, stale reclaim, timeout→LOCKED); atomic append (temp + fsync + os.replace, crash-safe); idempotency theo run_id (retry → skip, không ghi trùng); entry có Run ID/Agent ID/Entry Time/Entry Digest (SHA-256); verify_journal (digest từng entry + run_id duy nhất) chạy sau MỌI lần ghi; lỗi ghi → MISMATCH/LOCKED/FAILED, không bao giờ DONE khi chưa verify.
  - `test_skill_runtime_v01.py`: mở rộng 20 → 33 tests, phủ đủ 6 tiêu chí Giai đoạn 2 (một agent; 8 thread đồng thời; crash giữa lúc ghi; traversal + symlink; retry/ghi trùng; journal sau mỗi lần ghi).
  - `WP-21-CONTRACT-05_RUNTIME_CONCURRENCY_V0.1.md`; log bằng chứng `06_EVIDENCE/WP-21-CONTRACT-05_RUNTIME_TESTS_LOG_20261215.md`; cập nhật SKILL_RUNTIME_V0.1.md, DOCUMENT_REGISTER, BIEN_BAN (quyết định Vinh).
- VERIFY (RUN trong sandbox Python 3.12):
  - `python3 -m unittest -v test_skill_runtime_v01.py test_work_record_filing_skill.py test_skill_manifest_v01.py test_lifecycle_evidence_v02.py` → **70/70 OK, exit 0**; log đầy đủ lưu tại 06_EVIDENCE (bằng chứng chạy thật theo yêu cầu Giai đoạn 2).
  - Không dùng kết quả 20/20 cũ làm bằng chứng cho cơ chế mới — mỗi cơ chế có test riêng trong log.
- Boundaries: KHÔNG sửa room_hop_mcp/, execution_host/, core/; KHÔNG thêm MCP tool dùng chung; KHÔNG restart Core; KHÔNG wiring (Giai đoạn 3 NOT AUTHORIZED, cần Biên bản riêng với Ka/Qw/Xu/Work 70).
- Status: DONE cho Giai đoạn 1 + Giai đoạn 2 (đủ tiêu chí, có log chạy thật); Giai đoạn 3 BLOCKED by decision (chờ Biên bản wiring riêng); independent QE PENDING; acceptance/release NOT CLAIMED.
- Next: Ka review bảo mật cơ chế lock/atomic/idempotency; Qw chạy lại log độc lập; lập Biên bản wiring riêng khi Vinh phê duyệt Giai đoạn 3.


## W21-20261215-REVIEW-GATE-HANDOFF
- Work: 21 — AI-SKILLS (thực hiện quyết định Vinh trong Biên bản `W21-20261215-DECISION-REVIEW-GATE`).
- Người thực hiện: Vibe (AI agent); vai trò CODER tạm thời, hỗ trợ Xu chuẩn bị review.
- Thời gian: 2026-12-15T10:05+07:00 (UTC+07).
- READ: quyết định review-gate của Vinh; trạng thái PR #121 (OPEN, DRAFT, MERGEABLE, 4 commits, không có CI check trên nhánh).
- DECIDE: giữ PR #121 DRAFT (không đổi trạng thái); chuẩn bị hồ sơ bàn giao review thay vì tự chứng nhận.
- BUILD:
  - `AI-SKILLS/05_TEST/REVIEW_HANDOFF_WP-21-CONTRACT-05.md`: checklist Ka K1–K8 (lock, atomic, containment, symlink, idempotency, digest, authority, scope) — toàn bộ NOT VERIFIED; hướng dẫn tái lập Qw Q1–Q6 (kèm Q6 multi-process vượt ra ngoài thread test); bảng tổng hợp verdict của Xu; bản nháp biên bản wiring Giai đoạn 3 đánh dấu rõ CHƯA TRÌNH KÝ, không phải biên bản điều hành.
  - Append Biên bản: `W21-20261215-DECISION-REVIEW-GATE`.
- VERIFY: không chạy thêm test (không có thay đổi code); trạng thái review giữ nguyên NOT VERIFIED vì chỉ Ka/Qw mới được đóng.
- Boundaries: không chuyển PR sang Ready for review; không merge; không wiring; không ký bất kỳ mục review nào thay Ka/Qw.
- Status: DONE cho việc lập hồ sơ handoff; cổng kiểm chứng độc lập OPEN; PR #121 DRAFT; Giai đoạn 3 NOT AUTHORIZED.
- Next: Ka điền K1–K8; Qw chạy lại 70/70 trên checkout độc lập và điền Q1–Q6; Xu tổng hợp; đủ 4 điều kiện mới chuyển Ready for review.


## W21-20261215-CONTRACT-06-DISCOVERY-PERSISTENCE
- Work: 21 — AI-SKILLS (WP-21-CONTRACT-06; thực hiện ủy quyền build của Vinh trong Biên bản `W21-20261215-DECISION-DELEGATED-BUILD`).
- Người thực hiện: Vibe (AI agent), được Vinh ủy quyền tiếp tục xây trong khi Ka/Xu bận dự án khác.
- Thời gian: 2026-12-15T10:20+07:00 (UTC+07).
- READ: ủy quyền Vinh; SKILL_LIFECYCLE_DATA_CONTRACTS_V0.2.schema.json (rollout_record, common); skill_runtime_v01.py.
- DECIDE: xây discovery + persistence + contract bridge như một đơn vị riêng (module mới, không đụng runtime v0.1); bổ sung K9/Q7 vào checklist review đang mở thay vì tự đóng.
- BUILD:
  - `AI-SKILLS/05_BUILD/runtime/skill_discovery_persistence_v01.py` (discover_skills; save/load rollout record store append-only, path-safe record_id; validate_rollout_records qua schema v0.2 + duplicate record_id).
  - `AI-SKILLS/05_TEST/test_skill_discovery_persistence_v01.py` (10 tests, gồm E2E: execute → persist → validate = 0 lỗi).
  - `WP-21-CONTRACT-06_DISCOVERY_PERSISTENCE_V0.1.md`; log `06_EVIDENCE/WP-21-CONTRACT-06_DISCOVERY_PERSISTENCE_TESTS_LOG_20261215.md`; register.
- VERIFY (RUN trong sandbox Python 3.12, jsonschema 4.26):
  - `test_skill_discovery_persistence_v01.py` → 10/10 OK, exit 0.
  - Full suite 5 module → **80/80 OK, exit 0** (log đầy đủ tại 06_EVIDENCE).
  - E2E: execute_work_record_filing → save_rollout_record → validate_rollout_records → [] (record draft đạt contracts v0.2).
- Boundaries: chỉ work/21/**; không wiring; không registry; không MCP tool; review gate OPEN — K1–K8/Q1–Q6 giữ NOT VERIFIED, thêm K9/Q7 NOT VERIFIED.
- Status: DONE cho discovery + persistence + bridge (author-tested, có log); review độc lập PENDING (Ka/Qw); PR #121 DRAFT; Giai đoạn 3 NOT AUTHORIZED.
- Next: Ka/Qw review khi rảnh (K1–K9, Q1–Q7); portability adapters (Gemini/Codex) cho skill package; Skill ↔ Memory boundary research.


## W21-20261216-STATIC-HARDENING-IDENTITY-TOOLS
- Work: 21 — AI-SKILLS (PR #121; WP-21-CONTRACT-05/06).
- Người thực hiện: Xu (điều phối, static review và cập nhật hồ sơ).
- READ: PR #121, Manifest v0.1 schema/validator/example, offline Skill Loader/Runtime, Discovery/Persistence, test suites, dashboard và review handoff.
- FINDINGS:
  - Discovery trước đó chỉ có test xác nhận tập package hiện tại không trùng ID; code chưa phát hiện hai package hợp lệ cùng khai báo một `skill_id`.
  - Tool binding trước đó dựa vào `filesystem_scope`, chưa giới hạn tiếp theo các `tools[].ref` được khai báo.
- DECIDE:
  - Duplicate identity: fail-closed; loại toàn bộ package trong nhóm trùng `skill_id`, không chọn package thắng theo thứ tự thư mục.
  - Least privilege: chỉ bind `tool://sandbox_read` / `tool://sandbox_append` khi ref được khai báo và filesystem scope cho phép.
- BUILD:
  - `skill_discovery_persistence_v01.py`: bổ sung grouping và `duplicate_skill_id` cho mọi package xung đột.
  - `test_skill_discovery_persistence_v01.py`: thêm test hai package hợp lệ trùng ID; cả hai đều bị loại.
  - `skill_runtime_v01.py`: bind file tool theo cả khai báo ref và permission scope.
  - `test_skill_runtime_v01.py`: thêm test undeclared append không được bind.
  - Cập nhật WP-21-CONTRACT-06, SKILL_RUNTIME_V0.1.md, review handoff, Dashboard và PR comment #7759073627.
- VERIFY:
  - Read-after-write GitHub xác nhận các file nguồn/test/hồ sơ đã tồn tại trên branch.
  - PR head tại thời điểm handoff: `c3cb242c9472b9d0088ae22f6da5811fb47ce693`; compare `main...branch`: 30 ahead / 0 behind; 26 changed files, tất cả dưới `work/21/`.
  - Không có Python execution trên head mới. Các test mới AUTHORED / NOT RUN; log 70/80 cũ không chứng minh các thay đổi này. Ka/Qw review vẫn NOT VERIFIED.
- BOUNDARIES: PR giữ DRAFT; không merge, không wiring MCP, không Registry/lifecycle promotion, không sửa Core/Work 70.
- STATUS: DONE cho static review, hardening source/test và cập nhật hồ sơ; runtime test/review/acceptance NOT VERIFIED. GitHub hiện báo `mergeable=false` tại lần đọc cuối, dù compare báo 0 behind; chưa kết luận nguyên nhân.
- NEXT: Qw chạy toàn bộ test suite trên current head, bao gồm hai regression test mới và kiểm tra multi-process; Ka review least-privilege binding, duplicate identity policy, lock/path safety. Sau đó Xu tổng hợp gate, không tự chuyển PR sang Ready.

## W21-20261216-MANIFEST-VALIDATOR-FAIL-CLOSED
- Work: 21 — AI-SKILLS (WP-21-SKILL-05; PR #121).
- Người thực hiện: Xu — static review, hardening và hồ sơ.
- READ: Manifest schema v0.1, validator, test suite, Skill Runtime loader, spec, Dashboard và review handoff.
- FINDINGS:
  - Validator semantic pass giả định tools, procedure, uses, verification.checks luôn có kiểu đúng; malformed nested types có thể gây exception thay vì trả validation errors.
  - Khi thiếu jsonschema, validator dùng structural mirror chưa đầy đủ nhưng có thể trả danh sách lỗi rỗng; điều này có thể bị hiểu nhầm là full Draft 2020-12 PASS.
- DECIDE:
  - Harden semantic validator để malformed nested types không làm crash.
  - Full schema validation phải fail-closed khi thiếu jsonschema; structural mirror chỉ dùng diagnostic, không được coi là tương đương schema engine.
- BUILD:
  - validate_skill_manifest_v01.py: guard list/object shapes; bỏ bool khỏi step integer sequence; portability fallback tránh set() trên unhashable values; thiếu Draft202012Validator trả dependency_missing:jsonschema.
  - test_skill_manifest_v01.py: thêm malformed nested type regression và missing-dependency fail-closed test.
  - Cập nhật Manifest spec, WP-21-SKILL-05, runtime doc, requirements-validation, review handoff (K10/Q8), Dashboard.
- VERIFY:
  - GitHub read-after-write xác nhận 6 file cập nhật; Dashboard JSON parse được.
  - Test file hiện có 17 test methods (đếm tĩnh từ source), chưa thực thi trên current head.
  - PR head: a466866fa29f95f9595b040aec6a9a3f3d591e25; PR #121 OPEN/DRAFT/MERGEABLE; 41 commits ahead / 0 behind main; 27 changed files.
  - Không có Python test run trên head này; mọi regression mới AUTHORED / NOT RUN. Log cũ không xác minh các sửa đổi hiện tại.
- BOUNDARIES: chỉ work/21/**; không merge, không Ready-for-review, không wiring, không Registry, không Work 70/Core changes.
- STATUS: DONE cho static hardening và hồ sơ; runtime verification/Ka security review/Qw independent QE NOT VERIFIED.
- NEXT: Qw cài requirements-validation.txt, chạy toàn bộ test suite current head và multi-process contention; Ka review lock, path handling, tool binding và validator fail-closed.


## W21-20261216-STATIC-REVIEW-TOCTOU-WRITER-LOCK
- Work: 21 — AI-SKILLS (PR #121; WP-21-CONTRACT-05/06).
- Người thực hiện: Xu — static review và cập nhật hồ sơ.
- READ: current PR head b1539fdb; runtime, discovery/persistence, manifest validator, tests, review handoff, dashboard và runtime doc.
- FINDINGS:
  - K11: path containment check/use race — resolve/check pathname rồi mới is_file/read_text/open/os.replace; static symlink tests không chứng minh chống symlink swap race nếu evidence root có actor không tin cậy có quyền ghi.
  - K12: execute_work_record_filing yêu cầu sandbox_append binding tồn tại nhưng thực tế ghi journal bằng temp file + os.replace; readback mới dùng bound sandbox_read. Provider append không phải write path thực tế.
  - K13: lock mkdir thành công nhưng tạo/ghi owner thất bại có thể để lại lock directory thiếu/partial owner; fail-closed nhưng cần test và hướng dẫn recovery cụ thể.
- DECIDE: không tự tuyên bố các finding đã khắc phục; ghi nhận thành mục review mới, yêu cầu Ka quyết định threat model/mitigation và Qw kiểm tra thực thi.
- BUILD: cập nhật REVIEW_HANDOFF_WP-21-CONTRACT-05.md với K11–K13; đăng PR comment #7759167382 mô tả findings và evidence boundary.
- VERIFY: read-after-write cần xác nhận commit và comment; chưa chạy Python; không có workflow run trên current head; chưa có formal reviews/threads.
- BOUNDARIES: chỉ work/21/**; PR giữ DRAFT; không Ready, merge, MCP wiring, Registry promotion, Work 70/Core changes.
- STATUS: DONE cho static review và handoff; K11–K13 NOT VERIFIED; current-head tests/Qw multi-process/Ka review NOT VERIFIED.
- NEXT: xử lý contract mismatch K12; bổ sung K13 test/recovery; Ka chốt K11 threat model và biện pháp; Qw chạy full suite trên đúng head và OS-process contention.


## W21-20261216-K12-BOUND-APPEND-CAPABILITY
- Work: 21 — AI-SKILLS (WP-21-CONTRACT-05; PR #121).
- Người thực hiện: Xu / AI-01.
- READ: executor, bind_file_tools, manifest, SKILL.md, runtime documentation and runtime tests at current PR branch.
- FINDING: executor previously checked that `tool://sandbox_append` was bound but performed the physical journal write itself, bypassing the declared capability.
- DECIDE: the declared bound append capability is the single physical writer. Executor retains lock, duplicate detection and read-after-write verification responsibilities. The local adapter must preserve atomic append semantics.
- BUILD:
  - `skill_runtime_v01.py`: bound `sandbox_append` now performs same-directory temp write + fsync + atomic replace; executor invokes callback with only the appended suffix.
  - Added regression tests for callback invocation and preservation of existing bytes / suffix byte count.
  - Updated manifest purpose, portable Skill procedure and runtime capability documentation.
  - Updated review handoff K3/K12/Q9.
- VERIFY: GitHub update acknowledgements returned for source/test/docs; independent read-after-write and execution still pending. No Python tests executed in this session. Current-head test status NOT VERIFIED.
- BOUNDARIES: only `work/21/**`; no MCP wiring, Registry promotion, merge, Work 70/Core changes. PR remains DRAFT.
- STATUS: DONE for source and documentation authoring; K12/K3/Q9 NOT VERIFIED pending Qw and Ka.
- NEXT: Qw executes full suite on exact head including new callback tests and multi-process contention; Ka reviews atomic writer semantics, path trust model and lock recovery.


## W21-20261216-K13-OWNERLESS-LOCK-RECOVERY
- Work: 21 — AI-SKILLS (WP-21-CONTRACT-05; PR #121).
- READ: `JournalFileLock.__enter__`, runtime lock recovery documentation and current runtime test suite.
- FINDING: lock directory can be created before owner-file creation fails; current fail-closed behavior leaves an owner-less or partial lock directory.
- DECIDE: preserve fail-closed behavior; do not auto-delete or reclaim by age. Recovery must preserve exact directory state (including absent/partial owner), establish no writer can resume, remove only the exact lock directory and verify journal integrity.
- BUILD: added regression test `test_lock_owner_initialization_failure_retains_ownerless_lock`; updated runtime recovery documentation; added K13/Q10 to independent review handoff.
- VERIFY: GitHub write acknowledgements received; read-after-write and test execution pending. No Python test executed in this session.
- BOUNDARIES: only `work/21/**`; no MCP wiring, merge, Registry promotion, Work 70/Core changes.
- STATUS: DONE for test/document authoring; K13/Q10 NOT VERIFIED.
- NEXT: Qw runs the current-head suite and Q10; Ka reviews the manual recovery threat model.


## W21-20261216-K11-FILESYSTEM-TRUST-MODEL
- Work: 21 — AI-SKILLS (WP-21-CONTRACT-05/06; PR #121).
- FINDING: path containment resolves and checks paths but later opens/reads/replaces by pathname; a concurrent untrusted actor may swap a component for a symlink/reparse point between check and use.
- DECIDE: do not claim race-proof path containment. Until handle-relative/no-follow operations are implemented, restrict the offline adapter to operator-controlled roots and parents not writable/replaceable by untrusted concurrent actors. Shared multi-user or hostile-writable directories are BLOCKED.
- BUILD: documented trust model and explicit limitation in `SKILL_RUNTIME_V0.1.md`; added K11 to Ka handoff checklist.
- VERIFY: documentation write acknowledgement received; read-after-write pending. This is a declared assumption, not a code-enforced control or security PASS.
- STATUS: DONE for threat-model documentation; K11/K4 NOT VERIFIED pending Ka decision.
- NEXT: Ka confirms whether restricted trust model is acceptable; if not, design OS-specific handle-relative/no-follow path operations before use in any hostile-writable environment.


### K13 test extension — partial owner metadata
- Added `test_lock_owner_partial_write_failure_preserves_partial_metadata`: simulates owner-file creation followed by a partial write and OSError; expects `LOCKED`, retained lock directory and preserved partial owner content.
- This supplements the owner-file creation failure test. Both tests are AUTHORED / NOT EXECUTED on current head.


## W21-20261216-K14-EVIDENCE-CONTRACT-GAP
- Work: 21 — AI-SKILLS (PR #121; WP-21-SKILL-05 / WP-21-CONTRACT-05).
- Người thực hiện: Xu / AI-01 — static review.
- READ: current PR head abc73d3651b1c8135f182811e1ecea3e6bd2df9d; work-record-filing manifest, skill_runtime_v01.py, tests, review handoff và Dashboard.
- FINDING:
  - Manifest khai báo verification check `evidence-present` và precondition rằng entry có concrete evidence references.
  - Executor chỉ bắt `verify` không rỗng khi entry status là PASS; status DONE vẫn được chấp nhận khi không có evidence/verify.
  - Executor không validate evidence-reference field; `evidence://journal-readback` là marker chung, chỉ chứng minh journal được đọc lại, không chứng minh evidence của công việc tồn tại.
  - Runtime outcome DONE là kết quả ghi journal + exact read-back + integrity check, không phải bằng chứng underlying Work task DONE/PASS.
- DECIDE: ghi nhận K14/Q11; yêu cầu hoặc thu hẹp manifest/spec wording về journal-record completeness/read-back, hoặc định nghĩa và enforce evidence-ref input contract cùng giới hạn kiểm chứng offline. Bổ sung regression tests cho evidence rỗng theo từng task status.
- BUILD: đăng PR comment #7759290492; cập nhật review handoff và Dashboard blocker B-21-07.
- VERIFY: read-after-write GitHub update; không chạy Python; K14/Q11 NOT VERIFIED.
- BOUNDARIES: chỉ work/21/**; PR vẫn DRAFT; không Ready, merge, wiring, Registry promotion, Work 70/Core changes.
- STATUS: DONE cho static finding và cập nhật hồ sơ; implementation/test/security review NOT VERIFIED.
- NEXT: xử lý contract K14; Qw chạy full current-head suite + Q11; Ka review ranh giới evidence/status.


## W21-20261216-K14-EVIDENCE-REFERENCE-ENFORCEMENT
- Work: 21 — AI-SKILLS (PR #121; WP-21-SKILL-05 / WP-21-CONTRACT-05).
- READ: K14 finding; current runtime, bundled manifest, portable Skill instructions, runtime test suite and Dashboard.
- DECIDE:
  - For task status DONE/PASS, require a non-empty evidence_refs list containing only non-empty strings; PASS also requires a non-empty verification summary.
  - Distinguish runtime persistence status from task status: ExecutionOutcome.status is runtime result; ExecutionOutcome.task_status is caller-declared task status.
  - Rename manifest check evidence-present → evidence-refs-declared. Do not claim offline runtime authenticates or dereferences evidence.
- BUILD:
  - skill_runtime_v01.py: validate refs, serialize Evidence Refs into journal, return task_status separately, preserve task refs alongside runtime read-back marker in successful rollout evidence.
  - test_skill_runtime_v01.py: tests for empty DONE/PASS refs, malformed refs, task/runtime status separation and journal serialization.
  - work-record-filing manifest + SKILL.md + SKILL_RUNTIME_V0.1.md updated to state limits.
  - REVIEW_HANDOFF and Dashboard blocker B-21-07 updated.
- VERIFY: GitHub write acknowledgements and read-back pending; no Python tests executed on current head. K14/Q11 NOT VERIFIED.
- BOUNDARIES: only work/21/**; PR remains DRAFT; no merge, wiring, Registry promotion, Work 70/Core changes.
- NEXT: Qw executes complete current-head suite and Q11; Ka reviews evidence declaration vs authenticity boundary.


## W21-20261216-K14-STRICT-VERIFY-TYPE-AND-REF-SERIALIZATION
- Runtime bổ sung kiểm tra verify phải là string; PASS yêu cầu string không rỗng. Giá trị kiểu list/object không còn bị ép thành chuỗi rồi chấp nhận.
- Evidence Refs được serialize thành JSON array trong journal để giữ ranh giới phần tử, tránh mơ hồ nếu ref chứa dấu phẩy.
- Bổ sung regression test cho PASS có verify không phải string.
- Status: AUTHORED / NOT EXECUTED; K14/Q11 NOT VERIFIED.


## W21-20261216-K15-JOURNAL-LINE-INJECTION
- FINDING: format_journal_entry từng chèn heading, identity và text field caller-controlled trực tiếp vào journal line-based; CR/LF có thể tạo heading/metadata giả, làm vỡ ranh giới block trước khi digest verifier kiểm tra.
- DECIDE: từ chối CR/LF ở heading, run_id, agent_id, entry_time, các text field và evidence_refs; bắt buộc work_id/run_id/agent_id là string không rỗng; evidence_refs giữ JSON array.
- BUILD: cập nhật skill_runtime_v01.py; thêm test multiline heading, multiline verify và multiline run_id; cập nhật runtime contract, handoff, Dashboard B-21-08.
- VERIFY: GitHub write acknowledgement/read-after-write pending; chưa chạy Python test. K15/Q12 NOT VERIFIED.
- BOUNDARIES: chỉ work/21/**; PR DRAFT; không merge/wiring/Registry/Work70/Core.


## W21-20261216-K16-BOUND-READER-CAPABILITY
- FINDING: executor yêu cầu tool://sandbox_read nhưng baseline read vẫn gọi target.read_text() trực tiếp; chỉ read-back mới qua callback. Đây là contract bypass.
- DECIDE: tool://sandbox_read là đường đọc duy nhất của executor cho baseline và read-back.
- BUILD: adapter map OSError thành journal_read_failed; baseline read fail trả BLOCKED không ghi; read-back fail trả MISMATCH, không DONE. Thêm 3 regression tests.
- VERIFY: source/test/docs update authored; chưa chạy Python trên current head. K16/Q13 NOT VERIFIED.
- BOUNDARIES: chỉ work/21/**; PR DRAFT; không merge, wiring, Registry, Work70/Core.


## W21-20261216-K17-PERSISTED-RECORD-IDENTITY-BINDING
- FINDING: load_rollout_records đọc JSON từ file rec-*.json nhưng không đối chiếu filename với record_id bên trong; record có thể mang tên file khác identity.
- DECIDE: yêu cầu record_id hợp lệ theo RECORD_ID và filename phải đúng chính xác <record_id>.json; mismatch fail-closed.
- BUILD: cập nhật loader và thêm test filename mismatch + invalid embedded ID; cập nhật runtime contract, handoff, Dashboard B-21-10.
- VERIFY: GitHub write acknowledgement; chưa chạy Python current-head suite. K17/Q14 NOT VERIFIED.
- BOUNDARIES: chỉ work/21/**; PR DRAFT; không merge/wiring/Registry/Work70/Core.
