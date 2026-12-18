# WORK 29 — BÁO CÁO BẰNG CHỨNG & BÀN GIAO (05B-5)

- Ngày lập: 2026-12-18
- Người lập: Xu — tổng hợp source và bằng chứng Git; chưa có log runtime.
- Nhánh: `work/29-hqtt-ai-video-studio`
- Baseline: `2f9f28c7e46efff3fe51ef44964ddbeb83ae2ae5`
- Git compare sau các cập nhật duration-evidence: `ahead 33`, `behind 0`; merge-base đúng baseline.
- Phạm vi: Work 29, Slice 05B-1 → 05B-4 và tài liệu handoff.
- Phán quyết: `IMPLEMENTATION_PENDING_PIPELINE_WIRE` · `NO_RUNTIME_PASS` · `NO_RELEASE`.

> Phân biệt trạng thái: “đã có source/test” chỉ xác nhận nội dung đã được ghi vào nhánh. Không đồng nghĩa pytest đã chạy, FFmpeg đã render, FFprobe đã kiểm tra, hoặc runtime được nghiệm thu.

## 1. Tóm tắt & phán quyết

| Hạng mục | Trạng thái | Căn cứ |
|---|---|---|
| Binder / frame contract | SOURCE PRESENT | `storyboard.py` |
| Image-motion adapter | SOURCE PRESENT | `image_motion.py` |
| Bound storyboard renderer | SOURCE PRESENT | `storyboard_renderer.py` |
| Structured storyboard QC | SOURCE PRESENT | `qc.py` |
| Tests cho 05B-1 → 05B-4 | TESTS ADDED · NOT RUN | Các test files trong mục 4 |
| Pipeline / project lifecycle wiring | OPEN | Pipeline chưa dispatch cùng BoundStoryboard cho renderer và QC |
| FFmpeg / FFprobe / MP4 runtime | NOT RUN | Không có output runtime |
| PC acceptance / full E2E | NOT RUN | Chưa chạy trên PC |
| Paid provider / Core / MCP / release | NOT ENABLED | Nằm ngoài phạm vi được phép |

**Kết luận:** 05B-1 → 05B-4 đã có phần triển khai source và test tương ứng. 05B-5 là gói bàn giao source-level; chưa đủ điều kiện đóng Gate runtime hoặc release.

## 2. Truy vết Git & tệp

### 2.1 Branch boundary

GitHub compare xác nhận:
- Base: `2f9f28c7e46efff3fe51ef44964ddbeb83ae2ae5`
- Head: `work/29-hqtt-ai-video-studio`
- Ahead: 23
- Behind: 0
- Merge base: đúng baseline
- Không có thao tác merge/rebase vào `main` trong phạm vi công việc này. Kết luận branch độc lập dựa trên compare; đây không phải bằng chứng cho mọi hoạt động ngoài nhánh.

### 2.2 Commit theo lát cắt — commit chức năng đã xác minh SHA đầy đủ

