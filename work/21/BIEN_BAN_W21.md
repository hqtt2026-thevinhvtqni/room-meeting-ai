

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

### Biên bản bàn giao
Quyết định theo chỉ thị người dùng: đặt bản skill tại roomhop-skills/gpt-work-records, giữ bản nguồn Skills hiện có. Tiêu chí sao chép đủ tệp và nội dung khớp đã đạt. Không thay đổi registry hay kết luận trạng thái toàn Work 21. Hồ sơ liên quan: NHAT_KY_THI_CONG_W21.md và transcript.md cùng mã sự kiện.
[KÝ: VI | CODER]


## W21-20261030-EXTERNAL-SKILLS-JAMESROCHABRUN-HYBRID
- Work: 21 — AI-SKILLS.
- Người thực hiện / lập hồ sơ: Grok (qua MCP ROOM-HOP 8030).
- Thời gian: 2026-10-30.
- Nguồn yêu cầu: Người dùng yêu cầu “quy hoạch cái này vào work 21 qua mcp” (cái này = phân tích jamesrochabrun/skills 24 Skills + chiến lược chia sẻ Hybrid khi team có nhiều người không dùng Claude Code).
- Mức nguồn: ĐÃ XÁC MINH TRỰC TIẾP (web + README repo + list works + list/read files Work 21).
- Phạm vi: Ghi nhận research + đề xuất chiến lược Hybrid vào Work 21; không kích hoạt runtime.
- Kết quả:
  - Tạo file mới: `08_EXTERNAL_SKILLS_JAMESROCHABRUN_AND_TEAM_HYBRID.md`
  - Cập nhật `07_RESEARCH_BACKLOG.md` (thêm mục 16–18 + NOW).
- Trạng thái: DONE cho ghi nhận research & đề xuất. Implementation (chuyển đổi Skill / tạo docs/ai-workflows mẫu) NOT STARTED.
- Bằng chứng: File 08 đã create thành công; backlog đã write; list works xác nhận work_id=21 tồn tại với tên AI-SKILLS.
- Bước tiếp theo: Chờ quyết định ưu tiên (Claude-centric vs full hybrid) rồi triển khai mẫu docs/ai-workflows hoặc mapping Manifest.

### Biên bản bàn giao
Quyết định: Lưu toàn bộ phân tích và khuyến nghị Hybrid vào Work 21 dưới dạng research note chính thức. Không thay đổi registry runtime hay loader trong task này.
[KÝ: GROK | RESEARCH]


## W21-20261120-AI-TEMPLATES-PHAN-DONG-GIANG-RESEARCH-ONLY
- Work: 21 — AI-SKILLS (existing registered Work; no new Work ID created).
- Người lập/điều phối: Xu / AI-01.
- Thời điểm: 2026-11-20 (UTC+07).
- Nguồn yêu cầu: Vinh yêu cầu lập Work/chuyển nội dung AI Templates vào để nghiên cứu chỉ nghiên cứu.
- Đối soát danh mục: Sandbox registry hiện có Work ID 21 — AI-SKILLS, manifest_exists=true; Work 21 purpose đã bao gồm nghiên cứu, thiết kế và xây dựng reusable/portable/verifiable AI Skills cho ROOM-HOP. Vì vậy dùng Work 21 hiện hữu, không tạo Work trùng.
- Quyết định phạm vi: Chỉ nghiên cứu thư viện Phan Đông Giang AI Templates và nguồn aitmpl.com. Không cài đặt, không chạy mã, không kích hoạt MCP/plugin, không tích hợp runtime, không sửa Work khác và không đồng bộ GitHub trong tác vụ này.
- Ghi nhận nguồn: trang giới thiệu hiển thị 11 nhóm Skills, Agents, Commands, MCPs, Plugins, Hooks, Settings, Loops, Mods, Sandbox, Templates; trang tự mô tả thư viện Claude Code & ChatGPT Codex. Catalog item-level chưa được enumerate trong lượt này.
- Hồ sơ: tạo research note 09_AI_TEMPLATES_PHAN_DONG_GIANG_RESEARCH.md; cập nhật 07_RESEARCH_BACKLOG.md mục 19/NOW; cập nhật DOCUMENT_REGISTER.md.
- Trạng thái: DONE cho việc chuyển nội dung nghiên cứu vào Work 21 và ghi backlog/register; item-level research NOT STARTED; compatibility/security/license verification NOT RUN; installation/implementation NOT AUTHORIZED.
- Bằng chứng: trực tiếp đọc Sandbox list_works (71 Works; Work 21 hiện hữu), Work 21 file inventory, manifest, README, register, backlog, biên bản và nhật ký; đọc trực tiếp trang https://phandonggiang.com/ai-templates ngày 2026-11-20.
- Bước tiếp theo: enumerate catalog thật và kiểm tra nguồn/commit/license; bắt đầu Skills và Agents; ghi evidence theo từng candidate.


