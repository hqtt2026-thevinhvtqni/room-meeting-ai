# Work 29 — Architecture Baseline

## 1. End-to-end flow
User brief -> Project Planner -> Storyboard/Shot List -> Asset Registry -> Provider Router -> Shot Generation Jobs -> Voice/Audio -> Render/Compose -> Quality Gate -> Review/Approval -> Export + Evidence.

## 2. Components
- **Project API / orchestration:** validates briefs, owns lifecycle and job state.
- **Planner:** turns brief into typed project spec and shot list; deterministic schema validation.
- **Asset Registry:** versioned references to character sheets, brand assets, product images, voice settings, and rights/consent metadata.
- **Provider Router:** selects a capability-compatible adapter based on availability, cost ceiling, duration, ratio, and quality requirements.
- **Video Adapter:** text-to-video, image-to-video, reference/character control when supported.
- **Voice Adapter:** text-to-speech or provider-native audio.
- **Renderer:** FFmpeg-based composition for clips, narration, music, captions, logo, transitions, and output formats.
- **Quality Gate:** technical validation plus checklist for visual/brand/legal review.
- **Evidence Store:** project manifest, provider task IDs, sanitized logs, timings, cost estimate/actual, output checksums, test reports.

## 3. ROOM-HOP boundary
AI agent -> MCP :8020 -> Core :8000 (single source of truth) -> Workspace :8010. Dashboard :3000 is render-only. The Sandbox is the build zone, not canonical runtime. The video system must not write to Core storage or provider credentials directly. Any eventual MCP tools must call a Core application service through the existing authorized boundary.

## 4. Suggested MCP capability groups
- project_create
- project_get
- project_plan
- asset_register
- generation_submit
- generation_status
- render_submit
- quality_check
- artifact_list
- cost_estimate
All inputs must be schema-validated. Long-running jobs return job IDs and explicit states; do not hold a request open while a provider renders.

## 5. Job lifecycle
DRAFT -> PLANNED -> GENERATING -> RENDERING -> QC_PENDING -> READY_FOR_REVIEW -> APPROVED -> EXPORTED.
Failure states: BLOCKED, FAILED, CANCELED. Retry only transient failures, with bounded attempts and idempotency keys. A blocked job must preserve evidence and explain the missing dependency.

## 6. Provider adapter contract
Each adapter declares capabilities and constraints, validates inputs, submits a task, polls/receives status, normalizes output references, reports provider task IDs, and emits sanitized errors. Secrets are injected from environment/secret store and never serialized into project manifests.

## 7. Cost and safety controls
- Default tests use mock providers; no credits consumed.
- Require explicit project-level opt-in before real generation.
- Set max shots, max duration, resolution, and spend ceiling.
- Estimate before submission and stop if ceiling would be exceeded.
- Record source/consent metadata for real people, voices, logos, and copyrighted assets.
- Require human approval before publication or customer-facing use.

## 8. MVP sequence
A. Contract and project manifest.
B. Mock provider + deterministic planner.
C. Render pipeline and technical QC.
D. Automated tests and one self-contained E2E using generated fixtures.
E. Optional provider adapter (Runway first candidate) behind explicit configuration.
F. ROOM-HOP Core/MCP integration only after contracts and local E2E pass.

## 9. Provider research
Runway documents official MCP integration at https://help.runwayml.com/hc/en-us/articles/51931843164691-Connecting-to-Runway-MCP and developer APIs at https://docs.dev.runwayml.com/. Video generation consumes provider credits; verify current model availability, terms, pricing, and account access before enabling. Kling is a possible alternate provider via its developer API.


## 10. Provider contract implementation baseline (2026-12-18)
The code contract in `src/video_studio/provider.py` defines:
- `ProviderCapabilities`: declared generation modes, camera/subject motion support, aspect ratios, duration ceiling, credential/payment flags, and task-polling support.
- `GenerationRequest`: one-shot request with required project/shot identity, prompt, duration, ratio, mode, optional source image/seed, and explicit paid opt-in plus spend ceiling.
- `GenerationEstimate`: normalized estimated credits and assumptions; estimates are not charges.
- `ProviderTask` / `ProviderTaskState`: normalized task identity, lifecycle, output reference, retryability, and non-secret metadata.
- `ProviderError`: stable error code and retryability metadata.

