# W33 — ROOM-SHARED-FILE-EVIDENCE-HUB

## Phạm vi hiện tại

- A — Local Evidence Store: SHA-256, kiểm tra integrity khi đọc, ID UUID đầy đủ, ghi blob/metadata bằng atomic replace, metadata lõi bất biến.
- B — Room HQTT Adapter: contract-only. Chưa có client MCP/Core được xác thực; thao tác `room-save` phải fail-closed và không được ghi Store.
- C — Gate G0→G5: state machine có authority port; mặc định `DenyAllGateAuthority`. Chỉ test dùng fake authority để kiểm tra logic. Chưa có Core principal/policy adapter nên không thể thực hiện G1–G5 trong runtime thật.

## Kiểm thử cục bộ

```powershell
python -m pytest -q -W error
```

Bộ test hiện tại kiểm tra:
- save/list/SHA-256;
- metadata lõi bất biến và evidence ID/path validation;
- phát hiện blob bị sửa; `get()` từ chối trả bytes sai integrity;
- adapter không ghi Store khi MCP chưa kết nối;
- adapter từ chối Room ngoài ROOM-HQTT;
- Gate mặc định deny;
- phân biệt QE/Founder bằng authority giả lập chỉ trong test.

Kết quả test của candidate trước khi publish: **7 passed, 0 warning**. Đây là test logic cục bộ, không phải GitHub Actions, Core/MCP hay Runtime E2E.

## Điều kiện tích hợp thật

1. Thu nhận contract và bằng chứng runtime từ Core về authenticated principal, issuer/audience, expiry/revocation và action/resource authorization. Không suy diễn từ identity registry, `identity_id`, `auth_verified` hay `authorized=true`.
2. Thu nhận endpoint/schema MCP thực tế và xác thực transport/credential. Chỉ khi có client thật và negative tests mới bật RoomAdapter.
3. Xây Core-backed `GateAuthority`; không dùng actor string hoặc boolean caller-supplied làm bằng chứng quyền QE/Founder.
4. Chạy test trên exact commit, sau đó Runtime Auto E2E không nhạy cảm; Kha QE độc lập; Vinh quyết định acceptance.

## Ranh giới an toàn

- Không tái sử dụng W1111 pytest execution grant làm Cloud Drive authorization.
- Không commit secrets, tokens hoặc provider credentials.
- Không merge vào `main`, deploy hoặc kết nối provider từ branch này.
- `DenyAllGateAuthority` là mặc định production cho tới khi Core contract được chứng minh.
- JSONL local event log chưa phải audit chống sửa đổi/WORM và chưa có multi-process transaction guarantee.
