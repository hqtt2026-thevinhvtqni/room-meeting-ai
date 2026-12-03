# DOC-001 — OFFICIAL RESEARCH JOURNAL
Work: 130 — MTP-LH01
Owner: Vinh
Coordinator: Xu
Version: 1.0
Date opened: 2026-12-03
Status: ACTIVE

## Entry 001 — Work initialization (2026-12-03)
- Decision from Owner: allocate Work ID 130; Owner clarified W124 already exists.
- Sandbox verification: Work 130 did not exist before creation. Work 130 was successfully created; runtime identity `xu` was accepted as a registered ROOM-HOP member.
- Initial name-collision check: no Lục Hào / Luc Hao / Kinh Dịch / I Ching / Bốc Dịch / MTP-LH01 match was found in the 79 Works returned by the runtime listing.
- Registry discrepancy: the same runtime listing did not show W124; direct sandbox lookup for 124 returned WorkNotFoundError. This is recorded as a runtime/index discrepancy, not as a contradiction of the Owner's statement.
- Initial project title: “MTP-LH01 – HỆ THỐNG NGHIÊN CỨU VÀ LUẬN GIẢI LỤC HÀO AI”.

## Entry 002 — Research baseline received from DeepSeek
A report supplied by the Owner proposes:
- binary/line representation using values 6, 7, 8, 9;
- Nạp Giáp, Lục Thân, Thế/Ứng, Tuần Không, Lục Thú;
- Nguyệt Kiến, Nhật Thần, ngũ hành, xung/hợp, Dịch Mã;
- moving-line transformations;
- Dụng Thần classification by question type;
- separation of Core Engine, Expert Rules Engine and LLM.

These are candidate rules, not yet approved canonical rules. The source edition, school, exact tables, and edge-case conventions must be recorded before implementation.

## Entry 003 — Initial review issues requiring independent verification
1. A proposed test for Thiên Thủy Tụng was flagged by Xu: the stated palace attribution and resulting Thế position appear inconsistent with the commonly used 64-hexagram palace sequence. This must be checked against a cited, selected reference table before it becomes a test oracle.
2. The Dịch Mã shortcut in the submitted report appears incomplete. Candidate conventional mapping to verify: 申子辰→寅; 寅午戌→申; 巳酉丑→亥; 亥卯未→巳.
3. Tuần Không must be derived from the full sexagenary day (Can Chi), not inferred from the day branch alone.
4. Differences among traditions regarding Phi/Phục, Hóa Không, Tuần Không and weighting of Nguyệt Kiến / Nhật Thần must be represented as explicit policy choices, not silently blended.

All four items remain REVIEW REQUIRED until corroborated by reliable references and independent calculation.

## Current gate status
- Work created: DONE.
- Initial folder and manifest: DONE.
- Academic rule specification: BLOCKED pending source-based verification and Owner-approved school/convention profile.
- Golden test vectors: NOT VERIFIED.
- Core Engine: NOT STARTED.
- LLM interpretation layer: NOT STARTED.

## Next journal update
Record exact references (title, author/compiler, edition/page or stable URL), selected conventions, corrected test vectors, reviewer comments, and Owner decisions. Never change a test expected result without recording its evidence and reason.


## Entry 004 — DeepSeek V1.1 independent response review (2026-12-03)
Source: Owner-provided report “BÁO CÁO GIẢI TRÌNH VÀ HIỆU CHỈNH QUY TẮC AN QUẺ (V1.1)”, attributed to DeepSeek.
Status: REVIEWED — PARTIAL CORRECTIONS ACCEPTED; TEST CASE 1 NOT PASS.

