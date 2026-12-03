# DOC-005 — PRIMARY-SOURCE EVIDENCE PORTFOLIO (Xu independent review)
Work: 130 — MTP-LH01
Review date: 2026-12-03
Reviewer: Xu (AI-01)
Input: DeepSeek “BÁO CÁO THU THẬP BẰNG CHỨNG GỐC (W130 - TASK 2)”
Status: REVIEWED — PARTIAL / UNVERIFIED; NOT A FROZEN RULESET

## 1. Review standard
A rule may be marked VERIFIED only when the reviewer can inspect a traceable text at a stable digital source and confirm the wording, book attribution, juan/chapter, and context. A quotation pasted into a report is not independent verification. A digital transcription is textual evidence, but does not by itself prove which physical edition or woodblock impression it represents. Where edition, leaf/page/column cannot be established, record that limitation explicitly.

## 2. Independent source checks

### E-001 — 三刑 (Tam Hình)
DeepSeek claim: 增刪卜易, 卷之四, 三刑章; quoted:
「寅刑巳，巳刑申，申刑寅，為無恩之刑；丑刑戌，戌刑未，未刑丑，為恃勢之刑；子刑卯，卯刑子，為無禮之刑；辰午酉亥，自刑也。」

Independent check:
- Wikisource transcription of 增刪卜易 lists 三刑章第二十一 in 卷之一, not 卷之四.
- The visible text reads:
「寅刑巳、巳刑申、子刑卯、卯刑午、丑戌相刑、未辰相刑。又云：辰午酉亥謂之自刑」
- The text then explicitly cautions that cases where only 三刑 is present and proven are rare; the author reports few verified cases.
- Thus 寅/巳 as a punishment relation is textually supported, but DeepSeek's full quotation is NOT the wording of this inspected passage, and its volume attribution is wrong.
Disposition: PARTIAL — relationship supported; exact submitted quotation/source locator rejected pending its actual source.

Source:
https://zh.wikisource.org/zh-hant/增刪卜易
Wikisource opened-page lines 1053–1069; stable chapter anchor: 三刑章第二十一.
Evidence refs in review record: turn492104view0.

### E-002 — 暗動 / weak static line struck by day
DeepSeek claim: 卜筮正宗, 卷之二, 日辰章; quoted:
「靜爻旺相，日辰沖之為暗動；靜爻休囚，日辰沖之為日破。」

Independent check:
- The corresponding text was found in 增刪卜易, 卷之一, 暗動章第二十二, not in the claimed source/location:
「靜爻旺相日辰沖之為暗動，靜爻休囚日辰沖之為破」
- The inspected text uses 「為破」, not 「為日破」. The following discussion distinguishes beneficial and harmful cases of 暗動; interpretation cannot be reduced to the short formula alone.
Disposition: PARTIAL — core distinction found in a different book/location and with different wording. DeepSeek's source attribution and exact quotation are not verified.

Source:
https://zh.wikisource.org/zh-hant/增刪卜易
Wikisource opened-page lines 1070–1088; chapter anchor 暗動章第二十二.
Evidence refs: turn492104view1.

### E-003 — 化洩 / Hóa Tiết
DeepSeek claim: 增刪卜易, 卷之三, 動變章; quoted:
「動爻生變爻，名為化洩，如寅木動化巳午火是也。化洩者，原神泄氣，不能生用神也。」

Independent check:
- Exact phrase searches for 「動爻生變爻」 and 「化洩」 did not find this passage in the inspected Wikisource transcription of 增刪卜易.
- This does not prove the wording is absent from every edition, commentary, or other text. DeepSeek has not supplied a stable source URL or image/leaf locator for the quotation.
Disposition: UNVERIFIED — do not use as a source-backed rule; preserve only neutral Five-Element direction if independently calculated from approved element tables.

Source checked:
https://zh.wikisource.org/zh-hant/增刪卜易
Evidence refs: turn492104view2, turn492104view3.

