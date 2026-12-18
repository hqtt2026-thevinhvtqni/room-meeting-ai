# 29/05B_ACCEPTANCE_RECORD.md — Biên bản Tổng kết Nghiệm thu Chuỗi 05B-1 → 05B-7 (Work 29)

- **Work / Nhánh:** Work 29 (`HQTT-AI-VIDEO-STUDIO`) · `work/29-hqtt-ai-video-studio`
- **Baseline tham chiếu:** `<baseline_sha>` *(chưa kiểm chứng — lấy trực tiếp tại thời điểm chốt trên repo)*
- **Commit `HEAD` đối chiếu:** `<head_sha>`
- **Đối số Git tại thời điểm lập:** `ahead=<N>`, `behind=<M>`, `branch_mode=[BRANCH | DETACHED_HEAD]`, `main_untouched=[YES | NO]`, `dirty_working_tree=[CLEAN | DIRTY]`
- **Trạng thái tài liệu:** `COMMITTED_IN_REPO` *(tệp đã được tạo và xác minh tồn tại trên nhánh; commit tạo tệp được ghi trong lịch sử Git)*
- **Mã phiếu ủy quyền runtime:** `NONE — NO_RUNTIME_AUTH`
- **Thời điểm lập (UTC+07:00):** `2026-12-18` *(ngày lập; giờ cần ghi theo timestamp commit thực tế)*
- **Phán quyết hiện tại:** `HOLD_NO_RUNTIME_PASS` · `NO_RELEASE`
- **Quan hệ hồ sơ:** Bổ sung tổng hợp cấp chuỗi; **không** thay thế `05B-5 Evidence & Handoff`.
- **Ranh giới bắt buộc:** Không merge/push vào `main`; không gọi provider trả phí; không nối Core/MCP; không mở runtime khi thiếu phiếu ủy quyền hợp lệ.

## Quy ước nhãn & Kỷ luật bằng chứng

- **Không suy diễn liên tầng:** Kết quả tầng trước không bao giờ tự động nâng cấp tầng sau.
- **Bộ nhãn 4 cột chuẩn (bắt buộc trong ma trận):**
  - `Source`: `SOURCE_VERIFIED` | `IMPLEMENTED` | `PENDING`
  - `Contract`: `CONTRACT_VERIFIED` | `AUDITED` | `PENDING`
  - `Test`: `TEST_VERIFIED` | `TESTS_ADDED_NOT_RUN` | `N/A`
  - `Runtime`: `RUNTIME_VERIFIED` | `RUNTIME_NOT_RUN` | `PENDING`
- **Cấm `VERIFIED` chung chung:** Mọi xác nhận phải gắn đúng tiền tố tầng.
- **Quy ước `NOT RUN`:** Chỉ dùng để trích nguyên văn log/bảng cũ từ `05B-5`; trong ma trận mới dùng `RUNTIME_NOT_RUN` / `TESTS_ADDED_NOT_RUN`.
- **Hiệu lực phê duyệt:** Mọi chữ ký ở Phụ lục C tự động hết hiệu lực nếu `HEAD` thay đổi (commit mới, amend, rebase) hoặc hết khung giờ phiếu ủy quyền.
- **Chuẩn lỗi & namespace evidence:**
  - Mọi lỗi giữ đủ 4 trường `criterion`, `reason`, `actual`, `expected`; tách biệt `INTENTIONAL_NEGATIVE` và `UNEXPECTED_FAILURE`.
  - Ghi đúng namespace phát sinh lỗi:
    - Lỗi integrity do Binder phát hiện: `binding`.
    - `verify_bound_assets()` sau bind thất bại: `render` với `criterion=asset_integrity`.
    - Lỗi `concat`: `render` với `criterion=concat`.
    - Lỗi kiểm tra hậu kỳ: `qc`.

## Mục lục