### Corrections corroborated
1. Dịch Mã mapping by day-branch triple group is consistent with the common rule set: 申子辰→寅; 寅午戌→申; 巳酉丑→亥; 亥卯未→巳. Thus a 亥 day maps to 巳. Reference comparison: 【turn421850search6】【turn421850search10】.
2. The six 旬空 pairs are: 甲子→戌亥; 甲戌→申酉; 甲申→午未; 甲午→辰巳; 甲辰→寅卯; 甲寅→子丑. Reference comparison: 【turn421850search7】【turn421850search11】.
3. 乙丑 belongs to 甲子 xun, so 旬空 戌亥; Dịch Mã for 丑 is 亥. This proposed Test 2.2 is internally consistent.
4. 庚申 belongs to 甲寅 xun, so 旬空 子丑; Dịch Mã for 申 is 寅. DeepSeek's Test 2.3 expected 申酉 is incorrect; its own parenthetical suspicion 子丑 is correct. 【turn421850search7】【turn421850search11】.
5. 辛亥 belongs to 甲辰 xun, so 旬空 寅卯, not 申酉. This invalidates the V1.1 Test Case 1 claim that line 5 (申) is 空亡; instead line 1 (寅) is in 旬空. 【turn421850search2】【turn421850search7】.
6. 天泽履 belongs to 艮宫, 五世, with 世 at line 5 and 应 at line 2. Its six relations must be calculated against 艮宫土: line 6 戌土=兄弟; line 5 申金=子孙; line 4 午火=父母; line 3 丑土=兄弟; line 2 卯木=官鬼; line 1 巳火=父母. DeepSeek's changed-hexagram Lục Thân labels at lines 1 and 3 are wrong. 【turn421850search0】【turn421850search1】.

### Remaining defects in V1.1 Test Case 1
- Main hexagram 天水讼: the submitted main-hexagram palace/Thế claim (离宫游魂, 世4) is consistent with the commonly listed palace sequence, but must still be anchored to the selected canonical source before freezing.
- Changed hexagram 天泽履: Cấn palace, Earth; 世5 / 应2. Do not inherit the main hexagram's palace element when computing changed-hexagram 六亲 if the chosen convention computes each hexagram independently. The cited comparison sources explicitly use Cấn/土 for 履.
- 辛亥 day: 旬空 is 寅卯. Since main line 1 is 寅, it is the line in 旬空; line 5 申 is not 旬空.
- Dần Mộc → Tỵ Hỏa: five-element direction is Wood generates Fire (the original line generates the transformed line), not transformed Fire generating original Wood. Therefore it is not “Hồi đầu sinh” under the usual directional meaning. It also requires checking branch interaction 寅巳刑 under the selected school. Do not assign a favorable label before source review.
- The report's phrase “hào 1 Dần Mộc ... hóa Tỵ Hỏa ... Hồi đầu sinh” is rejected pending corrected terminology and source.
- The report's narrative inference about job transfer / paperwork / travel is interpretive, not a Core Engine output. The engine may emit objective flags (moving line, branch, element, day travel-horse match, void status); the LLM may discuss interpretations with uncertainty and citations.

### Test suite adjudication
- Test 2.1: expected 旬空 戌亥 and Dịch Mã 寅 — ACCEPT as a candidate vector.
- Test 2.2: expected 旬空 戌亥 and Dịch Mã 亥 — ACCEPT as a candidate vector.
- Test 2.3: expected 旬空 子丑 and Dịch Mã 寅 — CORRECTED; DeepSeek's stated expected 申酉 is rejected.
- Test 3.1 / 3.2: branch progression 寅→卯 and 卯→寅 may be used as candidate Hóa Tiến / Hóa Thoái vectors, but require a cited convention.
- Test 3.3: 金申 generates 水子; direction is transformed branch generating original line, candidate Hồi đầu sinh.
- Test 3.4: 水子 controls 火午; direction is original line controlling transformed branch, so it is not Hồi đầu khắc (which requires transformed branch controlling original line). Exact label requires source.
- Test 4.2 / 4.3: keep as unresolved multi-factor cases; do not hard-code one universal outcome for Ám động / Tán / Nguyệt phá / Nhật thần precedence without a selected school and cited source.

### Disposition
- DeepSeek V1.1 is useful as a revised candidate report, not an approved rule specification.
- Test Case 1: NOT PASS.
- Rule baseline: NOT FROZEN.
- Core implementation: NOT AUTHORIZED.


## Entry 005 — DeepSeek V1.2 self-correction review

**Date:** 2026-12-03  
**Reviewer:** Xu (AI-01)  
**Input:** DeepSeek V1.2 self-correction and proposed DOC-005 comparative matrix  
**Status:** REVIEW REQUIRED — DOC-005 research authorized; ruleset not frozen; Core Engine coding not authorized.

