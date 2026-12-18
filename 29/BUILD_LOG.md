# Work 29 — Build Log

## 2026-10-12 — Initial design baseline
- DONE: Confirmed Work 29 did not exist in the Sandbox Works listing before creation.
- DONE: Created Sandbox Work 29 as HQTT-AI-VIDEO-STUDIO using registered ROOM-HOP identity `xu`.
- DONE: Read ROOM-HOP context and confirmed Core :8000 is the single source of truth, MCP :8020 is the agent boundary, Workspace :8010 is separate, Dashboard :3000 is render-only, and Sandbox is the build zone.
- DONE: Drafted README, architecture, acceptance criteria, and this log.
- Evidence: tool response returned `status=ok`, `work_id=29`, `authorization=ALLOW: xu is a registered ROOM HOP member`.
- NOT DONE: No source code, runtime tests, rendering, provider calls, or ROOM-HOP integration have been executed yet.
- Status: IN PROGRESS. No PASS claim for implementation.

## 2026-10-26 — GitHub bootstrap and source sync
- DONE: Created branch `work/29-hqtt-ai-video-studio` from `main`; `main` was not modified.
- DONE: Published Work 29 project baseline files under `29/` including README, architecture, acceptance criteria, project specification, Python configuration, source, tests, validation script, and historical evidence.
- DONE: Published Magnific v5 source under `29/04_CODE/magnific-v5/` and source-ingest evidence under `29/06_EVIDENCE/MAGNIFIC_V5_SOURCE_INGEST_20261026.md`.
- VERIFIED: GitHub fetch returned the branch's `manual_clipboard.py` and ingest evidence; branch search returned `work/29-hqtt-ai-video-studio`.
- NOT VERIFIED: No runtime validation was executed as part of this GitHub sync. Historical validation artifacts dated 2026-10-23 are preserved as historical evidence only.
- Governance: Work 29 remains IN PROGRESS; Magnific v5 runtime G1-G4 remain NOT VERIFIED by this sync; G5 remains BLOCKED pending integration with real Core. No release claim.


## 2026-12-18 — Provider contract foundation
- VERIFIED: Branch `work/29-hqtt-ai-video-studio` exists; `main` was not targeted.
- DONE: Expanded `src/video_studio/provider.py` with provider-neutral capabilities, validated generation request, cost estimate, normalized task state/result metadata, and stable retry-aware provider errors.
- DONE: Preserved compatibility with the existing synchronous `VideoProvider.generate_shot(...)` mock pipeline interface.
- DONE: Added `tests/test_provider_contract.py` for request validation, paid opt-in/spend ceiling, capability validation, estimate/task normalization, and provider error metadata.
- DONE: Documented the contract baseline and credential/spend safety rules in `ARCHITECTURE.md`.
- Commits: `96e1f00b31830572578f7a3f2acf27f24be7a9f4`, `0ff45ecb3a7ef88004f64fd0b7f064223df34fed`, `2ccaf3f5abc2bdd39dc2db34a185770ac914fd80`, `c33640be43c6d1adb084abb1db42bf26c9a2c8aa`.
- NOT RUN: Python/pytest and FFmpeg/FFprobe validation were not executed in this session. No runtime PASS is claimed.
- NOT DONE: No live provider, MCP gateway, Core, Workspace, PC runtime, or paid generation was enabled.
- Next: inspect the existing test/validation entrypoint, run offline contract tests when a trusted runtime is available, then design the FFmpeg image-to-video adapter using capability detection and encoder fallback. Wan/ComfyUI remains blocked until its real workflow/API mapping is implemented.
- Status: PROVIDER_CONTRACT_DRAFTED · TESTS_ADDED_NOT_RUN · INTEGRATION_BLOCKED · NO_RELEASE.


