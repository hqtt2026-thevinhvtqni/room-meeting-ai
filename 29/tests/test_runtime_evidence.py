import hashlib
import json
import sys
from pathlib import Path
import subprocess
from datetime import datetime, timedelta, timezone

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import verify_runtime_evidence as verifier


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def _base_run(tmp_path, mode):
    run_dir = tmp_path / "w29-evidence" / "run-001"
    logs = run_dir / "logs"
    logs.mkdir(parents=True)
    assets = run_dir / "input" / "assets"
    assets.mkdir(parents=True)
    source_asset = assets / "source.ppm"
    source_asset.write_bytes(b"bound-source-asset")
    source_sha = hashlib.sha256(source_asset.read_bytes()).hexdigest()
    bound = {
        "project_id": "w29-run-001",
        "width": 1920, "height": 1080, "fps": 12,
        "audio_required": mode == "smoke-a",
        "brief_duration_seconds": 5,
        "declared_shot_duration_seconds": 5,
        "timeline_duration_seconds": 5,
        "expected_frames": 60,
        "shots": [{
            "shot_id": "shot-01", "declared_duration_seconds": 5,
            "effective_duration_seconds": 5, "num_frames": 60,
            "primary_asset_sha256": source_sha, "primary_asset_size_bytes": source_asset.stat().st_size,
        }],
    }
    output_dir = run_dir / "output"
    auth_file = tmp_path / "authorization.json"
    main_snapshot = {"refs_heads_main": "1" * 40, "refs_remotes_origin_main": "2" * 40}
    machine = "test-machine"
    auth_file.write_text(json.dumps({
        "code": "AUTH-W29-05B-RT-002", "owner": "Vinh",
        "owner_decision": "APPROVED", "owner_signature": "owner-approved-test-attestation",
        "branch": "work/29-hqtt-ai-video-studio", "head_sha": "a" * 40,
        "target_machine": machine, "evidence_root": str((tmp_path / "w29-evidence").resolve()),
        "valid_from_utc7": "2026-12-18T07:00:00+07:00",
        "valid_until_utc7": "2026-12-18T08:00:00+07:00",
        "allowed_modes": ["smoke-a", "smoke-b", "negative-sha256"],
        "allowlist": ["pytest", "synthetic_local_assets", "local_ffmpeg_render", "local_ffprobe_qc"],
        "denylist": ["paid_provider_calls", "core_mcp_calls", "main_branch_changes", "merge_or_release"],
    }), encoding="utf-8")
    preflight_file = tmp_path / "preflight.json"
    preflight_file.write_text(json.dumps({
        "verdict": "PREFLIGHT_READY_CANDIDATE", "head_sha": "a" * 40,
        "branch": "work/29-hqtt-ai-video-studio", "target_machine": machine,
        "baseline_sha": "2f9f28c7e46efff3fe51ef44964ddbeb83ae2ae5",
        "ahead": 10, "behind": 0,
        "main_snapshot": main_snapshot,
    }), encoding="utf-8")
    runner = {
        "run_id": "run-001", "head_sha": "a" * 40, "mode": mode,
        "started_at_utc7": "2026-12-18T07:10:00+07:00",
        "finished_at_utc7": "2026-12-18T07:11:00+07:00",
        "output_dir": str(output_dir), "brief_duration_seconds": 5,
        "bound_storyboard": bound, "renderer_run_id": "renderer-001",
        "authorization_file": str(auth_file),
        "authorization_file_sha256": hashlib.sha256(auth_file.read_bytes()).hexdigest(),
        "authorization_file_unchanged_after_run": True,
        "authorization_still_in_window_after_run": True,
        "authorization_target_machine": machine,
        "git_context": {"main_snapshot": main_snapshot},
        "preflight_json": str(preflight_file),
        "preflight_json_sha256": hashlib.sha256(preflight_file.read_bytes()).hexdigest(),
        "preflight_file_unchanged_after_run": True,
    }
    _write(logs / "runner.json", runner)
    manifest = {
        "schema_version": "1.0", "run_id": "run-001", "head_sha": "a" * 40,
        "root": str(run_dir.resolve()), "stable": True, "stability": "STABLE", "files": [],
    }
    manifest_path = logs / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    (logs / "manifest.sha256").write_text(f"{manifest_sha}  manifest.json\n", encoding="ascii")
    return run_dir, logs, output_dir