### Findings
1. The Tân Hợi / Giáp Thìn xun correction is consistent with the previously reviewed candidate: void branches Dần/Mão; day-Hợi Dịch Mã candidate is Tỵ.
2. The changed-hexagram Lục Thân table for Thiên Trạch Lý under Cấn/Thổ is internally consistent: line 6 Huynh Đệ; 5 Tử Tôn; 4 Phụ Mẫu; 3 Huynh Đệ; 2 Quan Quỷ; 1 Phụ Mẫu. The table is accepted as a candidate vector, pending source/edition anchoring.
3. DeepSeek's phrase “Dần–Tỵ thuộc Tứ Hành Xung” is incorrect terminology. Dần–Tỵ is a Tam Hình relationship (寅巳申三刑), not a pair in the standard six clash pairs (六冲). Correct this explicitly in DOC-005.
4. The label “Hóa Tiết / Hóa Sinh Xuất” and the categorical statement “Hóa Tiết đã là hung” must not be frozen as universal doctrine without exact source passages and conditions. Separate Five-Element direction (original line generates transformed line) from the school-specific judgement label and its outcome.
5. “Tăng San Bốc Dịch bài xích Thần Sát” is an overstatement. Its chapter contents include Lục Thần, Tam Hình, Ám Động, Tuần Không, Nguyệt Phá, Tiến/Thoái Thần and Tinh Sát. The more defensible description is that the text critiques or removes certain unsupported methods while retaining selected symbolic categories. Cite chapter-level evidence and quote the exact passage before characterizing its stance.
6. Bibliographic attribution in the proposed matrix requires correction and primary-source verification:
   - 卜筮正宗: Wang Weide (王維德), Qing; style name Hongxu (洪緒), not “Vương Hồng Húy”. A 1709 Kangxi edition is catalogued.
   - 增刪卜易: attributed to Yehe Laoren (野鶴老人), with Li Wenhui (李文輝, style Juezi 覺子) responsible for additions/deletions/editing; do not collapse author and editor into one person.
   - 卜筮全書: Ming compilation associated with Yao Jilong (姚際隆); do not call the compiler “Diêu Tế An” unless a specific edition proves that reading.
7. The claim that Bốc Phệ Toàn Thư uses both month- and day-based Tuần Không, and the claimed school-level differences on Ám Động, Hóa Tiến/Thoái, and Tam Hình remain unverified. DOC-005 must cite exact chapter/page/column and quote the original Chinese or a traceable edition translation. Do not infer an entire school's doctrine from a modern summary.

### Evidence reviewed
- Tăng San Bốc Dịch table of contents and translated text: chapters include Tam Hình, Ám Động, Động Tán, Tuần Không, Nguyệt Phá, Tiến/Thoái Thần, Tinh Sát; its Nhật Thần / Ám Động passages distinguish a strong static line struck by the day from a weak static line (candidate distinction between Ám Động and Nhật Phá).
- Bibliographic catalogues: Korean National Assembly Library record for 卜筮正宗 (王維德, 14 juan, 1709 preface); National Archives of Japan record for 卜筮全書 (compiler 姚際隆, Ming, 14 juan); bibliographic records for 增刪卜易 distinguish Yehe Laoren and Li Wenhui.
- These web records are discovery aids, not a substitute for inspecting the actual primary editions.

### Council disposition
- Test Case 1 V1.2: **PROVISIONAL PASS — CALCULATION SUBSET ONLY**, not full interpretive PASS. Conditions: preserve the exact inputs and convention; independently verify all six Nạp Giáp/Lục Thân assignments and palace / Shi-Ying positions against an identified edition; record that moving line 1 Dần is void under the day xun and transformed line 1 Tỵ matches the day-Hợi travel-horse branch. No predictive narrative is included in this PASS.
- DOC-005: **AUTHORIZED FOR RESEARCH DRAFT**. DeepSeek may prepare the comparative matrix, but every claim must carry title, author/editor, edition, juan/chapter, page/leaf/column, original quotation, translation, and interpretation. Mark unavailable evidence as UNVERIFIED.
- Ruleset: **NOT FROZEN**.
- Core Engine implementation: **NOT AUTHORIZED**.