| Lát cắt | Loại | Commit SHA đầy đủ | Nội dung |
|---|---|---|---|
| 05B-1 | code | `b5dc8672219b6055ff1c686fc2fabfba669fe90c` | Strict storyboard asset binder |
| 05B-1 | code | `6ae17cc6c9df1ad78a701130030a190bde487dcf` | Validate audio assets |
| 05B-2 | code | `47505aa71c2263fe19b5d295230bcf8167da0fba` | Shared CameraMotion enum |
| 05B-2 | code | `f89b787312ad4ca1e2f0a4b4280dfacc6a09ba94` | Adapter consumes Binder geometry/FPS/num_frames |
| 05B-2 | code | `0839e6a792853cebfa0cc76b16e7a60b15981bba` | FFmpeg expression escaping / manifest newline |
| 05B-2 | code | `723c0747d7b94afce258c7fd74faf99115400206` | Adapter sidecar newline correction |
| 05B-2 | test | `8c6ee0a408c2fc800e545a784d487b46ae20ac97` | Binder-adapter contract tests |
| 05B-3 | code | `ffa2da086b06e27b20d50ad11036b1a944b013f4` | Bound storyboard renderer |
| 05B-3 | test | `c994728f53a9a1cf17ecd50af1866c4c6dbfb58f` | Renderer contract tests |
| 05B-3 | code | `e8214d4fedf52101078f3428f79645d079c4bc6a` | AAC filter output mapping |
| 05B-3 | code | `202d355cfb393dd964d7e1c2f08b3b54cb1adfc0` | SHA-256-derived shot temp filenames |
| 05B-4 | code | `598146e3ab99dbc5833d49346a2618e70b860fa3` | Structured storyboard QC |
| 05B-4 | test | `ffb5600356391220db1a217abc98f69965627dc5` | QC contract tests |
| 05B-4 | code | `e5591733c3ab672edab9f7ec436266b434cf7d75` | Add duration deviation evidence |
| 05B-4 | test | `02dafaa9086e2ed56d83e6ce87e2294f16f091cb` | Assert measured duration deviation |
| 05B-4 | arch | `2cc57a93e110d6f7f3f804b22c15099226dfa210` | Correct adapter and duration evidence contract docs |
| 05B-5 | log | `33548c9bb60e0b47f135d1dd3756490c192dcc31` | Record duration deviation hardening in Build Log |

**Traceability limitation — NOT VERIFIED:** Git compare confirms 33 commits ahead, but the currently available compare response does not enumerate all 23 commit records. Some earlier 05B-1 frame-normalization / contract-fix references were retained only as abbreviated hashes in working notes (`cc5d666`, `dc0f0bc`, `7c5471b`, `9c61902`) and are intentionally not expanded or guessed here. Before calling the commit inventory exhaustive, retrieve the full local history with `git log --format="%H %s" 2f9f28c7e46efff3fe51ef44964ddbeb83ae2ae5..work/29-hqtt-ai-video-studio` and classify every remaining entry as `code`, `test`, `arch`, or `log`. This limitation does not change the confirmed ahead/behind result.

### 2.3 Tệp thuộc 05B

| Tệp | Vai trò |
|---|---|
| `29/src/video_studio/storyboard.py` | Binder, BoundStoryboard/BoundShot, asset hashes, frame/timeline contract |
| `29/src/video_studio/image_motion.py` | Still-image camera motion adapter |
| `29/src/video_studio/storyboard_renderer.py` | Per-shot render, AAC policy, stream-signature gate, concat |
| `29/src/video_studio/qc.py` | Legacy QC preserved; new storyboard QC entrypoint |
| `29/tests/test_storyboard.py` | Binder tests |
| `29/tests/test_image_motion.py` | Adapter tests |
| `29/tests/test_storyboard_renderer.py` | Renderer tests |
| `29/tests/test_storyboard_qc.py` | QC tests |
| `29/ARCHITECTURE.md` | Architecture and contract records |
| `29/BUILD_LOG.md` | Build history and explicit NOT RUN statuses |

Git compare trước khi thêm báo cáo này cho thấy 10 tệp trên đã thay đổi trong nhánh so với baseline. Báo cáo 05B-5 là tài liệu bổ sung sau compare đó.

## 3. Hợp đồng kỹ thuật đã khóa

### 3.1 Binder / thời gian

- Frame count: `num_frames = ROUND_HALF_UP(Decimal(str(duration_seconds)) × fps)`; reject duration không hữu hạn/không dương và reject FPS ngoài miền cho phép.
- Shot duration dùng cho render: `effective_duration_seconds = num_frames / fps`.
- Timeline QC/render: `BoundStoryboard.timeline_duration_seconds = sum(shot.effective_duration_seconds)`.
- Schema 1.0 compatibility: `brief.duration_seconds` vẫn phải bằng tổng duration khai báo của các shot; không tự ghi đè bằng timeline đã chuẩn hóa frame.
- Fade chưa được hỗ trợ trong timeline schema 1.0; fail closed. Cut-only.