## 2026-12-18 — Offline FFmpeg image-motion adapter
- DONE: Added `src/video_studio/image_motion.py` with input validation, 4 output ratios, 5 camera-motion modes, FFmpeg encoder capability detection, H.264-to-MPEG-4 fallback, FFprobe verification, SHA-256, and sidecar manifest.
- DONE: Added `tests/test_image_motion.py` for encoder preference/fallback/fail-closed behavior, ratio coverage, camera filter generation, and invalid camera rejection.
- SAFETY: Local FFmpeg only. No provider API, credentials, MCP registration, or paid credits. Explicitly camera motion over a still image; no subject animation claim.
- NOT RUN: pytest and a real MP4 render have not been executed in a trusted runtime. No runtime PASS is claimed.
- Next: run Work 29 validation entrypoint; if unit tests pass, perform one local fixture render and inspect the MP4/manifest before considering pipeline integration.
- Status: IMAGE_MOTION_ADAPTER_DRAFTED · TESTS_ADDED_NOT_RUN · INTEGRATION_NOT_WIRED · NO_RELEASE.


## 2026-12-18 — Slice 05 storyboard & asset binder draft
- DONE: Added `src/video_studio/storyboard.py` with schema-v1.0 validation, local asset-root confinement, SHA-256 verification, explicit 16:9/9:16/1:1/4:5 render dimensions, H.264/AAC constraints, camera-motion enum, video/no-camera-motion rule, typed optional audio assets, and cut-only timeline accounting.
- DONE: Added `tests/test_storyboard.py` for local hash binding, dimension mismatch, path traversal, missing assets, hash mismatch, video camera-motion rejection, audio typing, fade fail-closed, and duration mismatch.
- SAFETY: No network, provider calls, credentials, paid credits, Core/MCP writes, or PC execution. The binder is a validation/build component only.
- NOT RUN: pytest, FFmpeg rendering, full E2E, QC, and PC validation remain NOT RUN.
- NOT WIRED: Existing `renderer.py` still renders color fixtures; `pipeline.py` does not yet consume bound storyboard assets; persistence and human approval are not implemented.
- Status: SLICE_05_BINDER_DRAFTED · TESTS_ADDED_NOT_RUN · RENDER_INTEGRATION_BLOCKED · NO_RELEASE.


## 2026-12-18 — Slice 05B-1 frame normalization and asset integrity
- DONE: Added deterministic frame normalization with `Decimal` and `ROUND_HALF_UP`; each `BoundShot` now carries `num_frames` and `effective_duration_seconds`, and `BoundStoryboard.timeline_duration_seconds` sums normalized shot durations.
- PRESERVED: Schema-v1.0 `brief.duration_seconds` must still equal the sum of declared shot durations; normalized timeline duration is retained separately for renderer/QC.
- DONE: Replaced whole-file asset hashing with chunked SHA-256 and added `verify_bound_assets` for pre-render revalidation of primary and optional audio assets.
- DONE: Added typed `render.audio_required` (default `true` for compatibility; explicit `false` permits a no-audio project).
- DONE: Added tests for non-finite/non-positive durations, invalid fps, frame normalization, chunked hash equivalence, asset mutation after bind, and audio-required validation.
- NOT RUN: pytest, FFmpeg render, QC, E2E, and PC validation. No runtime PASS is claimed.
- NOT DONE: 05B-2 adapter alignment, 05B-3 real asset rendering, and 05B-4 QC remain pending. No provider/MCP/Core/Workspace/PC actions or paid generation.
- Status: `05B-1_IMPLEMENTED_SOURCE_ONLY` · `TESTS_ADDED_NOT_RUN` · `05B-2_PENDING` · `NO_RUNTIME_PASS` · `NO_RELEASE`.


## 2026-12-18 — Slice 05B-2 Binder-to-adapter alignment
- DONE: Introduced shared `CameraMotion` enum in the Binder contract; adapter consumes the same enum values and rejects unknown/case/underscore aliases.
- DONE: Removed adapter-owned aspect-ratio dimensions. Adapter now requires explicit width, height, fps, and num_frames from the bound storyboard/shot.
- DONE: Adapter requests exactly `num_frames` output frames, uses the Binder FPS, enforces even output dimensions, `SAR=1:1`, and `yuv420p`.
- DONE: Removed MPEG-4 fallback; adapter fails closed unless H.264 `libx264` is available, matching schema/QC codec contract.
- DONE: Added adapter FFprobe checks for H.264, dimensions, frame rate, decoded frame count, SAR, and pixel format; SHA-256 now uses chunked reads.
- DONE: Added unit tests for enum values, frame/geometry validation, single-frame behavior, and H.264-only encoder selection.
- NOT RUN: pytest, FFmpeg rendering, QC, E2E, and PC validation. No runtime PASS is claimed.
- NOT WIRED: `renderer.py` / `pipeline.py` still do not consume `BoundStoryboard`; 05B-3 must invoke `verify_bound_assets` immediately before rendering and record failures in project evidence.
- Status: `05B-2_IMPLEMENTED_SOURCE_ONLY` · `TESTS_ADDED_NOT_RUN` · `05B-3_PENDING` · `NO_RUNTIME_PASS` · `NO_RELEASE`.