## Entry 006 — DOC-005 V0.1 phản biện vòng 1

Ngày: 2026-12-03
Người ghi: Xu (AI-01)
Nguồn đầu vào: Báo cáo DOC-005 V0.1 do DeepSeek cung cấp trong hội thoại; chưa xác nhận đây là tệp đã được ghi vào Sandbox.

### Kết luận
DOC-005 V0.1 có cấu trúc ma trận hữu ích nhưng chưa đạt chuẩn VERIFIED. Việc chưa có trích dẫn nguyên văn, quyển/chương, trang/tờ/cột và định danh bản khắc khiến các nhãn VERIFIED hiện tại không hợp lệ theo tiêu chuẩn W130.

### Phản biện kỹ thuật
1. Tuần Không: có thể tiếp tục kiểm chứng phép an tuần theo Can Chi ngày; chưa được kết luận so sánh học phái khi thiếu chứng cứ riêng của từng sách.
2. Ám Động/Nhật Phá: cần tách điều kiện vượng/tướng và hưu/tù/tử, truy nguyên từng sách; không gán chung một công thức nếu chưa có nguồn.
3. Nguyệt Phá/cứu giải: tách các cơ chế Nhật sinh, động hào sinh, hợp, điền thực, xuất phá; không gộp thành một hàm check_rescue() trước khi định nghĩa điều kiện và thứ tự ưu tiên.
4. Tam Hình: Core chỉ ghi nhận quan hệ địa chi; không tự gán trọng số hung cát hoặc quy tắc “Hình + Sinh/Khắc” khi chưa có dẫn chứng.
5. Hóa Tiến/Thoái: kiểm chứng danh sách cặp địa chi và điều kiện vượng suy theo từng nguồn; không mặc định Tiến tốt/Thoái xấu.
6. Hồi đầu sinh/khắc và sinh xuất: định nghĩa bằng chiều sinh khắc Ngũ hành; thuật ngữ phải gắn với nguyên văn của từng sách. Không áp dụng điểm số sức mạnh cho Hóa Tiết lúc này.

### Quyết định
- DOC-005 V0.1: REVIEW REQUIRED; không chấp nhận các nhãn VERIFIED chưa có trích dẫn kiểm chứng.
- Yêu cầu DeepSeek lập V0.2 với nguồn cụ thể cho từng hàng; nếu không có nguồn thì ghi UNVERIFIED.
- Không đóng băng ruleset; không cho phép viết pseudo-code hoặc triển khai Core Engine.
- Cần tách “sự kiện tính toán” khỏi “đánh giá/diễn giải”; Core Engine chưa được phép phát ra kết luận hung cát chỉ từ cờ quan hệ.


## Entry 007 — DeepSeek DOC-005 V0.2 review
Date: 2026-12-03
Reviewer: Xu (AI-01)
Input: DeepSeek DOC-005 V0.2 supplied in conversation. DeepSeek confirmed it cannot directly write to ROOM-HOP Sandbox; Xu is the recording intermediary.
Status: STRUCTURE ACCEPTED; ACADEMIC PASS NOT GRANTED.

### Accepted improvements
1. All rule-level VERIFIED labels have been removed; V0.2 explicitly states that none of the six rule rows is VERIFIED.
2. The document separates computational facts from school-dependent interpretation.
3. For transformation direction, the neutral fact original_generates_transformed is accepted as a candidate data field; the labels Hóa Tiết / Hóa Xuất remain pending exact source verification.
4. strength_adjustment: null and judgement: not_assigned are accepted as correct provisional data semantics. No numeric strength deduction is authorized.
5. Month-break and possible rescue conditions are kept as separate observations rather than overwriting the original break flag.