### 3.2 Binder → Adapter → Renderer

- Adapter nhận tường minh `width`, `height`, `fps`, `num_frames`, `camera_motion` từ Binder; không tự suy ra preset tỷ lệ hoặc tự tính frame.
- Camera enum: `none`, `zoom-in`, `zoom-out`, `pan-left`, `pan-right`; video asset bắt buộc `none`.
- H.264 `libx264` là bắt buộc; không còn MPEG-4 fallback.
- Output video: dimensions đúng storyboard, FPS theo Binder, SAR `1:1`, pixel format `yuv420p`, frame count đúng.
- Renderer gọi `verify_bound_assets()` trước khi tạo output/temp hoặc gọi FFmpeg. Hash mismatch/missing/unreadable asset phải dừng render.
- Trước concat, từng clip được kiểm tra stream signature; không concat nếu codec/dimensions/FPS/SAR/pix_fmt/frame count hoặc audio signature không đồng nhất.

### 3.3 Audio

- `render.audio_required` là boolean, mặc định `true` để tương thích manifest cũ.
- `true`: mỗi shot phải có AAC; dùng audio asset nếu có, nếu không tạo silence hữu hạn. Renderer chuẩn hóa 48 kHz stereo và cho phép sai khác duration tối đa một AAC packet ở kiểm tra từng shot.
- `false`: không tạo audio input/stream; QC không yêu cầu audio stream.
- Dù audio optional, nếu file đầu ra có audio thì full-file FFmpeg decode vẫn kiểm tra khả năng giải mã.

### 3.4 QC — 5 tiêu chí

| Criterion | Kiểm tra | Lỗi điển hình |
|---|---|---|
| `codec` | H.264 video; AAC khi audio_required=true | `missing_video_stream`, `video_codec_mismatch`, `missing_required_audio_stream`, `audio_codec_mismatch` |
| `dimensions_sar` | Width/height đúng; SAR 1:1 | `resolution_mismatch`, `sar_mismatch`, metadata thiếu |
| `duration` | Container và video stream so với normalized timeline; kiểm tra drift giữa hai giá trị | `duration_mismatch`, `container_stream_duration_drift` |
| `pixel_format` | yuv420p | `missing_pixel_format`, `pixel_format_mismatch` |
| `decode_frames` | FFmpeg decode exit 0 và FFprobe decoded frames bằng tổng num_frames | `ffmpeg_decode_failed`, `decoded_frame_count_mismatch` |

- Duration tolerance: **±0.5000s** cho container duration so với `timeline_duration_seconds`, video-stream duration so với cùng chuẩn, và container/video drift.
- Evidence mỗi failure có đủ `criterion`, `reason`, `actual`, `expected`.
- Duration evidence mới ghi rõ measured value, signed deviation, absolute deviation, expected timeline và tolerance. Container/video drift được ghi riêng.
- Asset SHA-256 preflight thuộc Renderer trước FFmpeg; QC không thay thế preflight đó.
- Legacy `run_qc(project)` giữ nguyên; storyboard QC chỉ chạy qua `run_storyboard_qc(project, bound_storyboard)`.

## 4. Bằng chứng kiểm thử & môi trường

### 4.1 Trạng thái hiện tại

| Kiểm chứng | Passed | Failed | Skipped | Trạng thái |
|---|---:|---:|---:|---|
| 05B-1 Binder tests | NOT RUN | NOT RUN | NOT RUN | TESTS ADDED |
| 05B-2 Adapter tests | NOT RUN | NOT RUN | NOT RUN | TESTS ADDED |
| 05B-3 Renderer tests | NOT RUN | NOT RUN | NOT RUN | TESTS ADDED |
| 05B-4 QC tests | NOT RUN | NOT RUN | NOT RUN | TESTS ADDED |
| Full pytest suite | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| FFmpeg/FFprobe smoke | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| Real MP4 render + QC | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| PC acceptance / E2E | NOT RUN | NOT RUN | NOT RUN | NOT RUN |

