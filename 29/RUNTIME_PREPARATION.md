# Work 29 — Runtime Preparation & Execution Runbook

**Current gate:** HOLD · NOT AUTHORIZED · RUNTIME_NOT_RUN · NO_RELEASE

This runbook is a source-level procedure. It does not authorize or execute runtime by itself.

## 1. Locked contracts

- General release profile remains 1920×1080, 24 FPS, H.264/AAC, SAR 1:1, yuv420p.
- Smoke A/B profile is 1920×1080, 12 FPS, one 5-second shot, exactly 60 frames, cut transition, camera motion none.
- Smoke A uses audio_required=true and expects one AAC stream (silent AAC when no audio asset is bound).
- Smoke B uses audio_required=false and no bound audio asset; it expects no audio stream.
- The three duration contracts remain separate:
  - VideoBrief.duration_seconds: integer brief input.
  - Binder declared shot-duration sum: sum of raw shot duration_seconds.
  - BoundStoryboard.timeline_duration_seconds: sum of per-shot effective_duration_seconds after frame normalization.
- runner.json stores Brief duration independently; expected_frames and normalized timeline are read from the exact BoundStoryboard used by Renderer and QC.
- Negative case is the intentional post-bind asset SHA-256 mutation. The verifier must confirm both original render_failed (stage + four fields) and bound_storyboard_pipeline_result (render FAILED, qc NOT_RUN, no QC failures).

## 2. Evidence root and file layout

Set one absolute evidence root outside the Git checkout, for example:

`D:\ROOM-HOP-ACCEPTANCE\artifacts\w29_runtime`

Do not create logs under the repository. Do not use a second `runtime-evidence/` root.

Expected run layout:

```text
<W29_EVIDENCE_ROOT>/<run_id>/
  input/
    assets/source.ppm
    storyboard.json
    bound-storyboard.json
  output/
    render-<renderer_run_id>.mp4       # smoke A/B only
  logs/
    runner.json
    project-evidence.json
    project-state.json
    processes.jsonl
    ffprobe.json
    ffmpeg-decode.log
    verifier.json
    manifest.json
    manifest.sha256
```

The intentional negative case must not create the output directory.

## 3. Read-only preflight — no pytest and no render

From the repository root in PowerShell:

```powershell
$Repo = (Get-Location).Path
$EvidenceRoot = "D:\ROOM-HOP-ACCEPTANCE\artifacts\w29_runtime"
python .\29\tools\preflight_runtime.py --repo $Repo --evidence-root $EvidenceRoot
```

Preflight records the full repository working-tree status, current branch/HEAD, local Work29 branch ref, baseline and ahead/behind counts, local main and origin/main snapshots, Python/pytest/FFmpeg/FFprobe versions, and required runner/verifier file presence. It writes outside the checkout under `_preflight/<preflight_id>/logs/preflight.json`.

Stop if verdict is BLOCKED, branch is detached/wrong, HEAD and local Work29 ref differ, either main ref is missing, the whole repo is dirty, required files are absent, or a required tool is unavailable. Preflight does not fetch, switch branches, clean files, modify refs, run pytest, or render.

## 4. Owner authorization — create only after preflight

Create the authorization JSON outside the checkout. The runtime runner refuses to start unless all fields match the current preflight:

- code: `AUTH-W29-05B-RT-002`
- owner: `Vinh`; owner_decision must be `APPROVED`; owner_signature must contain the Owner's approval attestation.
- branch: `work/29-hqtt-ai-video-studio`
- head_sha: exact preflight HEAD.
- preflight_json: exact path to the successful external preflight.json.
- preflight_json_sha256: SHA-256 of that exact preflight.json (compute with Get-FileHash -Algorithm SHA256).
- target_machine: exact preflight target_machine.
- evidence_root: exact absolute W29_EVIDENCE_ROOT.
- valid_from_utc7 and valid_until_utc7: timezone-aware ISO-8601 timestamps enclosing the execution window.
- allowed_modes: only the approved smoke-a, smoke-b, and negative-sha256 modes.
- allowlist must include pytest, synthetic_local_assets, local_ffmpeg_render, local_ffprobe_qc.
- denylist must include paid_provider_calls, core_mcp_calls, main_branch_changes, merge_or_release.