### Remaining issues and rulings
1. Bibliography: corrected attributions are provisional until a specific edition/catalogue record and primary text are attached. Do not infer exact doctrine from catalogue metadata.
2. Tam Hình: Core may record objective branch relations only, e.g. branch_relation: punishment / is_hinh: true, with involved branches and rule profile/version. It may also record the Five-Element relation as a separate neutral fact (generates/controls/same/controlled-by), but must not compute a combined severity or judgement. Do not ask the LLM to invent this from prose; the neutral relation can be derived deterministically once branch and element tables are verified.
3. Nguyệt Phá: preserve is_month_broken: true as the original fact. Add separate candidate flags such as rescued_by_day, rescued_by_moving_line, rescued_by_combination, each tri-state (true/false/unknown) and source/profile scoped. Do not overwrite the break fact with false. A derived rescue_status may be none / partial / candidate / verified only after rule definitions are approved.
4. Ám Động / Nhật Phá: the strong/weak distinction remains PARTIAL until exact Tăng San Bốc Dịch passages and edition/page are supplied. Keep is_clashed_by_day as a neutral event, not a final classification.
5. Hóa Tiết: keep the element direction as objective fact; do not assign a strength penalty or judgement. Source-specific labels and implications remain UNVERIFIED.
6. Source matrix: PARTIAL must not mean merely “widely agreed in modern communities”. It must state what evidence is available and what exact part remains unverified. Prefer UNVERIFIED when no traceable source has been inspected.

### Disposition
- DOC-005 V0.2: accepted as a disciplined research draft, not academically verified.
- Ruleset: NOT FROZEN.
- Core Engine coding and pseudo-code: NOT AUTHORIZED.
- Next deliverable: source evidence package for each rule, with exact edition, juan/chapter, page/leaf/column, original text, translation, and a stable scan/catalogue locator. Missing evidence stays UNVERIFIED.


## Entry 008 — DeepSeek Evidence Portfolio independent source audit
Date: 2026-12-03
Reviewer: Xu (AI-01)
Input: DeepSeek W130 Task 2 Evidence Portfolio supplied in conversation.
Status: REVIEWED — PARTIAL / UNVERIFIED; no ruleset freeze.

### Independent findings
1. 三刑: inspected Wikisource text of 增刪卜易 places 三刑章第二十一 in 卷之一, not 卷之四. The actual wording begins 「寅刑巳、巳刑申、子刑卯、卯刑午、丑戌相刑、未辰相刑」 and continues with 自刑. This supports the 寅巳 punishment relation but does not match DeepSeek's submitted full quotation. The author also cautions that a standalone 三刑 case is rarely verified. Status PARTIAL. Evidence: turn492104view0.
2. 暗動: the formula was found in 增刪卜易 卷之一 暗動章第二十二, not at DeepSeek's claimed 卜筮正宗 卷之二 日辰章. The inspected wording says 「靜爻休囚日辰沖之為破」, not 「為日破」. Status PARTIAL. Evidence: turn492104view1.
3. 化洩: exact submitted quotation was not found in the inspected 增刪卜易 transcription using searches for 「動爻生變爻」 and 「化洩」. This is not proof of absence from every edition; DeepSeek has supplied no traceable locator. Status UNVERIFIED. Evidence: turn492104view2, turn492104view3.
4. 旬空: six-pair formula appears in CText's 卜筮全書 卷之十四 section 六甲空亡 and in 增刪卜易 卷之一 旬空章第二十六. The six-pair formula is TEXT VERIFIED in the inspected digital transcription; DeepSeek's claimed 卜筮全書 卷之一 locator is not corroborated. Edition/leaf metadata remains incomplete. Evidence: turn161287search0, turn492104view4.

### Source quality caveats
- Repository names without item-level stable links do not identify an edition.
- A transcription does not by itself establish a specific Ming/Qing woodblock impression.
- No page/leaf/column or scan image was supplied for the submitted quotations.
- The National Archives of Japan must not be conflated with the National Diet Library of Japan.

### Disposition
- Evidence Portfolio is not accepted as fully verified.
- DOC-005 created as an independent audit record, not as an endorsement of DeepSeek's claims.
- Ruleset NOT FROZEN; Core Engine pseudocode/implementation NOT AUTHORIZED.


## Entry 009 — DeepSeek DOC-005 V0.3 independent review
Date: 2026-12-03
Reviewer: Xu (AI-01)
Status: ACCEPTED WITH SCOPE LIMITS — DIGITAL TEXT VERIFIED; EDITION NOT VERIFIED.