Không ghi số 0 cho passed/failed/skipped: chưa chạy thì số lượng chưa tồn tại. Không có log pytest hoặc log FFmpeg/FFprobe được đính kèm ở thời điểm lập báo cáo.

### 4.2 Lệnh kiểm chứng chuẩn — chạy từ thư mục `29/`

Unit logic Binder + Adapter:

```bash
python -m pytest tests/test_storyboard.py tests/test_image_motion.py -q
```

Renderer + QC contract tests:

```bash
python -m pytest tests/test_storyboard_renderer.py tests/test_storyboard_qc.py -q
```

Full suite:

```bash
python -m pytest -q
```

Tool preflight trên Windows PowerShell:

```powershell
ffmpeg -version
ffprobe -version
ffmpeg -hide_banner -encoders 2>&1 | Select-String -Pattern "libx264"
```

Khi đã có MP4 đầu ra từ pipeline/runtime:

```powershell
ffprobe -v error -count_frames -show_entries "format=duration:stream=index,codec_type,codec_name,width,height,sample_aspect_ratio,pix_fmt,avg_frame_rate,duration,nb_read_frames" -of json .\path\to\final.mp4
ffmpeg -v error -i .\path\to\final.mp4 -f null -
```

- Lệnh pytest đầu tiên/nhóm thứ hai kiểm tra logic và hợp đồng; các test mock không thay thế render thật.
- Hai lệnh cuối kiểm tra file MP4 thật. Phải lưu nguyên stdout/stderr, exit code, phiên bản công cụ, SHA-256 file MP4 và evidence JSON.
- Sau khi pipeline wiring hoàn tất, cần chạy một fixture cục bộ có assets được hash-bind; sau đó chạy full pytest, render, QC và lưu log. Không tự tạo PASS từ kết quả mock.

### 4.3 Mẫu evidence duration runtime cần lưu

```json
{
  "criterion": "duration",
  "reason": "duration_mismatch",
  "actual": {
    "measured": "5.7500s",
    "deviation": "+0.7500s",
    "absolute_deviation": "0.7500s"
  },
  "expected": {
    "timeline_duration": "5.0000s",
    "tolerance": "+/-0.5000s"
  }
}
```

Ví dụ trên chỉ minh họa cấu trúc, **không phải kết quả đo runtime**. Báo cáo runtime phải ghi actual thực tế của cả container và video stream; đồng thời ghi container/video drift.

## 5. Điểm nối còn mở & rủi ro

| Điểm mở | Chủ phần việc | Điều kiện đóng / exit criteria | Trạng thái |
|---|---|---|---|
| Pipeline wiring | Work29 implementation | Pipeline bind một BoundStoryboard; cùng object/contract được chuyển vào renderer và QC; project state/evidence được persist đúng lifecycle | OPEN |
| Project persistence / approval | Work29 implementation | Artifact, evidence, review/approval và export state có đường đi rõ; không bypass human review | OPEN |
| Real FFmpeg render | Runtime operator trên máy được phép | Fixture cục bộ render thành MP4; tool versions, command, exit code, output SHA và probe JSON được lưu | NOT RUN |
| Runtime QC | Runtime operator + reviewer | 5 criteria đạt; container/video duration và deviation đều trong ±0.5s; FFmpeg decode exit 0; decoded frames đúng | NOT RUN |
| AAC timing | Renderer + QC reviewer | Mỗi clip AAC hợp lệ; per-shot packetization tolerance được kiểm chứng; tổng duration và container/video drift không vượt ngưỡng QC | NOT VERIFIED |
| Commit inventory | Repo maintainer | Chạy git log trên local clone và bổ sung đủ full SHA cho toàn bộ 23 commits; phân loại code/test/arch/log | PARTIAL / NOT VERIFIED |