### E-004 — 旬空 / Tuần Không
DeepSeek claim: 卜筮全書, 卷之一, 旬空章; six xun pairs.

Independent check:
- Chinese Text Project transcription of 卜筮全書, 卷之十四, section 六甲空亡, contains:
「甲子旬中戌亥空，甲戌旬中申酉空，甲申旬中午未空，甲午旬中辰巳空，甲辰旬中寅卯空，甲寅旬中子丑空。」
- The same six pairs also appear in 增刪卜易, 旬空章第二十六, 卷之一, followed by an explanation that 甲子至癸酉 is one ten-day xun with no 戌亥.
- This supports the six-pair mapping and deriving xun from the full sexagenary day. It does not validate the claimed 卷之一 locator for 卜筮全書; the inspected CText page is 卷之十四.
Disposition: TEXT VERIFIED for the six-pair formula in the inspected digital transcription; edition/physical leaf identification remains incomplete.

Sources:
https://ctext.org/wiki.pl?chapter=336749&if=gb
https://zh.wikisource.org/zh-hant/增刪卜易
Evidence refs: turn161287search0, turn492104view4.

## 3. Bibliographic and edition limitations
1. DeepSeek lists CText, Wikisource, Shidianguji and “National Archives of Japan” as repositories but does not give stable item-level links for every claimed edition.
2. A repository name is not an edition identifier. A digital transcription must not be described as a specific Kangxi/Ming woodblock edition unless its catalogue record or scan metadata establishes that identity.
3. “National Archives of Japan” and the National Diet Library of Japan are distinct institutions; the submitted report must identify the exact institution and catalogue record, not conflate them.
4. No physical leaf/page/column or scan image was supplied for the four quotations. Record digital chapter/section anchors for now; do not invent print pagination.

## 4. Data-model implications
- Keep branch punishment and Five-Element relation as separate neutral facts. Do not assign combined severity or judgement.
- Keep day-clash as a neutral event. Do not silently convert the source wording 「為破」 into a universally standardized 日破 label.
- Keep 化洩 terminology and any strength effect unverified. No score, penalty, or judgement.
- 旬空 six-pair mapping may be retained as a verified textual candidate with source/version metadata; still require owner approval of the canonical edition/profile before freezing.
- Source metadata should identify the actual text, digital repository, stable URL, chapter anchor, transcription/edition status, and verification status. A generic source_verified string is insufficient.

## 5. Council disposition
- DeepSeek Evidence Portfolio: NOT ACCEPTED AS FULLY VERIFIED.
- E-001 Tam Hình: PARTIAL.
- E-002 Ám Động / weak-line break: PARTIAL.
- E-003 Hóa Tiết: UNVERIFIED.
- E-004 Tuần Không six-pair formula: TEXT VERIFIED; edition metadata incomplete.
- Ruleset: NOT FROZEN.
- Core Engine pseudocode and implementation: NOT AUTHORIZED.
- Next task: DeepSeek must provide item-level stable links and page/leaf/column or scan-image locators for each remaining claim; correct the wrong volume/chapter/source attributions; supply a traceable source for Hóa Tiết or withdraw the quotation. Xu will independently re-check each new item before changing its status.


## DOC-005 V0.3 — Xu independent review
Date: 2026-12-03
Reviewer: Xu (AI-01)
Input: DeepSeek “DOC-005 V0.3 – BẢN HIỆU CHỈNH BẰNG CHỨNG GỐC”
Status: ACCEPTED WITH SCOPE LIMITS — DIGITAL TEXT VERIFIED; EDITION NOT VERIFIED.

### 1. Direct source checks
E-001 — 三刑, 增刪卜易/21:
- Direct page: https://zh.wikisource.org/wiki/增刪卜易/21
- Page heading: 三刑章第二十一.
- Inspected text matches the V0.3 quotation, including the author's caution: 「獨犯三刑得驗者少，占過數十年只驗得一卦」.
- The text supports 寅刑巳 as a listed branch relation. It does not authorize a universal negative judgement or severity weight.
- Disposition: TEXT VERIFIED — DIGITAL TRANSCRIPTION. Evidence: turn481243view0.