Compatibility rule: the existing synchronous `VideoProvider.generate_shot(...)` interface remains available to the offline mock pipeline. The richer request/task objects are a contract baseline for future adapters; they do not imply that Runway, Kling, ComfyUI, or Wan is connected.

Security rule: adapters must not serialize credentials into project manifests, task metadata, evidence, or logs. A provider marked paid or credential-dependent remains disabled unless project-level opt-in, a positive spend ceiling, and external configuration are all present.


## 11. Offline FFmpeg image-motion adapter
`src/video_studio/image_motion.py` provides a local-only still-image renderer:
- Camera moves: zoom-in, zoom-out, pan-left, pan-right, static.
- Ratios: 9:16, 16:9, 1:1, 4:5.
- The original adapter draft used an MPEG-4 fallback; Slice 05B-2 removed that fallback. The current Slice-05B adapter accepts only H.264 `libx264` and fails closed when unavailable.
- The Slice-05B adapter verifies H.264, explicit dimensions/FPS, exact decoded frame count, SAR 1:1, and yuv420p; output includes SHA-256 and a JSON sidecar manifest.
- No provider credentials, network calls, paid credits, or subject-motion synthesis.

Important semantic boundary: this adapter creates camera motion over a still image. It must not be described as AI subject animation or image-to-video generation that changes the subject. The Mê prototype remains preserved as an isolated source snapshot; this adapter is a selective, independently testable implementation in the Work 29 package.


## 12. Slice 05 storyboard and asset binder baseline (2026-12-18)
`src/video_studio/storyboard.py` introduces a strict schema-v1.0 parser/binder:
- Exactly one `primary_asset` object per shot; accepted primary types are image/video.
- Local paths are resolved under the configured asset root; path traversal and missing files fail closed.
- SHA-256 is calculated for each primary/audio asset; an optional declared digest must match.
- Render dimensions are explicit and must match the selected aspect ratio; fps is constrained to 12–30; codecs are fixed to H.264/AAC.
- Camera motion is a fixed enum. Video primary assets require `camera_motion=none`; image shots require positive duration and valid frame production.
- `audio_asset` is a nullable typed audio reference. Supported audio extensions are WAV/MP3/M4A/AAC/FLAC.
- v1.0 currently accepts cut-only timeline accounting. Fade is explicitly rejected until an overlap-aware renderer exists, preventing hidden duration drift.
- Brief duration must equal the sum of shot durations for cut transitions.

This binder is not yet wired to `pipeline.py`, `renderer.py`, `project_store.py`, or QC. It does not generate subtitles, render real assets, or persist project state. Tests were added but NOT RUN; no runtime PASS is claimed.


## 13. Slice 05B-1 frame normalization and asset integrity
- Frame normalization uses one policy: `Decimal(str(duration_seconds)) × fps` rounded to the nearest integer with `ROUND_HALF_UP`. Each bound shot stores `num_frames` and `effective_duration_seconds = num_frames / fps`; the bound timeline duration is the sum of effective shot durations.
- Schema-v1.0 brief-duration compatibility remains strict against the sum of declared shot durations. The normalized timeline duration is a separate renderer/QC reference and must not silently rewrite the brief.
- Asset SHA-256 is streamed in chunks. `verify_bound_assets` re-hashes primary and optional audio assets immediately before render and rejects missing or changed files.
- `render.audio_required` is a boolean contract flag (default `true` for existing manifests); consumers may allow a video-only output only when it is explicitly `false`.
- Tests were added for NaN/Infinity/zero/negative duration, invalid fps, frame normalization, chunked hash equivalence, pre-render mutation detection, and audio-required validation. Tests are NOT RUN; no runtime PASS is claimed.