**Rủi ro trọng yếu:**
1. Renderer và QC hiện là entrypoint riêng, chưa được pipeline gọi nối tiếp với cùng BoundStoryboard. Không thể tuyên bố full workflow hoạt động.
2. AAC có packetization duration; renderer hiện giới hạn sai số per-shot ở một AAC packet, nhưng final container/video duration vẫn phải được QC độc lập.
3. FFprobe frame count đúng không đủ chứng minh file decode được; QC phải giữ FFmpeg full-file decode. Test “decode thất bại dù frame count đúng” đã được thêm nhưng chưa chạy.
4. `verify_bound_assets()` là pre-render integrity gate; không được bỏ qua hoặc chuyển xuống sau lệnh FFmpeg.
5. Kiểm tra concat stream signature là gate trước concat; runtime chưa xác nhận behavior với FFmpeg build thật.

## 6. Hướng dẫn bàn giao & Gate tiếp theo

### Gate 05B-5

- [x] Source/test trace 05B-3/05B-4 và duration deviation update được ghi lại.
- [x] Runtime status giữ `NOT RUN`.
- [x] No paid provider / no Core-MCP / no PC runtime / no release.
- [ ] Full commit inventory đủ 33 SHA: cần local `git log` để hoàn tất các hash còn thiếu.
- [ ] Pipeline wiring chưa làm; là công việc tiếp theo, không thuộc trạng thái hoàn tất 05B-5.
- [ ] Runtime acceptance chưa mở.

### Gate tiếp theo đề xuất

**05B-6 — Pipeline Wiring & Offline Runtime Readiness**, chỉ triển khai trên nhánh hiện tại:
1. Wire Binder → Storyboard Renderer → Storyboard QC bằng cùng BoundStoryboard.
2. Giữ nguyên legacy renderer/QC path.
3. Đảm bảo asset integrity preflight trước FFmpeg, concat gate trước concat, QC sau render.
4. Persist trạng thái/evidence và không cho export nếu QC chưa đạt / chưa được người dùng duyệt.
5. Chỉ khi có PC/runtime authorization mới chạy lệnh trên máy; không bật provider trả phí, Core, MCP hoặc release.

**Gate 05B-5 handoff status:** `SOURCE_HANDOFF_DRAFTED` · `COMMIT_INVENTORY_PARTIAL` · `PIPELINE_WIRING_OPEN` · `NO_RUNTIME_PASS` · `NO_RELEASE`.


## Addendum — 05B-6 Pipeline Wiring source update (2026-12-18)
The original 05B-5 handoff recorded Pipeline wiring as OPEN. Source-level wiring has since been added; this addendum supersedes that specific status but does not change runtime status.

- New entrypoint: `run_bound_storyboard_pipeline(project, storyboard, output_dir)` in `29/src/video_studio/pipeline.py`.
- The caller binds once. The exact same immutable `BoundStoryboard` instance is passed to `render_storyboard` and `run_storyboard_qc`; no downstream reconstruction of timeline, frame count, dimensions, FPS, hashes, or audio policy.
- The new path is opt-in and validates project ID. Legacy `run_render`, `run_quality_gate`, and `run_offline_e2e` remain unchanged.
- Renderer preflight remains first; asset-integrity failure now has structured `criterion=asset_integrity`, `reason`, `actual`, `expected`. QC is not called after render failure.
- Tests added for object identity, audio_required true/false, project mismatch, render failure short-circuit, and structured asset-integrity evidence.
- Source/test commits: `fe3e4d5bd88630d349e76c68491b04a2707fa9da` (code); `b767a8eb31cb557b6a881465018174e77cbb6010` (test); `5a7ea7a745dcb47a04740661504d95cb52451107` (code); `38db48ae0df324f2e0c03f5d366d5220611214fe` (test); `552806ec6c3323666ff7e8be264b1a87c51ac6ac` (architecture); `b85f7b9539490d8ade89f8b9fe4d5298946b1b8c` (build log).
- Current branch compare after this addendum commit: expected `ahead 33 / behind 0` against the same baseline. Confirm with Git compare after commit.
- Runtime remains `NOT RUN`: no pytest counts, no ffmpeg/ffprobe smoke, no MP4 E2E, no negative runtime log, no PC acceptance.
- Next gate: authorized offline runtime validation only after the user explicitly authorizes execution on a suitable machine. No paid providers, Core/MCP, or release.