def test_verifier_requires_both_original_render_failure_and_pipeline_summary(tmp_path):
    run_dir, logs, output_dir = _base_run(tmp_path, "negative-sha256")
    (run_dir / "input" / "assets" / "source.ppm").write_bytes(b"tampered-after-bind")
    failure = {
        "event": "render_failed", "stage": "asset_integrity_preflight", "run_id": "renderer-neg-001",
        "criterion": "asset_integrity",
        "reason": "bound_asset_missing_or_hash_mismatch",
        "actual": "HASH_MISMATCH before render", "expected": "all_bound_assets_exist_and_match_sha256",
    }
    summary = {
        "event": "bound_storyboard_pipeline_result",
        "binding": {"status": "BOUND"},
        "render": {"status": "FAILED", "run_id": "renderer-neg-001"},
        "qc": {"status": "NOT_RUN", "failures": []},
    }
    _write(logs / "project-evidence.json", [failure, summary])
    _write(logs / "project-state.json", {"state": "FAILED", "artifacts": {}})
    result = verifier.verify(run_dir)
    assert result["verdict"] == "INTENTIONAL_NEGATIVE_CONFIRMED"
    assert all(item["passed"] for item in result["checks"])


def test_verifier_rejects_negative_summary_without_four_field_original_event(tmp_path):
    run_dir, logs, _ = _base_run(tmp_path, "negative-sha256")
    (run_dir / "input" / "assets" / "source.ppm").write_bytes(b"tampered-after-bind")
    failure = {
        "event": "render_failed", "stage": "asset_integrity_preflight", "run_id": "renderer-neg-001",
        "criterion": "asset_integrity", "reason": "wrong_reason",
        "actual": "HASH_MISMATCH before render", "expected": "all_bound_assets_exist_and_match_sha256",
    }
    summary = {
        "event": "bound_storyboard_pipeline_result",
        "render": {"status": "FAILED"}, "qc": {"status": "NOT_RUN"},
    }
    _write(logs / "project-evidence.json", [failure, summary])
    _write(logs / "project-state.json", {"state": "FAILED", "artifacts": {}})
    result = verifier.verify(run_dir)
    assert result["verdict"] == "BLOCKED"
    assert not next(item for item in result["checks"] if item["name"] == "original_render_failed_event")["passed"]
    assert any(item["name"] == "two_layer_event_contract" and not item["passed"] for item in result["checks"])


@pytest.mark.parametrize("mode", ["smoke-a", "smoke-b"])
def test_verifier_checks_smoke_metadata_audio_and_pipeline_evidence(tmp_path, monkeypatch, mode):
    run_dir, logs, output_dir = _base_run(tmp_path, mode)
    output_dir.mkdir()
    mp4 = output_dir / "render-renderer-001.mp4"
    mp4.write_bytes(b"fixture-mp4")
    audio = [{"codec_type": "audio", "codec_name": "aac"}] if mode == "smoke-a" else []
    metadata = {
        "format": {"duration": "5.0"},
        "streams": [{
            "codec_type": "video", "codec_name": "h264", "width": 1920,
            "height": 1080, "avg_frame_rate": "12/1", "sample_aspect_ratio": "1:1",
            "pix_fmt": "yuv420p", "nb_read_frames": "60", "duration": "5.0",
        }, *audio],
    }
    evidence = [
        {"event": "render_complete_pending_qc", "run_id": "renderer-001",
         "path": str(mp4), "bytes": mp4.stat().st_size,
         "sha256": hashlib.sha256(mp4.read_bytes()).hexdigest()},
        {"event": "bound_storyboard_pipeline_result", "binding": {"status": "BOUND"},
         "render": {"status": "COMPLETED", "run_id": "renderer-001"},
         "qc": {"status": "PASSED", "qc_passed": True, "actual": {"decoded_frames": 60}}},
    ]
    _write(logs / "project-evidence.json", evidence)
    _write(logs / "project-state.json", {"state": "READY_FOR_REVIEW", "artifacts": {}})
    monkeypatch.setattr(verifier.shutil, "which", lambda name: f"/fake/{name}")

    calls = {"count": 0}
    def fake_run(command, timeout_seconds):
        calls["count"] += 1
        if command[0].endswith("ffprobe"):
            return subprocess.CompletedProcess(command, 0, json.dumps(metadata), "")
        return subprocess.CompletedProcess(command, 0, "", "")
    monkeypatch.setattr(verifier, "run_command", fake_run)

    result = verifier.verify(run_dir)
    assert result["verdict"] == "SMOKE_VERIFIED_CANDIDATE"
    assert calls["count"] == 2