## 14. Slice 05B-2 Binder-to-image-motion adapter contract
- `CameraMotion` is the shared string enum used by Binder and the local image-motion adapter: `none`, `zoom-in`, `zoom-out`, `pan-left`, and `pan-right`. Unknown values and spelling variants fail closed; no implicit fallback is allowed.
- The adapter no longer owns an aspect-ratio preset table. Its input contract requires explicit `width`, `height`, `fps`, and `num_frames` supplied from `BoundStoryboard` / `BoundShot`.
- Output is capped by `-frames:v num_frames`; the filter uses the supplied FPS and explicit dimensions, sets `SAR=1:1`, and requests `yuv420p`. Pan/zoom expressions are bounded to the available crop region.
- The adapter accepts only the H.264 `libx264` encoder. The prior MPEG-4 fallback was removed because it would violate the Binder/QC H.264 contract.
- Adapter FFprobe verification checks H.264, dimensions, FPS, exact decoded frame count, SAR, and pixel format before writing its manifest. This is adapter-local verification, not a substitute for full project QC.
- Tests added for enum consistency, geometry/FPS/frame input validation, one-frame safety, H.264-only behavior, and explicit geometry. Tests are NOT RUN; no runtime PASS is claimed.
- The adapter is still not wired into `renderer.py` or `pipeline.py`. `verify_bound_assets` is not yet invoked by a render entrypoint; that mandatory gate belongs to 05B-3.


## 15. Slice 05B-3 bound-asset renderer and safe concat
`src/video_studio/storyboard_renderer.py` adds a separate Slice-05B entrypoint; the legacy fixture renderer is preserved.
- The first render operation is `verify_bound_assets()`. Missing/unreadable/hash-changed bound assets fail before output-directory creation, temporary-file creation, or FFmpeg invocation; the project receives structured failure evidence.
- Each shot is rendered in a unique per-run temporary directory. Image shots use the shared image-motion adapter with Binder dimensions/FPS/`num_frames`; video shots are normalized to the same dimensions, FPS, H.264, SAR 1:1, and yuv420p. Short video sources fail by exact decoded-frame verification rather than silently looping.
- When `audio_required=true`, every shot gets its own AAC stream. A bound audio asset is padded/trimmed to that shot's normalized duration; otherwise a finite stereo silence source is used. AAC is normalized to 48 kHz, two channels, stereo. The implementation checks the resulting audio stream and allows only one AAC packet of duration tolerance for encoder packetization.
- When `audio_required=false`, no audio input or audio stream is created.
- Before concat, each clip is probed and checked for one H.264 video stream, expected dimensions/FPS/SAR/pixel format/frame count, and the required AAC stream parameters. A stream-signature comparison rejects mismatched clips before the concat process starts.
- Concat runs only after all shot checks pass, with a per-run concat list and stream copy. Intermediate clips/manifests/list are isolated and removed with the temporary directory. The final evidence is explicitly `render_complete_pending_qc` with `qc_status=NOT_RUN`; it is not a QC PASS.
- `render_storyboard()` is a new standalone entrypoint. It is not yet wired into `pipeline.py` or the existing project persistence path. Runtime tests and a real MP4 render remain NOT RUN.