## 2026-12-18 — Slice 05B-3 bound-asset rendering and concat preflight
- DONE: Added `src/video_studio/storyboard_renderer.py` as an isolated Slice-05B renderer; legacy fixture rendering remains unchanged.
- DONE: The first operation is `verify_bound_assets()`. Missing, unreadable, or hash-changed assets stop the render before output/temp file creation or FFmpeg invocation and add structured evidence.
- DONE: Image shots delegate to the 05B-2 adapter with explicit Binder width/height/FPS/`num_frames`. Video shots are normalized to the same H.264, dimensions, FPS, SAR 1:1, yuv420p, and exact frame count.
- DONE: With `audio_required=true`, each shot receives its own AAC track from its bound audio asset or a finite silent source; audio is normalized to 48 kHz stereo and padded/trimmed to the shot's normalized duration. With `audio_required=false`, no audio stream is emitted.
- DONE: Added per-shot FFprobe validation and a concat stream-signature gate. Concat is not invoked when stream parameters differ. Intermediate files and concat list are isolated in a unique temporary directory.
- DONE: Final evidence is recorded as `render_complete_pending_qc`, including expected frame count and normalized timeline duration; QC remains `NOT_RUN`.
- DONE: Added `tests/test_storyboard_renderer.py` for stream compatibility, required AAC, finite silence inputs, bound audio inputs, pre-render asset-integrity blocking, temporary cleanup, concat gating, and pending-QC evidence.
- COMMITS: `ffa2da086b06e27b20d50ad11036b1a944b013f4` (renderer), `c994728f53a9a1cf17ecd50af1866c4c6dbfb58f` (tests), `e8214d4fedf52101078f3428f79645d079c4bc6a` (AAC filter mapping correction).
- NOT RUN: pytest, FFmpeg/FFprobe, real MP4 rendering, PC validation, full E2E. No runtime PASS is claimed.
- NOT WIRED: The new `render_storyboard()` entrypoint is not yet connected to `pipeline.py`, project persistence, or 05B-4 QC.
- SAFETY: No provider, network, paid generation, Core/MCP/Workspace integration, PC execution, or release.
- STATUS: `05B-3_IMPLEMENTED_SOURCE_ONLY` · `TESTS_ADDED_NOT_RUN` · `PIPELINE_NOT_WIRED` · `NO_RUNTIME_PASS` · `NO_RELEASE`.
- HARDENING: `202d355cfb393dd964d7e1c2f08b3b54cb1adfc0` uses a SHA-256-derived temporary filename for each shot so manifest-controlled `shot_id` values cannot escape the isolated render directory.


## 2026-12-18 — Slice 05B-4 structured storyboard QC
- DONE: Added `run_storyboard_qc(project, bound_storyboard)` in `src/video_studio/qc.py`, preserving legacy `run_qc(project)` behavior.
- DONE: Implemented five QC criteria: codec, dimensions/SAR, duration, pixel format, and decode/frame count.
- DONE: Every failure includes `criterion`, machine-readable `reason`, `actual`, and `expected`; ffprobe unavailable/nonzero/invalid JSON/missing metadata and ffmpeg decode errors fail closed.
- DONE: H.264 video is mandatory; AAC is mandatory only when `audio_required=true`. Optional existing audio is still covered by full-file decode.
- DONE: Geometry checks exact BoundStoryboard dimensions and SAR 1:1; pixel format requires yuv420p.
- DONE: Slice 05B duration uses `timeline_duration_seconds`, checks container and video-stream duration independently, checks container/video drift, with 0.5s tolerance.
- DONE: Decode requires FFmpeg exit code 0 and FFprobe decoded frame count equal to `sum(shot.num_frames)`.
- DONE: PASS evidence stores verified values and empty failures; any failure stores the full failure list and sets `JobState.FAILED`.
- DONE: Added `tests/test_storyboard_qc.py` for PASS, each of the five criteria's failure modes, decode exit failure, ffprobe failure propagation, and audio_required true/false.
- COMMITS: `598146e3ab99dbc5833d49346a2618e70b860fa3` (QC source), `ffb5600356391220db1a217abc98f69965627dc5` (QC tests).
- NOT RUN: pytest, FFmpeg/FFprobe, real MP4 QC, PC acceptance, and full E2E. No runtime PASS is claimed.
- NOT WIRED: Pipeline does not yet dispatch the BoundStoryboard into this QC entrypoint; 05B-5 integration/handoff remains pending.
- STATUS: `05B-4_IMPLEMENTED_SOURCE_ONLY` · `TESTS_ADDED_NOT_RUN` · `PIPELINE_NOT_WIRED` · `NO_RUNTIME_PASS` · `NO_RELEASE`.