def _write_valid_preflight(tmp_path, head, evidence_root, machine):
    preflight_path = tmp_path / "preflight" / "logs" / "preflight.json"
    preflight_path.parent.mkdir(parents=True)
    preflight = {
        "preflight_id": "preflight-test",
        "verdict": "PREFLIGHT_READY_CANDIDATE",
        "head_sha": head,
        "local_work_branch_head_sha": head,
        "baseline_sha": "2f9f28c7e46efff3fe51ef44964ddbeb83ae2ae5",
        "ahead": 10,
        "branch_mode": "BRANCH",
        "branch": "work/29-hqtt-ai-video-studio",
        "dirty_working_tree": "CLEAN",
        "missing_required_files": [],
        "tool_versions": {
            "pytest": {"version": "pytest 8.0", "path": "pytest"},
            "ffmpeg": {"version": "ffmpeg version test", "path": "ffmpeg"},
            "ffprobe": {"version": "ffprobe version test", "path": "ffprobe"},
        },
        "target_machine": machine,
        "evidence_root": str(evidence_root.resolve()),
        "behind": 0,
        "main_snapshot": {"refs_heads_main": "1" * 40, "refs_remotes_origin_main": "2" * 40},
    }
    preflight_path.write_text(json.dumps(preflight), encoding="utf-8")
    digest = hashlib.sha256(preflight_path.read_bytes()).hexdigest()
    return preflight_path, digest

def test_runtime_runner_refuses_hold_or_missing_owner_approval(tmp_path):
    import w29_runtime_runner as runtime_runner

    auth = tmp_path / "auth.json"
    evidence_root = tmp_path / "evidence"
    preflight_path, preflight_hash = _write_valid_preflight(tmp_path, "a" * 40, evidence_root, runtime_runner.platform.node())
    auth.write_text(json.dumps({
        "code": "AUTH-W29-05B-RT-002",
        "preflight_json": str(preflight_path),
        "preflight_json_sha256": preflight_hash,
        "owner": "Vinh",
        "owner_decision": "HOLD",
        "owner_signature": "",
        "branch": "work/29-hqtt-ai-video-studio",
        "head_sha": "a" * 40,
        "target_machine": runtime_runner.platform.node(),
        "evidence_root": str(tmp_path / "evidence"),
        "allowed_modes": ["smoke-a", "smoke-b", "negative-sha256"],
        "allowlist": ["pytest", "synthetic_local_assets", "local_ffmpeg_render", "local_ffprobe_qc"],
        "denylist": ["paid_provider_calls", "core_mcp_calls", "main_branch_changes", "merge_or_release"],
        "valid_from_utc7": "2026-01-01T00:00:00+07:00",
        "valid_until_utc7": "2030-01-01T00:00:00+07:00",
    }), encoding="utf-8")

    with pytest.raises(PermissionError, match="Owner approval is not APPROVED"):
        runtime_runner._validate_authorization(auth, "a" * 40, "smoke-a", evidence_root, tmp_path / "checkout")