## 16. Slice 05B-4 storyboard QC and evidence contract
`qc.run_storyboard_qc(project, bound_storyboard)` is the explicit QC entrypoint for Slice 05B; it does not infer mode or expected values from the legacy brief.
- It evaluates five criteria: `codec`, `dimensions_sar`, `duration`, `pixel_format`, and `decode_frames`.
- Every failure is a structured object with `criterion`, `reason`, `actual`, and `expected`. Missing metadata, invalid/N/A values, ffprobe execution/parse errors, and ffmpeg decode errors are failures, never implicit PASS.
- Codec contract: at least one H.264 video stream; AAC audio is mandatory only when `BoundStoryboard.audio_required` is true. If optional audio exists, the full-file FFmpeg decode still validates that stream.
- Geometry contract: exact bound width/height and SAR 1:1. Pixel format is exactly yuv420p.
- Duration expected is `BoundStoryboard.timeline_duration_seconds`; both container and video stream duration are checked with 0.5-second tolerance, and container/video drift is checked separately.
- Decode contract: FFmpeg must exit 0 and FFprobe `-count_frames` must report exactly `sum(shot.num_frames)` decoded video frames.
- On complete pass, evidence includes `qc_passed=true`, empty failures, and verified measured values; state becomes READY_FOR_REVIEW. Any failure records the full failure list and sets FAILED.
- Duration evidence records container and video-stream measurements, signed and absolute deviation from `timeline_duration_seconds`, container/video drift, and the explicit 0.5-second tolerance. This is source-level evidence design; runtime values remain NOT RUN until FFprobe/FFmpeg execute on a trusted machine.
- Legacy `run_qc(project)` remains unchanged. Pipeline dispatch/wiring of the bound storyboard entrypoint is intentionally a later integration task; runtime tests remain NOT RUN.


## 05B-6 — BoundStoryboard Pipeline Wiring (source-only)
- New opt-in entrypoint: `run_bound_storyboard_pipeline(project, storyboard, output_dir)` in `pipeline.py`.
- Caller binds once with `bind_storyboard(...)`; this entrypoint receives the immutable `BoundStoryboard` and passes the exact same object to `render_storyboard(project, storyboard, output_dir)` and then `run_storyboard_qc(project, storyboard)`. It does not re-bind or reconstruct dimensions, FPS, frame counts, timeline, asset hashes, or audio policy.
- Project ID must equal `BoundStoryboard.project_id`; entrypoint accepts only DRAFT/PLANNED. Legacy `run_render`, `run_quality_gate`, and `run_offline_e2e` remain unchanged.
- Renderer still performs `verify_bound_assets()` before FFmpeg/tool lookup/output/temp creation. Asset-integrity failure evidence now includes `criterion=asset_integrity`, `reason`, `actual`, and `expected`; render failure prevents QC from running.
- Renderer BLOCKED state is preserved for missing local FFmpeg/FFprobe; render/asset/concat failures remain FAILED. QC failure sets FAILED; QC pass transitions to READY_FOR_REVIEW.
- Tests added for exact object identity across renderer/QC, both audio_required modes, project-ID mismatch, and no-QC-after-render-failure. Renderer test asserts complete asset-integrity evidence.
- NOT RUN: pytest, FFmpeg/FFprobe smoke, real Bind→Render→Concat→QC, negative runtime scenario, PC acceptance. This wiring is source-level only and does not establish runtime readiness.

## 05B-7 — Pipeline contract audit and test hardening (source-only, 2026-12-18)
- Dual-path boundary: run_bound_storyboard_pipeline(project, bound_storyboard, output_dir) remains the explicit Slice-05B entrypoint. Legacy run_render, run_quality_gate, run_offline_e2e, and run_qc(project) retain their prior signatures and brief-duration semantics.
- One contract per run: the same immutable BoundStoryboard instance is passed to Renderer and QC. audio_required, normalized timeline duration, asset hashes, geometry/FPS, and expected frame count are not reconstructed downstream.
- Evidence compatibility: VideoProject.evidence remains its historical append-only list. Slice-05B appends one additional bound_storyboard_pipeline_result event with binding, render, and qc namespaces; this avoids a breaking conversion of legacy evidence from list to dict.
- QC namespace carries status, qc_passed, actual, expected, and the original failures list. Every QC failure remains a four-field object: criterion, reason, actual, expected.
- Run isolation: every render receives a fresh UUID run_id and a unique render-<run_id>.mp4 destination. The project ID and manifest-controlled shot IDs are not used to construct output paths. This prevents a prior run's final MP4 from being overwritten or mistaken for the current run.
- Temporary resource policy: per-run TemporaryDirectory is removed on both success and failure. A successful final MP4 is retained. A partial final output is removed on failure. The render evidence records run_id, output_dir, and temp_policy; original bound assets are read-only inputs and are never modified by the renderer.
- Fail-closed short circuit: asset SHA-256 failure occurs before tool lookup/output/temp creation; Pipeline records render failure and qc.status=NOT_RUN, and never invokes QC. Render failure similarly prevents QC. QC failure is separately represented when render completed.
- Tests added for actual asset-mutation short circuit, same-object handoff, audio_required true/false and default-true compatibility, legacy entrypoint/evidence compatibility, legacy QC use of brief.duration_seconds, QC-failure separation, four-field QC failure schema, unique output paths, path-safe project identifiers, and success/failure temp cleanup.
- Source audit and tests are source-level only. No pytest, FFmpeg/FFprobe, MP4 E2E, PC acceptance, paid provider, Core/MCP integration, or release has been executed or enabled.
- Status: 05B-7_SOURCE_HARDENED · TESTS_ADDED_NOT_RUN · RUNTIME_NOT_RUN · NO_RUNTIME_PASS · NO_RELEASE.
- Additional stale-output guard: each Slice-05B render clears the active final_video artifact pointer before preflight; a prior successful file remains on disk but cannot be consumed by QC/export for a failed new run. A new successful run installs only its UUID-scoped output path.