## 2026-12-18 — 05B-4 duration-deviation evidence hardening
- DONE (source only): QC failure evidence now records the measured container/video duration, signed and absolute deviation from `BoundStoryboard.timeline_duration_seconds`, and the explicit +/-0.5s tolerance. Container/video stream drift is recorded separately.
- DONE (source only): Successful QC evidence records container and video-stream deviations plus their measured drift and the configured tolerance.
- DONE: Updated QC tests to assert the measured deviation and tolerance fields.
- COMMITS: `e5591733c3ab672edab9f7ec436266b434cf7d75` (code); `02dafaa9086e2ed56d83e6ce87e2294f16f091cb` (test); `2cc57a93e110d6f7f3f804b22c15099226dfa210` (architecture correction: current H.264-only adapter and duration evidence).
- NOT RUN: pytest, FFmpeg/FFprobe execution, real MP4 render/QC, PC acceptance, and full E2E. No runtime PASS is claimed.
- NOT WIRED: Pipeline still does not bind the storyboard renderer and storyboard QC to the production project lifecycle.
- STATUS: `DURATION_DEVIATION_EVIDENCE_ADDED` · `TESTS_ADDED_NOT_RUN` · `NO_RUNTIME_PASS` · `NO_RELEASE`.


## 2026-12-18 — 05B-6 BoundStoryboard Pipeline Wiring
- DONE (source only): Added opt-in `run_bound_storyboard_pipeline(project, storyboard, output_dir)`. Caller binds once; the exact same BoundStoryboard object is passed to Renderer and QC.
- DONE (source only): Pipeline enforces project_id match and DRAFT/PLANNED entry states; preserves legacy pipeline functions. Renderer failure prevents QC; BLOCKED tool-preflight state is preserved; QC owns final READY_FOR_REVIEW/FAILED transition.
- DONE (source only): Asset-integrity failure evidence now includes `criterion=asset_integrity` plus `reason`, `actual`, and `expected`.
- TESTS ADDED (NOT RUN): `tests/test_pipeline_storyboard.py` covers same-object handoff, `audio_required=True/False`, project ID mismatch, and render-failure short-circuit. Renderer test asserts structured integrity evidence.
- COMMITS: `fe3e4d5bd88630d349e76c68491b04a2707fa9da` (code); `b767a8eb31cb557b6a881465018174e77cbb6010` (test); `5a7ea7a745dcb47a04740661504d95cb52451107` (code); `38db48ae0df324f2e0c03f5d366d5220611214fe` (test); `552806ec6c3323666ff7e8be264b1a87c51ac6ac` (arch).
- NOT RUN: pytest, FFmpeg/FFprobe smoke, real Bind→Render→Concat→QC, negative runtime scenario, PC acceptance, full E2E.
- NOT ENABLED: paid providers, Core, MCP, release. No PC execution.
- STATUS: `PIPELINE_WIRING_SOURCE_DONE` · `TESTS_ADDED_NOT_RUN` · `NO_RUNTIME_PASS` · `NO_RELEASE`.