def test_runtime_runner_accepts_only_matching_current_owner_authorization(tmp_path):
    import w29_runtime_runner as runtime_runner

    now = datetime.now(timezone(timedelta(hours=7)))
    auth = tmp_path / "auth.json"
    evidence_root = tmp_path / "evidence"
    preflight_path, preflight_hash = _write_valid_preflight(tmp_path, "b" * 40, evidence_root, runtime_runner.platform.node())
    auth.write_text(json.dumps({
        "code": "AUTH-W29-05B-RT-002",
        "preflight_json": str(preflight_path),
        "preflight_json_sha256": preflight_hash,
        "owner": "Vinh",
        "owner_decision": "APPROVED",
        "owner_signature": "Owner approval recorded",
        "branch": "work/29-hqtt-ai-video-studio",
        "head_sha": "b" * 40,
        "target_machine": runtime_runner.platform.node(),
        "evidence_root": str(tmp_path / "evidence"),
        "allowed_modes": ["smoke-a", "smoke-b", "negative-sha256"],
        "allowlist": ["pytest", "synthetic_local_assets", "local_ffmpeg_render", "local_ffprobe_qc"],
        "denylist": ["paid_provider_calls", "core_mcp_calls", "main_branch_changes", "merge_or_release"],
        "valid_from_utc7": (now - timedelta(minutes=1)).isoformat(),
        "valid_until_utc7": (now + timedelta(minutes=1)).isoformat(),
    }), encoding="utf-8")

    approved = runtime_runner._validate_authorization(auth, "b" * 40, "smoke-a", evidence_root, tmp_path / "checkout")
    assert approved["code"] == "AUTH-W29-05B-RT-002"
    assert approved["_file_sha256"]
    with pytest.raises(PermissionError, match="preflight evidence does not authorize"):
        runtime_runner._validate_authorization(auth, "c" * 40, "smoke-a", evidence_root, tmp_path / "checkout")


def test_runtime_runner_rechecks_exact_clean_git_checkout(tmp_path, monkeypatch):
    import subprocess
    import w29_runtime_runner as runtime_runner
    head = "d" * 40

    def fake_run(command, timeout_seconds):
        if "symbolic-ref" in command:
            return subprocess.CompletedProcess(command, 0, "work/29-hqtt-ai-video-studio\n", "")
        if "status" in command:
            return subprocess.CompletedProcess(command, 0, "", "")
        return subprocess.CompletedProcess(command, 0, head + "\n", "")

    monkeypatch.setattr(runtime_runner, "run_command", fake_run)
    result = runtime_runner._validate_git_checkout(tmp_path, head)
    assert result["branch"] == "work/29-hqtt-ai-video-studio"
    assert result["head_sha"] == head
    assert result["dirty_working_tree"] is False


def test_runtime_runner_blocks_dirty_checkout_before_creating_run(tmp_path, monkeypatch):
    import subprocess
    import w29_runtime_runner as runtime_runner
    head = "e" * 40

    def fake_run(command, timeout_seconds):
        if "symbolic-ref" in command:
            return subprocess.CompletedProcess(command, 0, "work/29-hqtt-ai-video-studio\n", "")
        if "status" in command:
            return subprocess.CompletedProcess(command, 0, "?? untracked.txt\n", "")
        return subprocess.CompletedProcess(command, 0, head + "\n", "")

    monkeypatch.setattr(runtime_runner, "run_command", fake_run)
    with pytest.raises(PermissionError, match="working tree is not clean"):
        runtime_runner._validate_git_checkout(tmp_path, head)



def test_two_layer_parser_supports_ndjson_and_requires_all_namespaces(tmp_path):
    path = tmp_path / "events.ndjson"
    raw_events = [
        {"event": "render_failed", "stage": "asset_integrity_preflight",
         "criterion": "asset_integrity", "reason": "bound_asset_missing_or_hash_mismatch",
         "actual": "HASH_MISMATCH", "expected": "all_bound_assets_exist_and_match_sha256"},
        {"event": "bound_storyboard_pipeline_result", "binding": {"status": "BOUND"},
         "render": {"status": "FAILED"}, "qc": {"status": "NOT_RUN", "failures": []}},
    ]
    path.write_text("\n".join(json.dumps(event) for event in raw_events), encoding="utf-8")
    errors, meta = verifier.verify_evidence_two_layer(path, "negative-sha256", project_state="FAILED")
    assert errors == []
    assert meta["render_status"] == "FAILED"
    assert meta["qc_status"] == "NOT_RUN"


def test_two_layer_parser_blocks_missing_raw_event_or_stage(tmp_path):
    path = tmp_path / "events.json"
    _write(path, [{
        "event": "bound_storyboard_pipeline_result",
        "binding": {"status": "BOUND"}, "render": {"status": "FAILED"},
        "qc": {"status": "NOT_RUN"},
    }])
    errors, _ = verifier.verify_evidence_two_layer(path, "negative-sha256", project_state="FAILED")
    assert "missing_raw_event:render_failed" in errors
    assert verifier._is_structural_evidence_block(errors)

    _write(path, [
        {"event": "render_failed", "criterion": "asset_integrity",
         "reason": "bound_asset_missing_or_hash_mismatch", "actual": "HASH_MISMATCH",
         "expected": "all_bound_assets_exist_and_match_sha256"},
        {"event": "bound_storyboard_pipeline_result", "binding": {"status": "BOUND"},
         "render": {"status": "FAILED"}, "qc": {"status": "NOT_RUN"}},
    ])
    errors, _ = verifier.verify_evidence_two_layer(path, "negative-sha256", project_state="FAILED")
    assert any(error.endswith(".missing_stage") for error in errors)
    assert verifier._is_structural_evidence_block(errors)


