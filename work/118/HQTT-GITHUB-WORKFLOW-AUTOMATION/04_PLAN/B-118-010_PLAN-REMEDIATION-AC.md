# B-118-010 — PLAN REMEDIATION SẴN SÀNG CHO 6 GAP (áp dụng SAU vòng kiểm thử)

- **Work:** W118
- **Ngày:** 2026-11-20
- **Ràng buộc:** KHÔNG áp dụng trong vòng nghiệm thu độc lập của Xu (theo đề nghị NOT ACCEPTED 2026-11-20 + phê duyệt Issue #65); chỉ soạn sẵn để áp ngay khi vòng test đóng.

## R-X (fix cho từng AC-R)
| Gap | Fix | File đích | Trạng thái soạn |
|---|---|---|---|
| AC-R1 | ack job kiểm tra mapping role: nếu env không kèm actor hợp lệ trong danh sách xác thực trước -> chỉ comment cảnh báo "ACK UNVERIFIED", không ghi evidence row OPERATION | w118-workflow-automation.yml | CHƯA — chờ đối chiếu role-file thật từ Xu (T-03) |
| AC-R2 | test bằng tay T-01 khi label tồn tại; nếu cần tự-tạo label thì thêm step ensure-label như luồng block | đã xác minh được khi Xu thực hiện | CHỜ T-01 |
| AC-R3 | chính w118-workflow-automation thêm listener tự FAIL của mình (workflow_run cho "W118 Workflow Automation Pilot") | w118-workflow-automation.yml | SOẠN ĐƯỢC — thêm "W118 Workflow Automation Pilot" vào danh sách workflows của trigger workflow_run |
| AC-R4 | gộp cùng fix AC-R3: mọi workflow-run failure bất kỳ ai (kể cả W118) đều tạo diagnostics | w118-workflow-automation.yml | SOẠN ĐƯỢC |
| AC-R5 | quyết canonical theo TD-118-011; PR #66 không merge nguyên trạng | PR #66 | ĐỀ XUẤT ĐÃ GHI |
| AC-R6 | pilot v2: evidence row JSON ghi vào register theo schema v1.2 khi W70 ACK; trước đó evidence ghi dạng memory + diagnostics issue | w118 + Work 70 register | CHỜ ACK v1.2 |

## Điều kiện áp dụng
- Xu kết thúc vòng test với báo cáo Entry mới + đóng register gap.
- Vinh ACK "APPLY B-118-010" rõ ràng trên Issue #65 (do ngữ cảnh freeze đang mở).
- Có thể áp dụng từng fix một theo thứ tự AC-R3 -> AC-R4 -> AC-R1 -> AC-R5 -> AC-R6 để evidence từng bước rõ ràng.

## ÁP DỤNG 2026-12-14 (ủy quyền bởi Vinh)

- **Điều kiện:** Vinh ra lệnh ủy quyền triển khai B-118-010 cho Vibe ngày 2026-12-14 (kênh điều phối trực tiếp; được ghi nhận kế Entry 024).
- **AC-R3 + AC-R4 — ÁP DỤNG:** `w118-workflow-automation.yml` thêm "W118 Workflow Automation Pilot" vào danh sách trigger `workflow_run` — listener tự FAIL của mình; mọi workflow-run failure đều tạo diagnostics. T-05 khỏi trạng thái BLOCKED về điều kiện thiết kế; runtime chỉ chứng minh khi có FAIL tự nhiên (không tạo FAIL nhân tạo — theo nguyên tắc Entry 020).
- **AC-R1 — ÁP DỤNG:** job `ack-verification` thực thi allowlist theo mapping được duyệt Entry 022 (`hqtt2026-thevinhvtqni`, `thevinhqtni-1911` → Vinh / HQTT Owner). Actor nằm ngoài danh sách: chỉ comment cảnh báo "ACK UNVERIFIED", không ghi evidence ACK, job FAIL để tạo diagnostics qua self-listener. Negative test (actor ngoài mapping bị từ chối) vẫn chờ thực thi.
- **AC-R5 — GHI QUYẾT ĐỊNH:** canonical theo TD-118-011 §3 — main là chuẩn hồ sơ W118; PR #66 KHÔNG merge nguyên trạng thái, giữ OPEN như pilot lịch sử và bằng chứng; chuẩn hóa 1 label diagnostics duy nhất `w118-blocked`.
- **AC-R2 — CHỜ XU:** test bằng tay T-01 khi label tồn tại thuộc vòng nghiệm thu của Xu; không thuộc phạm vi ủy quyền lần này.
- **AC-R6 — BLOCKED:** evidence row JSON schema v1.2 chờ ACK từ Work 70; không triển khai.
- **Hồ sơ thi công:** Entry 024 `EVIDENCE/NHAT-KY-THI-CONG.md`; cập nhật STATUS.md; PR remediation trên nhánh main-based, không đụng PR #66.
