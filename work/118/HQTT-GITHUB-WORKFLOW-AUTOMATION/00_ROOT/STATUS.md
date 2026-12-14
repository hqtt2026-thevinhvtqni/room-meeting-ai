# STATUS — WORK 118 (PRODUCT v1 PILOT)

- **Ngày:** 2026-11-20
- **Quyết định Vinh (2026-11-20):** Vibe tự quyết cấu trúc; vòng phản biện dài bỏ; Xu nghiệm thu sản phẩm.
- **Sản phẩm v1:** workflow ".github/workflows/w118-workflow-automation.yml" (W118 Workflow Automation Pilot), 3 jobs:
  1. handoff-brief: issue gắn label w118-handoff được comment hướng dẫn nhận việc.
  2. ack-verification: comment bắt đầu bằng "ACKED-" được ghi nhận bằng chứng (anti-spoof manual ở pilot v1; Xu kiểm tra mapping role khi nghiệm thu).
  3. ci-failure-diagnostics: khi CI của W300/W70 FAIL, mở hoặc cập nhật 1 issue chẩn đoán duy nhất có label w118-blocked (run URL + SHA + quy tắc retry cap 2, không retry vô hạn).
- **An toàn thiết kế:** GITHUB_TOKEN events không tự kích hoạt lại workflow (không vòng lặp); least-privilege (issues: write, contents: read); timeout 5 phút mỗi job; khớp thiết kế TD-118-005/006/007/008.
- **Chưa có trong v1:** evidence row tự động vào register W70 (chờ ACK schema v1.2), realtime ROOM-HOP, auto-merge (cấm vĩnh viễn theo TD-118-007).
- **Trạng thái:** PILOT RUNTIME VERIFIED ở mức **2/3 job** (ack-verification + handoff-brief, Entry 018: Runs #6/#7 success, 2 comment bot "handoff registered" trên Issue #65) nhưng **XU NOT ACCEPTED 2026-11-20** (hồ sơ XU-118-AC-001 — AC-R1..AC-R6). Đang chạy vòng kiểm thử độc lập theo [KT-118-009](../04_PLAN/KT-118-009_KE-HOACH-KIEM-THU-BO-SUNG.md): main giữ nguyên, PR #66 chưa merge, không sửa mã trong vòng nghiệm thu.


## Cập nhật kiểm thử độc lập — 2026-11-20 (Entry 021)
- **T-02 ACK runtime:** PASS — tài khoản GitHub `thevinhqtni-1911` comment `ACKED-test-65`; W118 Run #8 success, job `ack-verification` success, bot ghi đúng actor. [Run #8](https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/44740499758).
- **T-02 anti-spoof/authorization:** NOT VERIFIED — pilot v1 chỉ kiểm tra prefix `ACKED-`; mapping hai login của Vinh đã được chủ sở hữu duyệt ở Entry 022, nhưng workflow chưa thực thi allowlist/role policy và chưa chứng minh actor ngoài mapping bị từ chối.
- **T-03:** MAPPING APPROVED / DOCUMENTED (Entry 022) — hai login của Vinh cùng ánh xạ tới HQTT Owner; runtime authorization vẫn NOT VERIFIED.
- **T-04:** NOT VERIFIED — chờ một CI FAIL tự nhiên sau khi W118 listener hoạt động.
- **T-05:** BLOCKED — chưa có ACK riêng để mở rộng self-listener.
- **Freeze:** main chỉ cập nhật hồ sơ kiểm thử; không sửa workflow/permission, không merge PR #66; B-118-010 chưa được áp dụng.
- **Nhật ký chuẩn:** Entry 021 trong `EVIDENCE/NHAT-KY-THI-CONG.md`.


## Quyết định chủ sở hữu — Identity mapping (Entry 022)
- Vinh xác nhận hai GitHub login `hqtt2026-thevinhvtqni` và `thevinhqtni-1911` đều thuộc mình.
- Mapping được duyệt: cả hai login → cùng HQTT principal **Vinh / HQTT Owner**; vẫn giữ nguyên login riêng trong audit log.
- T-03 mapping: **APPROVED / DOCUMENTED**.
- T-03 runtime authorization: **NOT VERIFIED** — workflow pilot chưa thực thi allowlist/role policy và chưa có negative test từ actor ngoài mapping.
- T-02 Run #8 vẫn chỉ chứng minh event/actor propagation từ account thứ hai; không chứng minh unauthorized denial.
- Không sửa workflow/permission; PR #66 OPEN; B-118-010 vẫn khóa chờ lệnh chính xác; T-05 vẫn BLOCKED.
- Nhật ký chuẩn: Entry 022 trong `EVIDENCE/NHAT-KY-THI-CONG.md`.


## Cập nhật áp dụng B-118-010 — 2026-12-14 (Entry 024)
- **Ủy quyền:** Vinh ra lệnh ủy quyền triển khai B-118-010 cho Vibe (2026-12-14). Freeze remediation chấm dứt trong phạm vi B-118-010.
- **AC-R3 + AC-R4 — ÁP DỤNG:** `w118-workflow-automation.yml` thêm "W118 Workflow Automation Pilot" vào `workflow_run`; mọi workflow-run failure (kể cả W118) đều tạo diagnostics idempotent với label `w118-blocked`.
- **AC-R1 — ÁP DỤNG:** `ack-verification` thực thi allowlist theo mapping duyệt Entry 022; actor ngoài allowlist → "ACK UNVERIFIED", không ghi evidence, job FAIL. Negative test runtime còn chờ.
- **AC-R5 — GHI QUYẾT ĐỊNH:** main là canonical; PR #66 không merge nguyên trạng, giữ OPEN như pilot lịch sử; một label diagnostics duy nhất `w118-blocked`.
- **AC-R2 — CHỜ XU:** test bằng tay T-01 thuộc vòng nghiệm thu của Xu.
- **AC-R6 — BLOCKED:** chờ ACK schema v1.2 từ Work 70.
- **PR #66:** giữ nguyên OPEN, không merge, không sửa branch; hồ sơ xung đột giữ làm bằng chứng lịch sử. Remediation đi qua PR riêng trên nhánh main-based.
- **Trạng thái T:** T-01 PASS / T-02 PASS một phần / T-03 mapping APPROVED, runtime authorization NOT VERIFIED / T-04 NOT VERIFIED (chờ FAIL tự nhiên) / T-05 mở về thiết kế qua AC-R3, runtime PENDING / T-06 DONE. Work 118: **NOT ACCEPTED** — chờ Xu nghiệm thu trên PR remediation.
- **Nhật ký chuẩn:** Entry 024 trong `EVIDENCE/NHAT-KY-THI-CONG.md`.