def test_two_layer_parser_blocks_missing_summary_namespace(tmp_path):
    path = tmp_path / "events.json"
    _write(path, [
        {"event": "render_failed", "stage": "asset_integrity_preflight",
         "criterion": "asset_integrity", "reason": "bound_asset_missing_or_hash_mismatch",
         "actual": "HASH_MISMATCH", "expected": "all_bound_assets_exist_and_match_sha256"},
        {"event": "bound_storyboard_pipeline_result", "render": {"status": "FAILED"},
         "qc": {"status": "NOT_RUN"}},
    ])
    errors, _ = verifier.verify_evidence_two_layer(path, "negative-sha256", project_state="FAILED")
    assert "summary_missing_namespace:binding" in errors
    assert verifier._is_structural_evidence_block(errors)



def test_two_layer_parser_accepts_project_evidence_wrapper_and_negative_alias(tmp_path):
    path = tmp_path / "wrapper.json"
    _write(path, {
        "project": {"state": "FAILED", "evidence": [
            {"event": "render_failed", "stage": "asset_integrity_preflight",
             "criterion": "asset_integrity", "reason": "bound_asset_missing_or_hash_mismatch",
             "actual": "HASH_MISMATCH", "expected": "all_bound_assets_exist_and_match_sha256"},
            {"event": "bound_storyboard_pipeline_result", "binding": {"status": "BOUND"},
             "render": {"status": "FAILED"}, "qc": {"status": "NOT_RUN"}},
        ]}
    })
    errors, meta = verifier.verify_evidence_two_layer(path, "neg_sha256")
    assert errors == []
    assert meta["project_state"] == "FAILED"



def test_smoke_tool_preflight_blocked_is_structural_blocked(tmp_path):
    path = tmp_path / "preflight-blocked.json"
    _write(path, [
        {"event": "render_blocked", "stage": "tool_preflight",
         "reason": "ffmpeg_or_ffprobe_unavailable",
         "actual": {"ffmpeg": None, "ffprobe": "/usr/bin/ffprobe"},
         "expected": "both_ffmpeg_and_ffprobe_available"},
        {"event": "bound_storyboard_pipeline_result",
         "binding": {"status": "BOUND"},
         "render": {"status": "BLOCKED"},
         "qc": {"status": "NOT_RUN"}},
    ])
    errors, _ = verifier.verify_evidence_two_layer(
        path, "smoke-a", audio_required=True, project_state="BLOCKED"
    )
    assert "smoke_render_preflight_blocked" in errors
    assert verifier._is_structural_evidence_block(errors)



def test_runtime_runner_rechecks_main_refs_against_preflight_snapshot(tmp_path, monkeypatch):
    import subprocess
    import w29_runtime_runner as runtime_runner

    head = "f" * 40
    snapshot = {"refs_heads_main": "1" * 40, "refs_remotes_origin_main": "2" * 40}

    def fake_run(command, timeout_seconds):
        if "symbolic-ref" in command:
            return subprocess.CompletedProcess(command, 0, "work/29-hqtt-ai-video-studio\n", "")
        if "status" in command:
            return subprocess.CompletedProcess(command, 0, "", "")
        if "refs/heads/main" in command:
            return subprocess.CompletedProcess(command, 0, snapshot["refs_heads_main"] + "\n", "")
        if "refs/remotes/origin/main" in command:
            return subprocess.CompletedProcess(command, 0, snapshot["refs_remotes_origin_main"] + "\n", "")
        return subprocess.CompletedProcess(command, 0, head + "\n", "")

    monkeypatch.setattr(runtime_runner, "run_command", fake_run)
    result = runtime_runner._validate_git_checkout(tmp_path, head, snapshot)
    assert result["main_snapshot"] == snapshot

    def changed_main(command, timeout_seconds):
        if "refs/heads/main" in command:
            return subprocess.CompletedProcess(command, 0, "9" * 40 + "\n", "")
        return fake_run(command, timeout_seconds)

    monkeypatch.setattr(runtime_runner, "run_command", changed_main)
    with pytest.raises(PermissionError, match="main refs changed"):
        runtime_runner._validate_git_checkout(tmp_path, head, snapshot)



