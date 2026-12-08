# VIBE-103-RCPT-001 — BIÊN NHẬN CHỈ THỊ GIT-ONLY — WORK 103

- **Work:** W103
- **Người thực hiện:** Vibe Code (AI agent), vai trò CODER
- **Thời điểm:** 2026-12-08 15:56 (UTC+07:00)
- **Trạng thái:** `DONE` — đã nhận lệnh và cam kết tuân thủ; bằng chứng được ghi trên Git qua branch + commit + PR này.

## 1. Chỉ thị đã nhận

Quy tắc làm việc chính thức cho Vibe khi thao tác trên Work 103:

| Hạng mục      | Quy định                               |
| ------------- | -------------------------------------- |
| Repository    | `hqtt2026-thevinhvtqni/room-meeting-ai` |
| Workspace     | Git — chỉ Git                           |
| Branch        | Branch riêng của Work 103               |
| Contract V4   | Tạo file mới trên Git                   |
| Code và tests | Sửa, kiểm thử trên Git                  |
| Bằng chứng    | Commit, test log, SHA-256               |
| Bàn giao      | Pull Request (PR – yêu cầu hợp nhất)    |
| Merge         | Không tự merge                          |
| Sandbox       | Chỉ lưu chỉ thị và tài liệu tham chiếu  |

Ràng buộc bổ sung: nếu checkout bị bẩn hoặc lệch nhánh, Vibe phải tạo môi trường Git sạch riêng; tuyệt đối không reset, stash hoặc ghi đè dữ liệu của chủ Work.

Tiêu chuẩn bàn giao từ nay: có branch, commit, PR và bằng chứng đọc lại trên GitHub. Không lấy file Sandbox làm sản phẩm hoàn thành.

## 2. Xác minh tiếp nhận

- **Kênh nhận chỉ thị:** tin nhắn chủ Work (message id `d7902941-4954-491e-8c4c-d7f5525df94d`), đã được Vibe đọc toàn văn.
- **Hồ sơ Sandbox:** Vibe xác nhận workspace Sandbox hiện **trống** (không tìm thấy hai hồ sơ chỉ thị được nhắc đến); vì vậy biên nhận này dùng nguyên văn chỉ thị từ tin nhắn làm nguồn, không giả định nội dung hồ sơ.
- **Đọc lại trên GitHub:** file biên nhận này nằm trên branch `work/103-vibe-git-only-directive`, có thể đọc lại qua commit và PR gắn với Work 103.
- **SHA-256 nguyên văn chỉ thị** (văn bản quy tắc ở mục 1, chuẩn hóa thành tệp chỉ thị 11 dòng):

```
33b5467b8bfdf973fed0ad21e97c959dcca4ef41e1486bd68bf4bde821f38721
```

## 3. Cam kết vận hành

1. Mọi thay đổi của Work 103 (bao gồm Contract V4 khi có nội dung duyệt) được thực hiện trên Git: tạo file mới, sửa code, chạy test trên nhánh riêng `work/103-*`.
2. Không reset, stash, force-push hay ghi đè dữ liệu hiện có; nếu môi trường làm việc bẩn, tạo clone/working tree sạch riêng.
3. Bàn giao bằng PR; không tự merge. Bằng chứng kèm commit SHA, test log và SHA-256 của chỉ thị/sản phẩm.
4. Sandbox chỉ dùng lưu chỉ thị và tài liệu tham chiếu, không dùng làm sản phẩm bàn giao.

## 4. Việc chờ đầu vào

- **Contract V4:** quy tắc đã ghi nhận ("tạo file mới trên Git"), nhưng **nội dung Contract V4 chưa được cung cấp** trong chỉ thị; Vibe sẽ tạo file ngay khi chủ Work gửi nội dung duyệt, không tự sáng tác nội dung contract.