## 2026-12-18 — 05B-7 Pipeline Contract Audit & Test Hardening
- DONE (source only): Added a namespaced bound_storyboard_pipeline_result evidence event containing binding, render, and qc, while preserving VideoProject.evidence as the legacy append-only list.
- DONE (source only): QC summary records status, qc_passed, actual, expected, and the unchanged four-field failures objects.
- DONE (source only): Renderer now creates a UUID run_id, writes a unique render-<run_id>.mp4, and no longer uses untrusted project/shot IDs in output/temp paths. This prevents stale final-file reuse across runs and path traversal through project IDs.
- DONE (source only): Temporary clips/concat list are always cleaned by TemporaryDirectory; successful final MP4 is retained; partial final MP4 is removed after render/concat failure. Evidence records run/output/temp policy.
- DONE (source only): Pipeline short-circuits QC after bind-asset/render failure and records QC as NOT_RUN; QC failures remain distinct from render failures.
- TESTS ADDED (NOT RUN): legacy entrypoint/evidence compatibility; legacy QC brief-duration semantics; actual post-bind asset mutation stopping before tool lookup/QC; same BoundStoryboard object; both audio modes and default audio_required=True; QC failure branch; complete four-field QC failures; unique per-run outputs; unsafe project ID not affecting output path; temporary cleanup on success/failure.
- COMMITS: 6cdefb0fe0f619bee4b982d2d04b8b9bc0d6d161 (pipeline code); db162ba755e385b3bb43e24a62d0034b44d9b817 (renderer code); a009af105d5890c0e57b413a68d24872efe62c9e (renderer correction); dba263c0a37f4cc911e9253bb542c22e5ba8c4ee (pipeline tests); b19ba4cf1ec9c0848eba15cf9fdc4cd221ce360e (renderer tests); 4f4f85c1d6c40eafbf1eb5075136bed04c2fd7f7 (QC tests); b3608b9e4a7b2da0cb3cf50a4bbe0c21c5b34eef (pipeline QC-failure test); b218a2616e8deec5d029f0fcb3b9077c6156ff46 (Binder default-audio test).
- NOT RUN: pytest, FFmpeg/FFprobe smoke, real MP4 render/QC, negative runtime E2E, PC acceptance, full runtime E2E.
- NOT ENABLED: paid providers, Core, MCP, Workspace integration, PC execution, release.
- STATUS: 05B-7_SOURCE_HARDENED · TESTS_ADDED_NOT_RUN · RUNTIME_NOT_RUN · NO_RUNTIME_PASS · NO_RELEASE.
- Additional stale-output guard (source only): clear the active final_video artifact pointer before each bound render; retain prior files on disk but prevent a failed new run from leaving an old MP4 eligible for QC/export. Added a pipeline test for this behavior. Commits: 73d2ceb0a9f57893aad437b25ca5039431a30d6f (code); 4e3bed652688ad2f76cf26000eac263aed2ecfeb (test). Tests remain NOT RUN.
- Final 05B-7 hardening: output-directory creation failures are now caught as structured render failures with run_id/output_dir/temp policy; added a source test. Commits: `3d181c45a89b95c2684d6891ef1abd0c05ded1d8` (code); `ef111586a0b3a05049a108c766499cf1b5184418` (test). NOT RUN.
- Final Git boundary check: compare against baseline `2f9f28c7e46efff3fe51ef44964ddbeb83ae2ae5` returned branch comparison confirms the feature branch remains ahead of the same baseline with no behind commits; the exact current count is checked separately from this log. This is Git metadata, not runtime evidence. All Work29 commits in that historical checkpoint were on `work/29-hqtt-ai-video-studio`; later timeout/runtime-preparation commits increased the branch head, so current ahead/behind counts must be re-queried during target-machine preflight. No `main` update was performed. This is a Git branch comparison, not runtime evidence.


## Runtime preparation — subprocess timeout hardening

- Added `29/src/video_studio/process_runner.py`: shared subprocess runner with 300-second default timeout, structured `CommandTimeoutError`, POSIX process-group termination, Windows `taskkill /T /F` tree termination, and direct-child fallback.
- Renderer and Image Motion Adapter now route FFmpeg/FFprobe commands through the bounded runner. Renderer records render timeout as `render_failed` with `criterion=render_timeout`, `reason=subprocess_timeout`; Image Motion encoder-discovery timeout is classified as preflight `BLOCKED`.
- Slice-05B QC probe/decode and legacy ffprobe path use the bounded runner. Probe/decode timeout is retained in failure evidence; QC does not pass on timeout.
- Added unit tests for timeout exception, cleanup path, renderer/adapter/QC timeout handling, and preflight BLOCKED classification. **Tests added; NOT RUN.**
- Smoke profile is `1920x1080, 12fps, 5s, 60 frames`; general release profile remains 24fps. Evidence root is external to checkout: `<acceptance_root>/artifacts/w29_runtime/<run_id>/`.
- No runtime, FFmpeg smoke, PC test, provider call, Core/MCP call, merge, or release was performed. Current gate remains `HOLD` / `NO_RELEASE`.