Updated status: `PIPELINE_WIRING_SOURCE_DONE` · `TESTS_ADDED_NOT_RUN` · `RUNTIME_NOT_RUN` · `NO_RUNTIME_PASS` · `NO_RELEASE`.


## Addendum — 05B-7 Pipeline Contract Audit & Test Hardening (2026-12-18)

05B-7 source audit and hardening have been added on the existing Work29 branch. This addendum supersedes the earlier 05B-6-only wiring status, but it does not represent executed tests or runtime acceptance.

- Dual path: the opt-in Slice-05B entrypoint remains separate; legacy run_render/run_quality_gate/run_offline_e2e/run_qc signatures and brief-duration semantics are preserved.
- Evidence compatibility: project.evidence remains a list for legacy consumers. A structured bound_storyboard_pipeline_result event adds binding/render/qc namespaces without changing the historical container type.
- Binding summary: records BOUND status, project identity, normalized timeline duration, expected frame count, audio_required, and bound asset count.
- Render summary: records COMPLETED/FAILED/BLOCKED/NOT_STARTED, run_id, output_dir, output path, and temp cleanup policy.
- QC summary: records PASSED/FAILED/NOT_RUN, qc_passed, actual, expected, and the original failures. Each failure is retained with criterion/reason/actual/expected.
- Run isolation: UUID per run and unique render-<run_id>.mp4 final path. No project_id or shot_id is used to construct renderer output/temp paths. Previous successful MP4s are not overwritten or reused by later runs.
- Cleanup policy: TemporaryDirectory removes intermediate clips/concat list on success and failure; successful final MP4 remains; partial final MP4 is deleted on failure. Bound source assets are not modified.
- Fail-closed tests added: post-bind hash mutation stops before FFmpeg/FFprobe tool lookup and QC; render failure short-circuits QC; QC failure is represented separately from render failure.
- Legacy tests added: old entrypoint signatures/evidence shape remain intact and legacy QC still compares against project.brief.duration_seconds.
- Other tests added: same-object handoff; audio_required true/false/default true; complete four-field QC failures; unique output per run; cleanup on success/failure; path-safe output despite unsafe project_id.

### 05B-7 source trace

| Type | Commit |
|---|---|
| Pipeline code | 6cdefb0fe0f619bee4b982d2d04b8b9bc0d6d161 |
| Renderer code | db162ba755e385b3bb43e24a62d0034b44d9b817 |
| Renderer correction | a009af105d5890c0e57b413a68d24872efe62c9e |
| Pipeline tests | dba263c0a37f4cc911e9253bb542c22e5ba8c4ee |
| Renderer tests | b19ba4cf1ec9c0848eba15cf9fdc4cd221ce360e |
| QC tests | 4f4f85c1d6c40eafbf1eb5075136bed04c2fd7f7 |
| Pipeline QC failure test | b3608b9e4a7b2da0cb3cf50a4bbe0c21c5b34eef |
| Binder audio-default test | b218a2616e8deec5d029f0fcb3b9077c6156ff46 |
| Architecture | 53b52e5fc19ba9c36f0bba16e516b62055e272bc |
| Build Log | 44e3d9787f5bf5706cba2d13f4af66f8b32badbc |

### Acceptance status