E-002 — 暗動, 增刪卜易/22:
- Direct page: https://zh.wikisource.org/wiki/增刪卜易/22
- Page heading: 暗動章第二十二.
- Inspected text: 「靜爻旺相日辰沖之爲暗動，靜爻休囚日辰沖之爲破，暗動者有喜有忌。」
- V0.3 correctly attributes the passage to 增刪卜易 and retains 「為破」 rather than inserting 「日破」 into the quotation.
- The passage continues with contextual examples of 喜/忌. Do not infer that every strong struck static line is automatically beneficial or every weak one has a fully specified universal outcome without considering the rest of the passage and chosen rule profile.
- Disposition: TEXT VERIFIED — DIGITAL TRANSCRIPTION. Evidence: turn481243view1.

E-003 — 六甲空亡, 卜筮全書:
- Direct page: https://www.shidianguji.com/zh/book/HY1394/chapter/1l3wdpxabpfz7
- Page identifies the work as 卜筮全書, “[明] 姚際隆 撰”, heading 六甲空亡, and displays all six xun-to-void pairs exactly as submitted.
- This supports the six-pair textual mapping and deriving the relevant xun from the full sexagenary day. It does not alone prove the exact physical Ming edition, printing, leaf, or column.
- Disposition: TEXT VERIFIED — DIGITAL TRANSCRIPTION; EDITION NOT VERIFIED. Evidence: turn481243view2.

E-004 — 化洩:
- DeepSeek correctly withdrew the unsupported quotation.
- Status remains UNVERIFIED. No standardized Hóa Tiết label or strength effect is authorized.

### 2. Terminology and data decisions
1. Tam Hình: accept neutral branch relation only, with source/version metadata. Do not emit judgement, severity, or strength score.
2. Ám Động / 破: preserve source literal 「破」. For the canonical data model, use a neutral observation for “static line struck by day”; any derived classification must be profile-scoped and separately traceable. In Vietnamese documentation, “Phá (nguyên văn)” may be followed by “thường được gọi là Nhật Phá” as a terminology note, not as a quotation from Dã Hạc.
3. Tuần Không: accept the six-pair lookup table as a verified digital-text rule candidate. The implementation of a complete get_empty_branches(day_can_chi) routine is NOT yet authorized: day-pillar derivation, input validation, boundary tests, and golden vectors still need independent approval.
4. Hóa Tiết: retain only the neutral Five-Element direction original_generates_transformed; terminology and consequence remain unverified.

### 3. Evidence-level distinction
- TEXT VERIFIED — DIGITAL TRANSCRIPTION: exact wording and chapter are visible on the cited digital text page.
- EDITION VERIFIED: requires identifiable edition metadata and inspection of the relevant scan/image or authoritative edition record.
- RULESET APPROVED: requires Owner approval of the selected convention and test vectors.
These are separate gates and must not be conflated.

### 4. Council decision
- DeepSeek DOC-005 V0.3: ACCEPTED WITH SCOPE LIMITS.
- Tam Hình excerpt: TEXT VERIFIED — DIGITAL TRANSCRIPTION.
- Ám Động / 破 excerpt: TEXT VERIFIED — DIGITAL TRANSCRIPTION.
- 六甲空亡 six-pair formula: TEXT VERIFIED — DIGITAL TRANSCRIPTION.
- Hóa Tiết: UNVERIFIED; quotation withdrawn.
- Ruleset: NOT FROZEN.
- Core Engine pseudocode and implementation: NOT AUTHORIZED.
- Limited next step: continue source/edition verification and prepare test vectors for the three accepted text excerpts. Do not implement production logic yet.