- Added offline runner, verifier, and stable manifest builder source with unit tests: smoke-a, smoke-b, and negative-sha256; verifier validates both original `render_failed` and namespaced pipeline summary. It independently checks MP4 H.264/geometry/12fps/60 frames/duration/audio/decode and preserves three separate duration values. **Tests NOT RUN.**
- Process runner records command/exit/timeout/stdout/stderr to the `W29_PROCESS_LOG` JSONL path supplied by the runtime runner.
- Stable manifest builder: explicit run_id/head_sha/timestamp_utc7, file size and SHA-256, two-pass file stability and inventory checks, symlink/non-regular file rejection, self-exclusion, and separate manifest SHA-256 file. This hash is not a digital signature. Tests NOT RUN.

- Added read-only `preflight_runtime.py` to snapshot whole-repo dirty status, branch/HEAD, local main and origin/main refs, baseline ahead/behind, tool versions, and required entrypoints. It writes only to the external evidence root. Added `verify_git_boundary.py` to compare post-run refs/status with preflight.
- Added `verify_junit.py` to count leaf suites only, reject ambiguous nested aggregate structures, require tests>0, and reconcile test counts/failures/errors/skipped with pytest exit code. Tests added; NOT RUN.
- Added `RUNTIME_PREPARATION.md` with the external evidence-root layout, preflight, Owner authorization gate, execution sequence, manifest, and post-run Git boundary commands. No target-PC preflight has been run.

- RT-002 runner gate was tightened to require a hash-bound successful preflight snapshot and exact target-machine/evidence-root/HEAD. Before any run folder is created it rechecks the local Work29 branch, HEAD, branch ref, and whole-repository clean status; after the run it rechecks the authorization/preflight hashes and time window. Tests added; NOT RUN.
- Intentional negative verifier now checks the post-bind asset SHA actually differs from the Binder SHA, the original render_failed expected contract is exact, the run_id matches the pipeline summary, and QC remains NOT_RUN with no failures.

## Evidence verifier two-layer contract update

- Added event normalization for JSON lists, NDJSON, wrapper objects, single events, keyed events, and legacy nested evidence.
- The verifier now validates the original renderer-level `render_failed` event independently from the `bound_storyboard_pipeline_result` summary.
- The summary must include all three namespaces: `binding`, `render`, and `qc`.
- Current negative runtime mode `negative-sha256` requires `stage` and all four failure fields on the original event, exact asset-integrity criterion/reason/expected contract, summary `render.status=FAILED`, `qc.status=NOT_RUN`, and project state FAILED.
- Missing/empty/malformed evidence, missing raw event, missing summary, missing stage, or missing namespace is BLOCKED, not an intentional negative confirmation.
- Smoke A/B validates summary namespaces and READY_FOR_REVIEW; audio contract is AAC for A and no audio stream for B. FPS is read from the exact BoundStoryboard, with runner default `--fps 12.0`; expected frames remain derived from bound shot frame counts.
- `neg_frame` and `neg_duration` are not current runtime modes. They are QC-level failures and must not be incorrectly represented as Renderer `render_failed` events. Add separate QC-negative contracts only if those test modes are implemented.
- Tests added/updated; NOT RUN. Runtime remains HOLD / NOT AUTHORIZED / NO_RELEASE.

### Negative-test preflight ordering correction

- The `negative-sha256` runner mode no longer invokes `ffmpeg -version` or `ffprobe -version` before the intentional post-bind asset mutation. This preserves the claim that asset-integrity verification rejects the mutated asset before any FFmpeg/FFprobe lookup, output directory creation, or subprocess execution.
- Verifier test fixtures now include the mandatory `binding` namespace and the actual QC decoded-frame evidence / renderer run ID required by the production summary contract.
- A malformed negative summary missing the binding namespace is classified `BLOCKED`, not an intentional negative result.
- Source/tests only; tests remain NOT RUN. No runtime or release authorization.