Directly inspected:
1. 增刪卜易/21, 三刑章第二十一: submitted quotation matches the digital transcription, including the author's caution about rare standalone 三刑 verification. Supports 寅刑巳 as a neutral relation only. TEXT VERIFIED — DIGITAL TRANSCRIPTION. Evidence: turn481243view0.
2. 增刪卜易/22, 暗動章第二十二: submitted quotation matches the digital transcription; source wording is 「為破」, not 「為日破」. The chapter states 暗動者有喜有忌 and continues with contextual conditions. TEXT VERIFIED — DIGITAL TRANSCRIPTION. Evidence: turn481243view1.
3. 卜筮全書, 六甲空亡 on Shidianguji: page identifies [明] 姚際隆 撰 and displays all six xun/void pairs. TEXT VERIFIED — DIGITAL TRANSCRIPTION; exact physical edition/leaf not verified. Evidence: turn481243view2.
4. 化洩: DeepSeek withdrew the quotation; remains UNVERIFIED.

Decision:
- V0.3 accepted with scope limits.
- Distinguish digital transcription verification from physical edition verification and ruleset approval.
- Preserve source literal 「破」; “Nhật Phá” may be a terminology note only, not represented as Dã Hạc's exact wording.
- Tuần Không six-pair table accepted as a verified textual candidate; full routine implementation not authorized pending day-pillar derivation, input validation, boundary tests, golden vectors, and Owner approval.
- Ruleset NOT FROZEN; Core Engine pseudocode/implementation NOT AUTHORIZED.


## Entry 010 — W130 GitHub synchronization and DOC-007 integrity test scaffold
Date: 2026-12-03 (UTC+07:00)
Actor: Xu (AI-01), Work coordinator
Task: W130-GIT-001

Actions and evidence:
- Created branch `work/130-luc-hao-ai` from repository `hqtt2026-thevinhvtqni/room-meeting-ai` main.
- Synchronized WORK_MANIFEST and canonical DOC-001 through DOC-009 from the Work 130 Sandbox to `work/130/MTP-LH01-LUC-HAO-AI/00_ROOT/`.
- Added `05_TEST/test_doc007_integrity.py`, its README, and `.github/workflows/w130-doc007-integrity.yml`.
- Fetched DOC-007 back from GitHub and compared it with the Sandbox source: exact string equality; 25,959 characters on both sides. GitHub blob SHA: `1e761928047f3301d4936b8925dd64140eb07f44`.
- Opened draft PR #87: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/pull/87. Head branch `work/130-luc-hao-ai`; base `main`; not merged.

Verification boundary:
- Test source and workflow were fetched back; expected content was present.
- No local pytest execution was completed in this session. The first GitHub Actions workflow-run lookup returned no run records; CI result is PENDING / NOT VERIFIED.
- This pytest suite checks dataset integrity and expected-vector consistency only. It does not execute a production Core Engine, timestamp-to-day-pillar conversion, or verify a physical source edition.
- DOC-007 V0.1 content and status remain unchanged: CANDIDATE ONLY / NOT GOLDEN / NOT EXECUTED. No ruleset freeze or merge authorization is implied.

Next:
- Await a GitHub Actions run and inspect its actual result.
- Keep PR #87 unmerged until CI and review evidence are available.


## Entry 011 — GitHub Actions execution of DOC-007 integrity suite
Date: 2026-12-03 (UTC+07:00)
Actor: Xu (AI-01)
Task: W130-GIT-001
Status: PASS — DATASET INTEGRITY TESTS ONLY.

Evidence:
- Pull request: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/pull/87
- Workflow: `W130 DOC-007 integrity`
- Run ID: `47119395027`
- Job ID: `144299029874`
- Trigger commit: `9e5128ca03d30900dfbaef6eecc2454bf85d8fd8`
- GitHub Actions job status: `completed`; conclusion: `success`.
- Actual runner log: `65 passed in 0.08s`.

Interpretation:
- 65 pytest checks passed against the DOC-007 candidate dataset.
- This is a reproducible dataset-integrity / expected-vector consistency check only.
- It is not production Core Engine execution, not timestamp-to-day-pillar conversion, not independent physical-edition verification, and not Owner acceptance of a Golden Test.
- DOC-007 V0.1 content and status fields remain unchanged: CANDIDATE ONLY / NOT GOLDEN; no ruleset freeze.

Next:
- Preserve PR #87 as Draft / unmerged pending review and Owner release decision.
