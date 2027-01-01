# Reality-First Product Development

Nguyên lý: Design = Hypothesis; Reality = Test; Evidence = Basis for normalization; Product = Measure.

## Chu trình phát triển sản phẩm

1. PRODUCT VALUE — Vinh xác lập giá trị, vấn đề cần giải quyết, ranh giới và ưu tiên.
2. PRODUCT HYPOTHESIS — Xu chuẩn hóa giả thuyết sản phẩm và đặc tả lần 1.
3. REALITY VALIDATION — Mê hiện thực hóa lát cắt dọc (vertical slice), kiểm tra tính khả thi và đối chiếu với thực tế. Mê có quyền bác bỏ giải pháp kỹ thuật không khả thi khi có evidence, nhưng không thay đổi Product Value, nghiệp vụ hoặc tiêu chí nghiệm thu.
4. PRODUCT REFINEMENT — Xu + Mê chuẩn hóa lần 2 theo evidence, cập nhật đặc tả và quyết định.
5. VERIFICATION & ACCEPTANCE — bên kiểm chứng độc lập xác minh; Vinh nghiệm thu cuối.

## Chuỗi trách nhiệm

Vinh định hướng → Xu chuẩn hóa lần 1 → Mê hiện thực hóa và kiểm chứng thực tế → Xu + Mê chuẩn hóa lần 2 → kiểm chứng độc lập → Vinh nghiệm thu.

## Trạng thái giả thuyết

- HYPOTHESIS: đề xuất/chưa kiểm chứng.
- VERIFIED: được xác minh bằng evidence trong phạm vi và môi trường ghi rõ.
- REJECTED: bị bác bỏ bằng evidence và lý do cụ thể.

Không tự chuyển HYPOTHESIS thành VERIFIED vì thiết kế hợp lý, code đã viết, test chưa chạy hoặc demo thủ công không đại diện.

## Operating workflow

READ → TRACE → ANALYZE → DECIDE → BUILD → VERIFY → HANDOFF.

## Progress measure

Tiến độ sản phẩm được đo bằng năng lực chạy được và đã được xác minh độc lập, không đo bằng số lượng tài liệu, commit hay tuyên bố hoàn thành.