### Subprocess timeout and runtime evidence boundary

- Local FFmpeg/FFprobe subprocesses in Slice 05B Renderer, Image Motion Adapter, and QC use the shared `process_runner.run_command` with `COMMAND_TIMEOUT_SECONDS=300` by default.
- The runner starts a process group on POSIX and a process group on Windows; timeout cleanup kills the POSIX process group or invokes Windows `taskkill /T /F`, with direct-child kill fallback. Cleanup is best-effort and must be verified on the target Windows host.
- Tool-capability preflight timeout is represented as `render_blocked` / `JobState.BLOCKED`; shot render/concat timeout is `render_failed` / `JobState.FAILED`; QC probe/decode timeout is a structured QC failure. No automatic retry is performed.
- Timeout defaults and evidence root are centralized: `COMMAND_TIMEOUT_SECONDS=300`; runtime artifacts belong outside the Git checkout at `<acceptance_root>/artifacts/w29_runtime/<run_id>/`. Do not create runtime evidence under the checkout because it contaminates the whole-repository dirty-tree preflight.
- Smoke-only contract: `1920x1080`, `12fps`, one 5-second shot, 60 expected frames. This is not a change to the general 24fps release profile.
- Source and tests are not runtime evidence. Target-machine tests and process-tree cleanup remain unverified until separately authorized and executed.

- The offline runtime runner writes `runner.json`, `bound-storyboard.json`, `project-evidence.json`, `project-state.json`, and `processes.jsonl`; the verifier checks the original failure event plus pipeline summary for the intentional asset-hash negative case, and independently probes/decodes smoke MP4s. Both are source-only until runtime authorization.
- Timeout configuration may be overridden with `W29_SUBPROCESS_TIMEOUT_SECONDS`; default remains 300 seconds. Set `W29_PROCESS_LOG` to capture each subprocess command, timestamps, elapsed time, exit/timeout status, stdout, and stderr.

- Runtime support tools are isolated under `29/tools/`: read-only preflight, owner-authorization-gated runner, two-layer evidence verifier, JUnit parser, stable manifest builder, and post-run Git boundary verifier. All evidence roots are external to the checkout; these scripts are not executed as part of source build.

- Runtime authorization is hash-bound to a successful preflight snapshot and rechecked against the actual local branch/HEAD/clean tree before execution. After each run, both preflight and authorization hashes plus the validity window are rechecked. The runner cannot start without RT-002 Owner approval and a successful preflight record.

- Runtime evidence verification has two independent layers: original Renderer/QC events and the namespaced pipeline summary. The summary requires binding/render/qc namespaces. Structural evidence gaps map to BLOCKED; they cannot be accepted as intentional negative tests.
- Smoke FPS is parameterized at runner level with a default of 12.0 and validated against the actual BoundStoryboard and ffprobe avg_frame_rate. Smoke A requires AAC; Smoke B with no audio asset requires no audio stream.