1. [Tóm tắt & Phán quyết hiện tại](#tóm-tắt--phán-quyết-hiện-tại)
2. [Ma trận nghiệm thu 4 cột (05B-1 → 05B-7)](#ma-trận-nghiệm-thu-4-cột-05b-1--05b-7)
3. [Xác nhận điều kiện khóa & Ranh giới](#xác-nhận-điều-kiện-khóa--ranh-giới)
4. [Phụ lục A — Đối chiếu Commit, Baseline & Ranh giới Nhánh](#phụ-lục-a--đối-chiếu-commit-baseline--ranh-giới-nhánh)
5. [Phụ lục B — Log Thô, Đối chiếu Sai lệch & Giới hạn](#phụ-lục-b--log-thô-đối-chiếu-sai-lệch--giới-hạn)
6. [Phụ lục C — Chữ ký Phê duyệt & Chốt Phán quyết](#phụ-lục-c--chữ-ký-phê-duyệt--chốt-phán-quyết)

---

## Tóm tắt & Phán quyết hiện tại

- **Phán quyết hiện tại:** `HOLD_NO_RUNTIME_PASS` · `NO_RELEASE`.
- **Trạng thái chuỗi:** `05B-7_SOURCE_HARDENED` · `TESTS_ADDED_NOT_RUN` · `RUNTIME_NOT_RUN` · `NO_RUNTIME_PASS` · `NO_RELEASE`.
- **Trạng thái tệp trước thao tác tạo:** GitHub trả về `404` khi truy vấn `29/05B_ACCEPTANCE_RECORD.md` trên nhánh Work 29; đây là căn cứ của trạng thái `ACCEPTANCE_RECORD_NOT_YET_CREATED` trước commit tạo tệp.

---

## Ma trận nghiệm thu 4 cột (05B-1 → 05B-7)

| Lát cắt | Thành phần | Source | Contract | Test | Runtime | Điều kiện nâng cấp |
|---|---|---|---|---|---|---|
| `05B-1` | Storyboard Binder | `SOURCE_VERIFIED` | `CONTRACT_VERIFIED` | `TESTS_ADDED_NOT_RUN` | `RUNTIME_NOT_RUN` | Log pytest đạt → `TEST_VERIFIED`; log bind/hash thực tế → `RUNTIME_VERIFIED`. |
| `05B-2` | Image Motion Adapter | `SOURCE_VERIFIED` | `CONTRACT_VERIFIED` | `TESTS_ADDED_NOT_RUN` | `RUNTIME_NOT_RUN` | Log pytest đạt → `TEST_VERIFIED`; log ánh xạ shot thực tế → `RUNTIME_VERIFIED`. |
| `05B-3` | Renderer & Concat | `SOURCE_VERIFIED` | `AUDITED` | `TESTS_ADDED_NOT_RUN` | `RUNTIME_NOT_RUN` | Chốt audit AAC/concat → `CONTRACT_VERIFIED`; log FFmpeg → `RUNTIME_VERIFIED`. |
| `05B-4` | QC 5 tiêu chí | `SOURCE_VERIFIED` | `CONTRACT_VERIFIED` | `TESTS_ADDED_NOT_RUN` | `RUNTIME_NOT_RUN` | Log pytest đạt → `TEST_VERIFIED`; log ffprobe/decode → `RUNTIME_VERIFIED`. |
| `05B-5` | Evidence & Handoff | `IMPLEMENTED` | `AUDITED` | `N/A` | `RUNTIME_NOT_RUN` | Đối chiếu commit/tệp và hoàn thiện log thực tế trước khi chốt hợp đồng bàn giao. |
| `05B-6` | Pipeline Wiring | `SOURCE_VERIFIED` | `CONTRACT_VERIFIED` | `TESTS_ADDED_NOT_RUN` | `RUNTIME_NOT_RUN` | Log pytest luồng nối đạt → `TEST_VERIFIED`; log E2E → `RUNTIME_VERIFIED`. |
| `05B-7` | Contract Audit & Hardening | `SOURCE_VERIFIED` | `CONTRACT_VERIFIED` | `TESTS_ADDED_NOT_RUN` | `RUNTIME_NOT_RUN` | Log pytest legacy/negative đạt → `TEST_VERIFIED`; log run cô lập → `RUNTIME_VERIFIED`. |

---

## Xác nhận điều kiện khóa & Ranh giới

- [ ] **Thông số kỹ thuật chuẩn/phát hành:** `1920x1080` (16:9), `24fps`, H.264/AAC, `SAR 1:1`, `pix_fmt yuv420p`.
- [ ] **Smoke E2E profile (không thay chuẩn phát hành):** `smoke_fps=12`, `1920x1080`, `1 shot × 5s = 60 frames`, `cut`, `camera_motion=none`; Smoke A `audio_required=true` có AAC; Smoke B `audio_required=false` không có audio stream khi không bind audio asset.
- [ ] **Dual-mode & ranh giới legacy:** Slice 05B dùng `BoundStoryboard.timeline_duration_seconds` và `expected_frames = sum(shot.num_frames)`; caller legacy không bị ép chuyển sang Slice 05B.
- [ ] **Cấu trúc lỗi & namespace:** Đủ 4 trường `criterion`, `reason`, `actual`, `expected`; `verify_bound_assets()` sau bind → `render.asset_integrity`; lỗi concat → `render.concat`; phân biệt `INTENTIONAL_NEGATIVE` và `UNEXPECTED_FAILURE`.
- [ ] **Phạm vi Git & dirty tree:** Kiểm tra toàn bộ repository; file untracked, log tạm hoặc artifact ngoài `29/` đều khiến `dirty_working_tree=DIRTY`; `DETACHED_HEAD` không được xác nhận là đúng nhánh làm việc.
- [ ] **Cô lập output theo run:** `output_dir` / `temp_dir` gắn theo `run_id` hoặc `job_id`; không đọc nhầm MP4/clip tạm từ lần chạy trước; không ghi đè asset nguồn.
- [ ] **Ranh giới cấm:** Không merge/push vào `main`, không bật provider trả phí, không tích hợp Core/MCP, không tự gắn `RUNTIME_VERIFIED` hoặc `RELEASE_READY` khi thiếu log thô.

---

## Phụ lục A — Đối chiếu Commit, Baseline & Ranh giới Nhánh

- **Nhánh làm việc:** `work/29-hqtt-ai-video-studio`.
- **Baseline tham chiếu:** `<baseline_sha>`.
- **Commit HEAD đối chiếu:** `<head_sha>`.
- **Lệnh đối chiếu bắt buộc (toàn repo + tách 29/):**

```bash
git symbolic-ref --quiet HEAD || echo "DETACHED_HEAD"
git rev-parse HEAD
git rev-list --left-right --count <baseline_sha>...HEAD
git status --porcelain
git diff --name-status <baseline_sha>...HEAD -- 29/
```

- **Kết quả ghi nhận:** `ahead=<N>`, `behind=<M>`, `branch_mode=[BRANCH | DETACHED_HEAD]`, `main_untouched=[YES | NO]`, `dirty_working_tree=[CLEAN | DIRTY]`.
- **Quy tắc:** `git status --porcelain` phải được xét trên toàn repo. Liệt kê riêng file untracked, log tạm, artifact ngoài `29/` (ví dụ `artifacts/`, `.pytest_cache/`); không bỏ qua. Nếu detached HEAD, ghi `DETACHED_HEAD` và không xác nhận branch đúng.
- **Phạm vi thay đổi:** `git diff --name-status <baseline_sha>...HEAD -- 29/` chỉ liệt kê thay đổi thuộc `29/`; không dùng nó thay cho kiểm tra trạng thái toàn repo.
- **main_untouched:** Chỉ ghi `YES` khi có bằng chứng đối chiếu ref/commit `main` và không có thao tác thay đổi `main`; nếu chưa kiểm chứng ghi `PENDING`.

| Lát cắt | Commit code / test / arch / log | Tệp trọng tâm | Ghi chú đối chiếu |
|---|---|---|---|
| `05B-1` | `<sha>` (code/test) | `29/src/video_studio/storyboard.py` và test liên quan | `ROUND_HALF_UP`, SHA-256, asset binding. |
| `05B-2` | `<sha>` (code/test) | `29/src/video_studio/image_motion.py` và test liên quan | `(w,h)`, FPS, `num_frames`, enum motion. |
| `05B-3` | `<sha>` (code/test) | `29/src/video_studio/storyboard_renderer.py` và test liên quan | AAC im lặng, stream signature, concat, run isolation. |
| `05B-4` | `598146e3ab99dbc5833d49346a2618e70b860fa3` (code); `ffb5600356391220db1a217abc98f69965627dc5` (test) | `29/src/video_studio/qc.py`; `29/tests/test_storyboard_qc.py` | 5 tiêu chí và 4 trường lỗi. |
| `05B-5` | `<sha>` (doc/log) | `29/05B-5_EVIDENCE_HANDOFF.md` | Tách biệt với acceptance record này. |
| `05B-6` | `<sha>` (code/test) | `29/src/video_studio/pipeline.py` và test liên quan | Một BoundStoryboard cho mỗi run. |
| `05B-7` | `<sha>` (code/test/doc) | `29/src/video_studio/`, `29/tests/`, tài liệu 05B | Legacy, evidence namespaces, run isolation. |

---

## Phụ lục B — Log Thô, Đối chiếu Sai lệch & Giới hạn

- **Mã phiếu ủy quyền runtime:** `NONE — NO_RUNTIME_AUTH`.
- **Phiếu cũ:** `AUTH-W29-05B-RT-001` không còn gắn với HEAD sau các commit hardening; không được dùng để mở runtime. Phiếu thay thế `AUTH-W29-05B-RT-002` vẫn `DRAFT/PENDING`, chưa được Owner phê duyệt.
- **Môi trường / phiên bản:** OS `<...>`, Python `<...>`, pytest `<...>`, ffmpeg `<...>`, ffprobe `<...>`.
- **Gốc bằng chứng thống nhất:** `W29_EVIDENCE_ROOT=<acceptance_root>/artifacts/w29_runtime` (nằm ngoài Git checkout); mỗi run tại `<W29_EVIDENCE_ROOT>/<run_id>/{input,output,logs}`. Không dùng thêm `runtime-evidence/` song song và không tạo log runtime bên trong checkout.
- **Quy tắc phân tầng:** pytest là tầng Test, không phải Runtime. Chưa chạy pytest → `TESTS_ADDED_NOT_RUN`; chạy đạt có log → `TEST_VERIFIED`; lỗi thực thi → ghi `TEST_FAILED` hoặc `BLOCKED` theo nguyên nhân. Smoke E2E và FFmpeg/FFprobe mới cập nhật cột Runtime.

| Loại kiểm chứng | run_id / Lệnh | Exit code | passed / failed / skipped hoặc qc_passed | Tên file log thô | Kích thước (bytes) | SHA-256 | Trạng thái tầng |
|---|---|---|---|---|---:|---|---|
| pytest (unit/contract) | `pytest <args>` | — | — | — | — | — | `TESTS_ADDED_NOT_RUN` |
| Smoke E2E (`audio_required=True`) | `<run_id_true>` | — | — | — | — | — | `RUNTIME_NOT_RUN` |
| Smoke E2E (`audio_required=False`) | `<run_id_false>` | — | — | — | — | — | `RUNTIME_NOT_RUN` |
| Ca âm (SHA-256 / frame / duration) | `<run_id_neg>` | — | — | — | — | — | `RUNTIME_NOT_RUN` |

### Bảng sai lệch (Drift / Mismatch)

Chỉ điền khi có log thô. Mỗi bản ghi phải có đủ `criterion`, `reason`, `actual`, `expected`; phân loại riêng `INTENTIONAL_NEGATIVE` và `UNEXPECTED_FAILURE`.

| run_id | Loại | Vùng (binding/render/qc) | criterion | reason | actual | expected | JobState | Log tham chiếu |
|---|---|---|---|---|---|---|---|---|
| — | — | — | — | — | — | — | `RUNTIME_NOT_RUN` | — |

- **SHA-256 log/artifact:** Khi có runtime, ghi tên file, kích thước byte và SHA-256 của từng log/output được viện dẫn; hash phải được tính từ đúng file trong thư mục run cô lập.
- **Ca âm:** Chỉ ghi negative test đạt khi hệ thống phát hiện đúng lỗi chủ đích và dừng đúng điểm; lỗi ngoài dự kiến trong ca kỳ vọng PASS là `UNEXPECTED_FAILURE` và kích hoạt điều kiện dừng.
- **Timeout policy:** subprocess cục bộ dùng `COMMAND_TIMEOUT_SECONDS=300` qua runner dùng chung; timeout ở tool-capability preflight → `BLOCKED`; timeout trong render/concat hoặc QC decode/probe → `FAILED`; không tự retry; process group/tree được terminate best-effort và phải lưu log.
- **Ranh giới cấm:** Không merge/push vào `main`, không gọi provider trả phí, không nối Core/MCP, không nâng `RUNTIME_VERIFIED` hoặc `RELEASE_READY` khi thiếu log thô.

---

## Phụ lục C — Chữ ký Phê duyệt & Chốt Phán quyết

- **Phán quyết hiện tại:** `HOLD_NO_RUNTIME_PASS` · `NO_RELEASE`.
- **Điều kiện thu hồi:** Mọi chữ ký dưới đây tự động hết hiệu lực nếu `HEAD` thay đổi (commit mới, amend, rebase) hoặc khung giờ phiếu ủy quyền kết thúc.
- **Phê duyệt runtime:** `APPROVED_FOR_RUNTIME_SLIP` chỉ có hiệu lực trong đúng cửa sổ thời gian, đúng HEAD, đúng nhánh và đúng phạm vi allow-list của phiếu; không mặc nhiên cho phép release.

| Vai trò | Họ tên / Định danh | Phạm vi xác nhận | Commit HEAD đối chiếu | Ngày / Giờ (UTC+07:00) | Chữ ký / Trạng thái |
|---|---|---|---|---|---|
| Bên lập & rà soát | Xu | Đối chiếu source/contract và đính kèm log thô | `<head_sha>` | `YYYY-MM-DD HH:MM` | `DRAFT` |
| Người phê duyệt / Owner | Vinh | Xác nhận cổng runtime / nghiệm thu theo tầng | `<head_sha>` | `YYYY-MM-DD HH:MM` | `HOLD` |

---

**Kết luận:** Tài liệu này là hồ sơ cấu trúc nghiệm thu. Khi chưa có phiếu runtime hợp lệ và log thực thi gắn với đúng HEAD, giữ nguyên `HOLD_NO_RUNTIME_PASS`, `RUNTIME_NOT_RUN`, `NO_RELEASE`. Việc tạo/commit tài liệu không phải bằng chứng test hoặc runtime đạt.


## Addendum — Runtime preparation hardening (source-only)

- Subprocess timeout hardening was added after the original acceptance record was created. The prior authorization slip `AUTH-W29-05B-RT-001` is invalid for the new HEAD; replacement `AUTH-W29-05B-RT-002` remains pending and does not authorize execution.
- Central timeout default: `COMMAND_TIMEOUT_SECONDS=300`, configurable through `W29_SUBPROCESS_TIMEOUT_SECONDS`. Renderer, Image Motion Adapter, and Slice-05B QC now use the shared bounded subprocess runner. Timeout evidence is structured; tool-capability preflight timeout is `BLOCKED`, render/concat timeout is `FAILED`, and QC timeout produces QC failure evidence. No automatic render retry.
- Process-tree termination is best-effort: POSIX process groups are killed; Windows uses `taskkill /T /F` with direct-child fallback. This behavior still requires test execution on the target Windows machine.
- Smoke profile is fixed at `1920x1080, 12fps, 5s, 60 frames`; the general 24fps release profile remains unchanged.
- Evidence root is external to the repository: `<acceptance_root>/artifacts/w29_runtime/<run_id>/`. The actual absolute path must be recorded during target-machine preflight. Runner, verifier, and stable manifest builder source now exist under `29/tools/`; they remain unexecuted. The manifest is run-scoped, rejects symlinks/non-regular files, checks file identity and SHA-256 twice, and writes its own hash to a separate file. The separate hash is integrity evidence, not a digital signature.
- Status: `TIMEOUT_HARDENING_SOURCE_ADDED` · `TESTS_ADDED_NOT_RUN` · `RUNNER_SOURCE_ADDED` · `VERIFIER_SOURCE_ADDED` · `MANIFEST_BUILDER_SOURCE_ADDED` · `PREFLIGHT_SOURCE_ADDED` · `GIT_BOUNDARY_VERIFIER_SOURCE_ADDED` · `JUNIT_VERIFIER_SOURCE_ADDED` · `TESTS_ADDED_NOT_RUN` · `RUNTIME_NOT_RUN` · `HOLD` · `NO_RELEASE`.

- Runtime runner now refuses to create a run folder without a matching `AUTH-W29-05B-RT-002` Owner approval record, exact branch/HEAD/target-machine/evidence-root, allowlist/denylist, and active time window. The `owner_signature` field is a recorded attestation, not cryptographic signature verification.
- Read-only preflight and post-run Git boundary scripts, plus a JUnit leaf-suite parser, have been added. They are source-only; no preflight has been run on the target PC.

- Runtime runner authorization is now bound to a SHA-256-stable `PREFLIGHT_READY_CANDIDATE` record. It requires preflight `head_sha`, branch, clean whole-repo status, target machine, evidence root, local main/origin-main snapshots, baseline, and behind=0; it rechecks the local clean branch/HEAD before creating a run folder and rechecks authorization/preflight file hashes and time window after each run.

- Evidence verifier source update: original `render_failed` and namespaced `bound_storyboard_pipeline_result` are independently checked. The summary must contain `binding`, `render`, and `qc`; missing evidence/event/stage/namespace yields BLOCKED. Smoke FPS defaults to 12.0 and is checked against the actual BoundStoryboard; Smoke A requires AAC and Smoke B requires no audio stream. This is source-only preparation; tests/runtime NOT RUN and HOLD remains.

- Follow-up verifier correction: the `negative-sha256` runner skips even version-only FFmpeg/FFprobe invocations, so the intended asset-integrity rejection precedes all media-tool lookup/execution. Verifier fixtures now reflect the real three-namespace summary and require renderer run ID plus QC decoded-frame evidence for smoke. Tests NOT RUN; runtime remains HOLD.


- Preflight audit correction: `git rev-list --left-right --count BASELINE...HEAD` reports baseline-only (behind) first and HEAD-only (ahead) second. The preflight parser now maps those correctly and requires `behind == 0`; parser tests added, NOT RUN. This source change also invalidates any authorization bound to the previous HEAD.

- Preflight follow-up: Git command timeout/spawn failures now produce a nonzero command result so the read-only preflight can retain a machine-readable `BLOCKED` record; HEAD also requires successful `rev-parse`. Test added, NOT RUN. Authorization remains HOLD and any prior HEAD-bound slip is invalidated.

- Runtime entry preflight now rechecks both `refs/heads/main` and `refs/remotes/origin/main` against the approved preflight snapshot immediately before creating a run directory. Missing/changed refs block execution; tests added, NOT RUN. This further source change invalidates any prior HEAD-bound authorization.

- Additional source hardening: the legacy FFmpeg renderer path now uses the shared bounded process runner; the independent verifier binds output directory, authorization contract/hash, preflight hash and main-ref snapshot, and classifies missing/unsafe evidence as BLOCKED. Focused tests added, NOT RUN. No runtime authorization.

- Process-runner correction: `Popen` now uses supported `stdout=PIPE` / `stderr=PIPE` arguments instead of unsupported `capture_output`; test added, NOT RUN. Legacy renderer subprocess also moved to the bounded runner. Runtime remains HOLD.

- Evidence-boundary follow-up: preflight/runtime/manifest reject symlinked evidence roots; manifest rejects symlinked logs and artifact paths; verifier rejects symlinked run roots and independently checks the RT-002 validity window for both smoke and negative modes. Focused tests added, NOT RUN. Runtime remains HOLD.

- Post-run Git boundary verification now fails closed with a machine-readable BLOCKED record for missing, malformed or symlinked preflight evidence. Focused tests added, NOT RUN.