- SOURCE: `05B-7_SOURCE_HARDENED`.
- TESTS: added, **NOT RUN**. No passed/failed/skipped counts are available.
- RUNTIME: `NOT RUN`; no FFmpeg/FFprobe smoke, MP4 E2E, or negative runtime result.
- BRANCH: source changes target only `work/29-hqtt-ai-video-studio`; final ahead/behind comparison is pending in this addendum's verification pass.
- PROVIDERS / CORE / MCP / PC / RELEASE: not enabled or executed.
- VERDICT: `NO_RUNTIME_PASS` · `NO_RELEASE` · runtime authorization remains closed.

Runtime commands and execution authorization remain separate from this source-level handoff. Do not treat mocked tests as FFmpeg runtime evidence.

- Follow-up stale-output guard: before each bound render, clear the active final_video artifact pointer. Historical successful files are not deleted, but a failed new run cannot accidentally leave the previous MP4 eligible for QC/export. Test added; NOT RUN. Commits: 73d2ceb0a9f57893aad437b25ca5039431a30d6f (code); 4e3bed652688ad2f76cf26000eac263aed2ecfeb (test).

- Final output-directory failure guard: destination mkdir is inside the renderer's fail-closed block, so filesystem errors are captured with run_id/output_dir/temp policy and propagated; a test was added. Commits: `3d181c45a89b95c2684d6891ef1abd0c05ded1d8` (code); `ef111586a0b3a05049a108c766499cf1b5184418` (test). NOT RUN.

- Final Git boundary verification: branch `work/29-hqtt-ai-video-studio` compared with baseline `2f9f28c7e46efff3fe51ef44964ddbeb83ae2ae5`: branch comparison confirms the feature branch remains ahead of the same baseline with no behind commits; the exact current count is checked separately from this handoff. This is Git metadata, not runtime evidence. All Work29 changes are on the feature branch; no write/merge to main was performed. This confirms branch separation only, not runtime acceptance.


### Addendum — bounded subprocess execution and runtime preparation alignment

- Central command timeout default is `COMMAND_TIMEOUT_SECONDS=300`. Renderer, Image Motion Adapter, and QC use the shared bounded process runner; no automatic retry.
- Timeout in local tool-capability preflight maps to `BLOCKED`; timeout during render/concat maps to `FAILED`; QC probe/decode timeout remains a QC failure. Process-tree termination is best-effort and target Windows verification remains pending.
- Smoke profile is `1920x1080, 12fps, 5s, 60 frames`; this does not change the general 24fps release profile.
- Canonical runtime evidence root is external to checkout: `<acceptance_root>/artifacts/w29_runtime/<run_id>/`, with `input/`, `output/`, and `logs/`. No parallel `runtime-evidence/` root.
- The earlier runtime slip is invalidated by the HEAD change. Replacement `AUTH-W29-05B-RT-002` is still pending; no runtime is authorized.
- Tests are added but NOT RUN. Runner/verifier implementation and target-machine preflight remain pending. `HOLD` · `RUNTIME_NOT_RUN` · `NO_RELEASE`.

- Runtime runner and verifier source have been added under `29/tools/`; they are not executed. Runner records all three time contracts independently. Verifier checks both negative event layers and independent smoke metadata/decode. Stable manifest builder source is now added at `29/tools/build_stable_manifest.py`; tests are added but NOT RUN. The manifest excludes itself and its separate hash file and is not a digital signature.

- Read-only preflight (`preflight_runtime.py`), JUnit parser (`verify_junit.py`), and post-run Git boundary verifier (`verify_git_boundary.py`) are added. Preflight has not been run on the target PC; it records whole-repo dirty status and main ref snapshots outside the checkout.
- The runtime runner enforces a pending Owner approval file with exact HEAD, branch, machine, evidence-root, allowlist/denylist, and time window. No valid authorization file has been supplied; runtime remains closed.

- RT-002 is bound to the successful preflight JSON path and SHA-256; the runner independently rechecks local branch/HEAD/clean status before creating a run directory, and checks approval/preflight hashes and time window after the run. No approved RT-002 or target-PC preflight exists yet.