### Đính chính biên bản — 2026-11-20
- Cụm từ ngoài ngôn ngữ trong dòng “Vinh yêu cầu lập Work/chuyển nội dung AI Templates vào để nghiên cứu chỉ nghiên cứu” là lỗi đánh máy.
- Cách hiểu và nội dung chính xác: Vinh yêu cầu đưa nội dung AI Templates vào Work để nghiên cứu chỉ nghiên cứu → chỉ nghiên cứu, không triển khai. Ranh giới research-only trong toàn bộ hồ sơ vẫn giữ nguyên.


## W21-20261120-GITHUB-INITIAL-SYNC
- Work: 21 — AI-SKILLS.
- Thời gian: 2026-11-20 (UTC+07).
- Điều phối: Xu / AI-01.
- Chỉ thị: Vinh yêu cầu kiểm tra Work 21 trên GitHub; nếu chưa có thì tạo và đồng bộ.
- READ: Kiểm tra room-meeting-ai/main: không có work/21 root; exact fetch các đường dẫn dự kiến work/21/* trả 404. Đọc lại W21 Manifest và W112 Execution Journal events 007–015: trước đó Work 21 NOT SYNCED do chưa pin branch/path/commit.
- DECIDE: Dùng nhánh riêng work/21-ai-skills, không ghi trực tiếp main. Base main SHA 70ae3fb762bd4719facbf9448919aa2ab9516429. Mapping: Sandbox AI-SKILLS/ → work/21/AI-SKILLS/; root-level Work records → work/21/; research note → work/21/09_AI_TEMPLATES_PHAN_DONG_GIANG_RESEARCH.md.
- BUILD: Tạo branch từ main; cập nhật Manifest và Document Register để ghi mapping; cập nhật research note để phân biệt quyền đồng bộ hồ sơ với quyền cài đặt/triển khai; đồng bộ README, backlog, research note, Manifest, Register, Biên bản và Nhật ký.
- Boundary: Chỉ đồng bộ hồ sơ nghiên cứu/governance. Không cài đặt, không chạy mã, không tích hợp runtime, không sửa main, không merge PR.
- Status: branch created; file writes/readback and PR creation pending.


### GitHub synchronization result — 2026-11-20
- Repository: hqtt2026-thevinhvtqni/room-meeting-ai.
- Branch: `work/21-ai-skills`, created from `main` @ `70ae3fb762bd4719facbf9448919aa2ab9516429`.
- Mapping: Sandbox root-level Work records → `work/21/`; Sandbox `AI-SKILLS/` → `work/21/AI-SKILLS/`.
- Files synchronized and exact-readback compared: 7/7 — README.md, 07_RESEARCH_BACKLOG.md, 09_AI_TEMPLATES_PHAN_DONG_GIANG_RESEARCH.md, AI-SKILLS/00_ROOT/WORK_MANIFEST.md, AI-SKILLS/00_ROOT/DOCUMENT_REGISTER.md, BIEN_BAN_W21.md, NHAT_KY_THI_CONG_W21.md.
- Result: PASS for seven exact GitHub branch file readbacks only. This is partial Work-record sync, not complete Work 21 tree parity, not main merge, not Work acceptance/release.
- PR: pending creation after final journal/register update.


### Pull request handoff — 2026-11-20
- Draft PR #62 created: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/pull/62
- Head: `work/21-ai-skills`; base: `main`; state OPEN / DRAFT / UNMERGED.
- GitHub PR snapshot: 7 changed files, 495 additions, 0 deletions, 10 commits at creation time.
- No merge performed. PR mergeable=false at creation snapshot; review/merge readiness not inferred.
- Synchronization result remains PARTIAL: 7 scoped records exact-readback verified; remaining Work 21 tree not yet reconciled.


### Merge and main readback closeout — 2026-11-20
- PR #62 successfully merged to `main` by explicit owner instruction; merge commit `2095c1181daaee49dc58390fc2ca7a6576336155`.
- Fetched all 7 scoped paths from `main`; all exist. Main HEAD observed at merge commit above.
- Paths: `work/21/README.md`, `work/21/07_RESEARCH_BACKLOG.md`, `work/21/09_AI_TEMPLATES_PHAN_DONG_GIANG_RESEARCH.md`, `work/21/AI-SKILLS/00_ROOT/WORK_MANIFEST.md`, `work/21/AI-SKILLS/00_ROOT/DOCUMENT_REGISTER.md`, `work/21/BIEN_BAN_W21.md`, `work/21/NHAT_KY_THI_CONG_W21.md`.
- Result: PASS for presence/readability of 7 scoped files on main. Full Work 21 tree parity remains NOT VERIFIED; no claim that all Work 21 artifacts have been synchronized.
- Research-only boundary remains: no install, execution, integration or implementation.


## W21-20261122-GOOGLE-AGENT-SKILLS-WORK-COMPATIBILITY-SCREEN
- Work: 21 — AI-SKILLS.
- Coordinator: Xu / AI-01.
- Source: https://github.com/google/skills (Google Agent Skills).
- Scope: inspect upstream repository overview and existing Sandbox Work inventory; map compatible Works and define intake/approval boundaries.
- Decision: use existing W21 as canonical skill mapping owner; W116 as source provenance/intake; no W119 created. Candidate consumers: W17, W22, W19, W102, W103, W23; conditional consumers: W05, W09, W10, W14, W32, W118, W30; W50/W70 governance references only.
- Boundary: screening only. No install, import, runtime/plugin/MCP activation, code/config change, cross-Work write, cloud/API call, GitHub write or merge.
- Result: compatibility mapping recorded in `10_GOOGLE_AGENT_SKILLS_COMPATIBILITY_REVIEW.md`. This is not skill-level compatibility approval or adoption authorization.
- Open items: pin upstream commit; enumerate P0 skills; inspect each skill file, license/notices, dependencies, host compatibility, permissions and prompt-injection risks; submit consumer-specific approval briefs.


## W21-20261215-SKILL-LEARNING-OPTIMIZATION-NORMALIZATION
- Work: 21 — AI-SKILLS.
- Coordinator: Xu / AI-01.
- Request: chuẩn hóa Work 21 và bổ sung năng lực mới dựa trên nghiên cứu SkillOpt, kết hợp nguyên tắc continuity đã thảo luận từ Planning with Files.
- READ: xác nhận Work 21 tồn tại trong Sandbox; inventory hiện có Skill Contract, Manifest Adapter, Registry, Router/Executor, test harness, evidence, Dashboard, Manifest và Document Register.
- ANALYZE: W21 đã có nền tảng Skill; không tạo hệ thống Skill song song. Tính năng mới thuộc lifecycle cải tiến Skill và quản lý continuity.
- DECIDE: bổ sung dưới dạng architecture extension; giữ nguyên các thành phần canonical hiện có. SkillOpt/PWF chỉ là nguồn tư tưởng chọn lọc, không thêm dependency.
- BUILD: tạo AI-SKILLS/03_ARCHITECTURE/SKILL_LEARNING_OPTIMIZATION_LIFECYCLE_V0.1.md; cập nhật backlog, manifest, document register, minutes và journal.
- VERIFY: chờ read-after-write từng file. Không chạy code, không thay đổi Router/Executor/Registry runtime, không kích hoạt plugin/MCP, không ghi sang Work khác hoặc GitHub.
- Status: DESIGN ARTIFACT CREATED (pending readback); implementation NOT AUTHORIZED; runtime NOT VERIFIED; Work NOT ACCEPTED / NOT RELEASED.
- Review: Ka / AI-02 architecture review PENDING; Qw / AI-05 independent QE PENDING.
- Next: exact readback; review schema/state transitions/security; sau đó mới quyết định có lập implementation WP hay không.


## W21-20261215-DECISION-RUNTIME-PHASES (Vinh — Product Owner)
- Quyết định: APPROVED WITHIN WORK 21 — Skill Runtime offline hoàn thiện trước; wiring vào ROOM-HOP Core CHƯA ĐƯỢC PHÉP TRIỂN KHAI.
- Giai đoạn 1 (Skill Runtime offline): append-only, root containment, read-after-write, File Lock độc quyền, atomic append, idempotency key chống ghi trùng, journal entry có run_id/agent_id/timestamp/digest, lỗi ghi trả MISMATCH/LOCKED/FAILED — không báo DONE.
- Giai đoạn 2 (Kiểm chứng độc lập): một Agent ghi; nhiều Agent ghi đồng thời; mất tiến trình giữa lúc ghi; path traversal và symlink; retry và ghi trùng; kiểm tra journal sau mỗi lần ghi. PASS chỉ khi có log chạy thật và bằng chứng đọc lại.
- Giai đoạn 3 (Wiring): phải có Biên bản riêng với Ka (bảo mật/quyền ghi), Qw (kiểm thử độc lập), Xu (điều phối, xác nhận bằng chứng), Work 70 (quyền thực thi). Không sửa room_hop_mcp/, execution_host/, không thêm MCP tool dùng chung, không restart Core trong phạm vi Work 21 hiện tại.
- Nguyên tắc kiến trúc bổ sung: Skill Runtime hoạt động độc lập không cần ROOM-HOP Core biết đến; khi chưa wiring, các Agent trong room không tự nhiên có thêm quyền hay công cụ — ranh giới an toàn bắt buộc.
- Ghi chú kỹ thuật của Vinh: read-back không thay thế File Lock; hai agent append đồng thời có thể chen lẫn và read-back có thể không xác định đúng chủ thể ghi — do đó File Lock + atomic append + idempotency là tiêu chí bắt buộc của WP-21-CONTRACT-05.
- Kết quả 20/20 trước đó của bind_file_tools không được dùng làm bằng chứng cho các cơ chế mới; mỗi cơ chế phải có log chạy thật riêng.


## W21-20261215-DECISION-REVIEW-GATE (Vinh — Product Owner)
- Quyết định: PR #121 GIỮ DRAFT — chưa Ready for review, chưa merge. Lý do: independent QE (Ka/Qw) vẫn PENDING; kết quả tự kiểm thử 70/70 không thay thế đánh giá độc lập.
- Phân công: Ka — Security review lock, atomic append, path containment, symlink; Qw — đối chiếu log 70/70, kiểm tra tính tái lập và tình huống lỗi; Xu — tổng hợp phát hiện, xử lý điểm chưa đạt, chuẩn bị review; Wiring ROOM-HOP — giữ NOT AUTHORIZED; Biên bản wiring — giữ bản nháp, chưa trình ký.
- Điều kiện chuyển Ready for review: (1) Ka không còn phát hiện lỗi bảo mật nghiêm trọng chưa xử lý; (2) Qw xác nhận độc lập kết quả và bằng chứng kiểm thử; (3) mọi phát hiện có trạng thái rõ PASS / FAIL / NOT VERIFIED; (4) không sửa phạm vi ngoài Work 21.
- Chốt: ưu tiên hoàn tất cổng kiểm chứng độc lập trước khi chuyển PR #121 sang Ready for review; Giai đoạn 3 (wiring) vẫn bị khóa đến khi có Biên bản riêng và thẩm quyền Work 70.


## W21-20261215-DECISION-DELEGATED-BUILD (Vinh — Product Owner)
- Quyết định: ỦY QUYỀN cho Vibe (AI agent) TIẾP TỤC XÂY trong phạm vi Work 21 trong khi Ka và Xu đang theo dự án khác, chưa view được.
- Ranh giới ủy quyền:
  - Chỉ xây trong Work 21 (work/21/**); không sửa room_hop_mcp/, execution_host/, core/; không thêm MCP tool dùng chung; không restart Core.
  - Wiring Giai đoạn 3 GIỮ NOT AUTHORIZED; biên bản wiring giữ bản nháp, chưa trình ký.
  - Cổng kiểm chứng độc lập GIỮ OPEN: các mục K1–K8 (Ka) và Q1–Q6 (Qw) trong REVIEW_HANDOFF_WP-21-CONTRACT-05.md vẫn NOT VERIFIED; ủy quyền xây không thay thế review.
  - Mỗi hạng mục xây mới phải có: code/test chạy thật + log bằng chứng trong 06_EVIDENCE + cập nhật register/nhật ký; không tự đóng trạng thái PASS của reviewer.
  - PR #121 giữ DRAFT cho đến khi đủ 4 điều kiện Ready-for-review đã chốt.
- Phạm vi tiếp theo được xây (theo backlog NOW và next-step của WP-21-CONTRACT-05): Skill Discovery v0.1, persistence cho rollout record drafts kèm bridge sang validator contracts v0.2, và các adapter portability cho skill package.