def test_verifier_returns_blocked_when_required_run_evidence_is_missing(tmp_path):
    result = verifier.verify(tmp_path / "missing-run")
    assert result["verdict"] == "BLOCKED"
    assert result["checks"][0]["name"] == "verifier_input_integrity"


def test_verifier_blocks_output_directory_escape(tmp_path):
    run_dir, logs, _ = _base_run(tmp_path, "smoke-b")
    runner_path = logs / "runner.json"
    runner = json.loads(runner_path.read_text(encoding="utf-8"))
    runner["output_dir"] = str(tmp_path / "outside-output")
    _write(runner_path, runner)
    _write(logs / "project-evidence.json", [
        {"event": "bound_storyboard_pipeline_result",
         "binding": {"status": "BOUND"},
         "render": {"status": "COMPLETED", "run_id": "renderer-001"},
         "qc": {"status": "PASSED", "qc_passed": True, "actual": {"decoded_frames": 60}}},
    ])
    _write(logs / "project-state.json", {"state": "READY_FOR_REVIEW"})
    result = verifier.verify(run_dir)
    assert result["verdict"] == "BLOCKED"
    assert not next(item for item in result["checks"]
                    if item["name"] == "output_directory_bound_to_run")["passed"]


def test_verifier_blocks_authorization_file_hash_drift(tmp_path):
    run_dir, logs, _ = _base_run(tmp_path, "smoke-b")
    runner = json.loads((logs / "runner.json").read_text(encoding="utf-8"))
    auth_path = Path(runner["authorization_file"])
    auth_path.write_text(auth_path.read_text(encoding="utf-8") + " ", encoding="utf-8")
    _write(logs / "project-evidence.json", [
        {"event": "bound_storyboard_pipeline_result",
         "binding": {"status": "BOUND"},
         "render": {"status": "COMPLETED", "run_id": "renderer-001"},
         "qc": {"status": "PASSED", "qc_passed": True, "actual": {"decoded_frames": 60}}},
    ])
    _write(logs / "project-state.json", {"state": "READY_FOR_REVIEW"})
    result = verifier.verify(run_dir)
    assert result["verdict"] == "BLOCKED"
    assert not next(item for item in result["checks"]
                    if item["name"] == "authorization_file_binding")["passed"]



def test_verifier_rejects_symlinked_run_root(tmp_path):
    actual, _, _ = _base_run(tmp_path, "smoke-b")
    alias = tmp_path / "run-alias"
    try:
        alias.symlink_to(actual, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlink creation is unavailable")
    result = verifier.verify(alias)
    assert result["verdict"] == "BLOCKED"
    assert result["checks"][0]["name"] == "verifier_input_integrity"
    assert "symlink_detected:run_dir" in result["checks"][0]["actual"]["detail"]



def test_verifier_blocks_run_outside_authorization_validity_window(tmp_path):
    run_dir, logs, _ = _base_run(tmp_path, "smoke-b")
    runner_path = logs / "runner.json"
    runner = json.loads(runner_path.read_text(encoding="utf-8"))
    runner["finished_at_utc7"] = "2026-12-18T08:01:00+07:00"
    _write(runner_path, runner)
    _write(logs / "project-evidence.json", [
        {"event": "bound_storyboard_pipeline_result",
         "binding": {"status": "BOUND"},
         "render": {"status": "COMPLETED", "run_id": "renderer-001"},
         "qc": {"status": "PASSED", "qc_passed": True, "actual": {"decoded_frames": 60}}},
    ])
    _write(logs / "project-state.json", {"state": "READY_FOR_REVIEW"})
    result = verifier.verify(run_dir)
    assert result["verdict"] == "BLOCKED"
    assert not next(item for item in result["checks"]
                    if item["name"] == "authorization_window_covers_run")["passed"]