### Preflight Git ahead/behind correction

- Fixed interpretation of `git rev-list --left-right --count BASELINE...HEAD`: the first count is baseline-only (behind), the second is HEAD-only (ahead). Preflight now maps these correctly to `ahead` and `behind`.
- Preflight readiness now explicitly requires `behind == 0` and a successful compare command.
- Added parser tests for ahead/behind ordering and malformed count output. Tests NOT RUN; runtime remains HOLD.

### Preflight robustness follow-up

- Git subprocess timeout/spawn failures are converted to nonzero command results so preflight can still write a machine-readable `BLOCKED` record instead of exiting before evidence capture.
- HEAD validity now also requires successful `git rev-parse` exit status. A focused test was added; tests NOT RUN.

### Runtime entry main-ref binding

- Before creating a runtime run directory, the runner now re-reads local `main` and `origin/main` and requires exact equality with the two preflight snapshots. Missing or changed refs stop execution. A focused test covers unchanged and changed refs; tests NOT RUN.

### Legacy renderer timeout and verifier integrity hardening

- A repository-wide subprocess scan found one remaining direct FFmpeg invocation in the legacy renderer.py path. It now routes through the shared bounded process_runner, so both legacy and Slice-05B render paths inherit timeout and process-tree cleanup behavior.
- Added focused tests for legacy renderer timeout propagation.
- The independent runtime verifier now fails closed on missing/symlinked run evidence, malformed metadata, output-directory escape, changed authorization/preflight files, and mismatched authorization contract. It checks that the recorded output directory is exactly the current run's output/ folder and binds the preflight main-ref snapshot to the runner's Git context.
- Added verifier tests for missing run evidence, output path escape and authorization hash drift. All tests remain NOT RUN.

### Process runner Popen compatibility correction

- Static API review found `capture_output=True` had been passed to `subprocess.Popen`, which does not accept that keyword. Replaced it with the supported `stdout=PIPE` and `stderr=PIPE` arguments; a focused unit assertion now guards this exact API contract. Tests NOT RUN.
- A full Work29 runtime-source scan also found the legacy `renderer.py` path still called `subprocess.run` directly; it now uses the shared timeout/process-tree runner. Tests NOT RUN.

### Evidence-root and authorization-window hardening

- Stable manifest now rejects a symlinked evidence root, symlinked logs directory, and pre-existing/dangling symlink at manifest/temp/hash artifact paths before writing.
- Runtime verifier rejects a symlinked run root and independently checks that recorded start/finish timestamps fall within the RT-002 timezone-aware validity window. Both smoke and negative verdict paths classify authorization hash/preflight/window failures as BLOCKED.
- Preflight and runtime runner reject symlinked evidence-root arguments before canonicalizing paths.
- Added focused tests for manifest symlink cases, verifier run-root symlink and authorization-window expiry, and preflight evidence-root symlink. Tests NOT RUN.

### Post-run Git boundary verifier hardening

- `verify_git_boundary.py` now rejects symlinked or non-object preflight evidence and returns a machine-readable BLOCKED record for missing/malformed/unsafe input instead of crashing without a verdict.
- Added tests for missing and symlinked preflight inputs. Tests NOT RUN.


### Final source-hardening batch — 2026-12-18

- Added shared anti-symlink path-chain validation and applied it to preflight, runner evidence paths, manifest artifacts, runtime verifier inputs, and Git-boundary output before path resolution.
- Added exact UTC+07:00 authorization timestamp validation and deadline propagation into the bounded subprocess runner. Authorization expiry during an active command terminates the process tree; the runner records a structured BLOCKED event with reason `authorization_expired_mid_run`.
- Added explicit `stability: STABLE` to the manifest and bound the independent evidence verifier to the manifest's run ID, HEAD, root, and SHA-256 sidecar.
- JUnit gate now requires all six hardening testcases to be present and PASS; missing/skipped/failed required cases are BLOCKED.
- Updated test fixtures; tests remain ADDED_NOT_RUN. Runtime remains NOT_RUN / HOLD / NOT AUTHORIZED / NO_RELEASE.