The runner validates the preflight verdict, HEAD, branch, clean tree, target machine, external evidence root, both main-ref snapshots, and behind=0. It binds both preflight JSON and authorization file SHA-256 before reading and rechecks both hashes and the authorization window after each run. It also rechecks the actual local branch, HEAD, and clean whole-repository status immediately before creating the run directory. Both hashes are recorded in runner.json. The owner_signature field is an approval attestation, not a cryptographic signature verifier. A draft, HOLD, expired, wrong-HEAD, wrong-machine, or mismatched evidence-root file is rejected before a run directory is created.

## 5. Execute — only after valid Owner approval

First run pytest from the Work29 package directory so pytest cache and JUnit output stay outside the checkout. Set the exact preflight path and HEAD from the read-only preflight result:

```powershell
$PreflightJson = "<preflight_json_path>"
$Preflight = Get-Content $PreflightJson -Raw | ConvertFrom-Json
$Head = $Preflight.head_sha
$BatchId = [guid]::NewGuid().ToString("N")
$BatchRoot = Join-Path $EvidenceRoot "pytest-$BatchId"
New-Item -ItemType Directory -Force -Path "$BatchRoot\logs" | Out-Null
$env:PYTHONDONTWRITEBYTECODE = "1"
Push-Location .\29
python -m pytest -p no:cacheprovider --junitxml "$BatchRoot\logs\pytest.xml" *> "$BatchRoot\logs\pytest-console.log"
$PytestExit = $LASTEXITCODE
Pop-Location
python .\29\tools\verify_junit.py --junit "$BatchRoot\logs\pytest.xml" --exit-code $PytestExit --output "$BatchRoot\logs\junit-verdict.json"
if ($LASTEXITCODE -ne 0) { throw "JUnit verification failed; stop before runtime." }
python .\29\tools\build_stable_manifest.py --root $BatchRoot --run-id "pytest-$BatchId" --head-sha $Head
if ($LASTEXITCODE -ne 0) { throw "Pytest evidence manifest failed." }
```

Continue only if JUnit verdict is TEST_VERIFIED_CANDIDATE, tests > 0, executed > 0, failures=0, errors=0, and pytest exit code=0. A collection error, empty JUnit, missing XML, or unexplained nonzero exit is BLOCKED/TEST_FAILED; do not proceed to smoke.

The runner accepts `--fps` as a smoke-profile override; default is `12.0`. It must be an integer in the Binder-supported 12–30 FPS range. The exact value is written to runner.json and checked against BoundStoryboard.fps and ffprobe avg_frame_rate. With the default 12 FPS and one 5-second shot, expected_frames is 60; do not hardcode 60 if an explicitly authorized FPS override changes the bound frame count.

Then execute three separate run IDs (one command per mode):

```powershell
$Auth = "<external_path_to_AUTH-W29-05B-RT-002.json>"
$Modes = @("smoke-a", "smoke-b", "negative-sha256")
foreach ($Mode in $Modes) {
  $RunId = [guid]::NewGuid().ToString("N")
  python .\29\tools\w29_runtime_runner.py --run-id $RunId --head-sha $Head --evidence-root $EvidenceRoot --authorization-file $Auth --mode $Mode
  if ($LASTEXITCODE -ne 0) { throw "Runtime runner failed for $Mode; stop the batch." }
  $RunDir = Join-Path $EvidenceRoot $RunId
  python .\\29\\tools\\build_stable_manifest.py --root $RunDir --run-id $RunId --head-sha $Head
  if ($LASTEXITCODE -ne 0) { throw "Stable manifest failed for $Mode; stop the batch." }
  python .\\29\\tools\\verify_runtime_evidence.py --run-dir $RunDir
  if ($LASTEXITCODE -ne 0) { throw "Runtime evidence verification failed for $Mode; stop the batch." }
}
```

Runner/verifier candidate verdicts are not Owner acceptance or release. Never rerun a failed render automatically; use a new authorized run ID only after reviewing the failure and obtaining any required renewed authorization.

## 6. Post-run Git boundary verification

Use the exact preflight JSON path returned by the script. Manifest the preflight snapshot and post-run Git boundary as separate evidence scopes, so their logs are not omitted:

```powershell
$PreflightDir = Split-Path (Split-Path $PreflightJson -Parent) -Parent
$PreflightId = Split-Path $PreflightDir -Leaf
python .\29\tools\build_stable_manifest.py --root $PreflightDir --run-id $PreflightId --head-sha $Head
if ($LASTEXITCODE -ne 0) { throw "Preflight manifest failed." }

$VerifyId = "verify-" + [guid]::NewGuid().ToString("N")
$VerifyRoot = Join-Path $EvidenceRoot $VerifyId
New-Item -ItemType Directory -Force -Path "$VerifyRoot\logs" | Out-Null
python .\29\tools\verify_git_boundary.py --repo $Repo --preflight-json $PreflightJson --output (Join-Path $VerifyRoot "logs\git-boundary.json")
if ($LASTEXITCODE -ne 0) { throw "Git boundary verification failed." }
python .\29\tools\build_stable_manifest.py --root $VerifyRoot --run-id $VerifyId --head-sha $Head
if ($LASTEXITCODE -ne 0) { throw "Git boundary manifest failed." }
```

The post-run verifier compares branch/HEAD, local main, origin/main, and whole-repository dirty status against preflight. `main_untouched=YES` is allowed only when every comparison passes.

## 7. Acceptance handling

- Copy raw evidence into Appendices A–B only after all raw files and the stable manifest are inspected.
- Preserve `RUNTIME_EVIDENCE_CAPTURED`, `SMOKE_VERIFIED_CANDIDATE`, and `INTENTIONAL_NEGATIVE_CONFIRMED` as distinct evidence states. None is automatically `ACCEPTED` or `RELEASE_READY`.
- Any source commit changes HEAD and invalidates the existing runtime authorization. Do not change source after preflight/approval and before execution.
- Owner signature in Appendix C is a separate acceptance decision. Runtime authorization is not release approval.

## 8. Current source status

- Timeout hardening: source added; tests added, NOT RUN.
- Runtime runner: source added; requires valid RT-002 Owner approval and exact target machine/HEAD.
- Evidence verifier: source added; validates two-layer negative event and smoke output metadata/decode.
- Stable manifest builder: source added; excludes itself and its separate hash file, rejects symlinks/non-regular files, checks identity/content stability and file inventory. The separate hash is not a digital signature.
- Read-only preflight and post-run Git boundary verifier: source added.
- JUnit parser: source added; counts leaf suites only and rejects ambiguous nested/aggregate structures.
- No pytest, FFmpeg/FFprobe smoke, target-PC runtime, paid provider, Core/MCP integration, merge, or release has been executed.

### Latest source-only hardening

- Legacy FFmpeg rendering now shares the bounded process runner and timeout/process-tree cleanup.
- Runtime evidence verification now rejects missing or symlinked evidence files, malformed run metadata, output paths outside the run-scoped output directory, authorization contract/hash drift, and preflight/main-ref snapshot mismatch.
- New tests are source-only and NOT RUN. Runtime remains HOLD pending fresh Owner approval bound to the exact current HEAD.

### Process runner API correction

- Replaced unsupported `Popen(capture_output=True)` with `Popen(stdout=PIPE, stderr=PIPE)` and added a focused API-contract test. The legacy renderer path also now uses the shared timeout runner. No tests or runtime have been executed.

### Evidence-root and authorization-window hardening

- Reject symlinked evidence-root inputs in preflight and runtime runner.
- Reject symlinked manifest root/logs/artifact paths, including dangling temporary artifact links.
- Verifier rejects symlinked run roots and checks the complete recorded runtime interval against timezone-aware RT-002 validity bounds.
- Tests added, NOT RUN. No runtime execution is authorized.

### Post-run Git boundary verification

- Missing, malformed, non-object or symlinked preflight input now yields machine-readable BLOCKED instead of an unhandled exception. Tests added, NOT RUN.


### Final source-hardening batch — HEAD 93529e4

- Shared anti-symlink chain validation is performed before path resolution in runtime preflight, runner, manifest builder, evidence verifier, and post-run Git boundary output.
- RT-002 timestamps must carry the exact UTC+07:00 offset. The runner passes the authorization deadline to the bounded process runner; deadline expiry kills the active process tree and is recorded as BLOCKED with reason `authorization_expired_mid_run`.
- Manifest declares `stability: STABLE`; the verifier checks run_id, HEAD, root, and SHA-256 sidecar. **Execution order correction:** build the stable manifest before running the evidence verifier. The verifier writes `verifier.json` after the manifest snapshot; that audit result is not included in the manifest.
- JUnit requires all six named hardening testcases to appear and pass. Missing, skipped, or failed required tests block `TEST_VERIFIED_CANDIDATE`.
- All tests remain NOT RUN; no runtime execution is authorized.
