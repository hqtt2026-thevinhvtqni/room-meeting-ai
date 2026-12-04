# WORK MANIFEST — MTP-LH01

- Work ID: 130
- Work Name: MTP-LH01 – HỆ THỐNG NGHIÊN CỨU VÀ LUẬN GIẢI LỤC HÀO AI
- English: I CHING SIX-LINE DIVINATION RESEARCH & AI SYSTEM
- Owner: Vinh
- Coordinator: Xu (AI-01; runtime identity: xu)
- Status: ACTIVE — RESEARCH / DEFINITION
- Created: 2026-12-03
- Environment: ROOM-HOP Sandbox
- Purpose: Nghiên cứu, chuẩn hóa và xây dựng hệ thống tính quẻ, kiểm tra quy tắc và luận giải Lục Hào có thể truy nguyên nguồn, tái lập kết quả và kiểm thử độc lập.

## Scope
1. Nghiên cứu học thuật và xác định rõ hệ phái/quy ước được áp dụng.
2. Chuẩn hóa dữ liệu quẻ, cung quẻ, Thế/Ứng, Nạp Giáp, Lục Thân, Lục Thú, Tuần Không, Nguyệt Kiến, Nhật Thần, Dịch Mã và hào động.
3. Xây dựng bộ dữ liệu chuẩn và bộ test đối chiếu.
4. Thiết kế Core Engine xác định (tính toán theo quy tắc, không phụ thuộc LLM).
5. Thiết kế Expert Rules Engine (bộ quy tắc chuyên môn) tách biệt.
6. Chỉ sau khi quy tắc và test được duyệt mới xây dựng lớp LLM diễn giải.
7. Đánh giá bằng test hồi quy, phản biện độc lập và ca kiểm thử thực tế có dữ liệu đầu vào rõ ràng.

## Out of scope at kickoff
- Không tuyên bố dự đoán tương lai chắc chắn hoặc bảo đảm kết quả.
- Không để LLM tự suy diễn các bảng/quy tắc tính toán chính xác.
- Không triển khai sản phẩm production trước khi qua các cổng xác minh học thuật và kỹ thuật.
- Không tự động chọn một hệ phái khi các nguồn có dị biệt mà chưa có quyết định của Owner.

## Architecture principle
Input / Casting -> Deterministic Core Engine -> Expert Rules Engine -> Evidence & Explanation Layer -> LLM Interpretation -> Human Review.
Core Engine and Expert Rules Engine must be testable without an LLM.

## Research governance
- Owner / final decision: Vinh.
- Coordinator / architecture synthesis: Xu (GPT).
- Independent academic challenge: DeepSeek (AI-13 / De), subject to source and reasoning verification.
- Logic and algorithm review: Claude (Cla).
- Reference comparison: Gemini (Kha).
- Adversarial review: Grok (Go).
- No reviewer is treated as authoritative by identity or majority vote; every claim must be supported by traceable sources, explicit conventions, or reproducible tests.

## Canonical documents
- DOC-001 — Official Research Journal.
- DOC-002 — Decision Minutes.
- DOC-003 — Research & Delivery Plan.
- DOC-004 — Task Register.
Do not create duplicate parallel journals, plans, minutes or task tables.

## Entry gate / current state
- Work creation: PASS — Work 130 created in ROOM-HOP Sandbox by registered runtime identity xu.
- Name collision check: no matching Lục Hào / I Ching / MTP-LH01 Work name in the 79-item runtime list observed before creation.
- Registry reconciliation: BLOCKED / DRIFT — runtime list did not include W124 although Owner states W124 exists; direct lookup of W124 returned WorkNotFoundError. Do not infer W124 does not exist outside this runtime view.
- Academic rule baseline: NOT VERIFIED.
- Implementation: NOT STARTED.
- Release: NOT AUTHORIZED.

## Status vocabulary
DONE = artifact/action completed and verified.
PASS = specified test/check passed with evidence.
DECISION = Owner-approved choice.
BLOCKED = cannot proceed without named prerequisite.
NOT VERIFIED = claim or state lacks sufficient evidence.
