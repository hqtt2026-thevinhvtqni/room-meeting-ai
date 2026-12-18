"""Independent verifier for Work29 runtime evidence folders."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
sys.dont_write_bytecode = True
from datetime import datetime, timedelta, timezone
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from video_studio.process_runner import COMMAND_TIMEOUT_SECONDS, run_command
from runtime_path_safety import assert_no_symlink_in_chain

UTC7 = timezone(timedelta(hours=7))
TOLERANCE_SECONDS = 0.5

REQUIRED_FAILURE_FIELDS = ("criterion", "reason", "actual", "expected")
ALLOWED_NAMESPACES = ("binding", "render", "qc")


def _extract_events(payload):
    """Normalize list, NDJSON-wrapper, and legacy nested evidence shapes."""
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if not isinstance(payload, dict):
        return []
    events = [item for item in payload.get("events", []) if isinstance(item, dict)] if isinstance(payload.get("events"), list) else []
    if payload.get("event") in {"render_failed", "bound_storyboard_pipeline_result"}:
        events.append(payload)
    for key in ("render_failed", "bound_storyboard_pipeline_result"):
        if isinstance(payload.get(key), dict):
            event = dict(payload[key])
            event.setdefault("event", key)
            events.append(event)
    project_obj = payload.get("project")
    evidence_obj = payload.get("evidence")
    if evidence_obj is None and isinstance(project_obj, dict):
        evidence_obj = project_obj.get("evidence")
    if isinstance(evidence_obj, list):
        nested_events = [item for item in evidence_obj if isinstance(item, dict)]
        if isinstance(project_obj, dict):
            for event in nested_events:
                if event.get("event") == "bound_storyboard_pipeline_result":
                    event = dict(event)
                    event.setdefault("project_state", project_obj.get("state"))
                events.append(event)
        else:
            events.extend(nested_events)
    elif isinstance(evidence_obj, dict) and not any(
        item.get("event") == "bound_storyboard_pipeline_result" for item in events
    ):
        events.append({
            "event": "bound_storyboard_pipeline_result",
            "project_state": project_obj.get("state") if isinstance(project_obj, dict) else payload.get("project_state"),
            "namespaces": evidence_obj,
        })
    return events


def _load_evidence_events(evidence_path: Path):
    if not evidence_path.is_file() or evidence_path.stat().st_size == 0:
        return [], ["evidence_missing_or_empty"]
    raw = evidence_path.read_text(encoding="utf-8").strip()
    try:
        events = _extract_events(json.loads(raw))
        return (events, []) if events else ([], ["evidence_no_events_found"])
    except json.JSONDecodeError:
        events = []
        for index, line in enumerate(raw.splitlines()):
            if not line.strip():
                continue
            try:
                events.extend(_extract_events(json.loads(line)))
            except json.JSONDecodeError as exc:
                return [], [f"evidence_ndjson_parse_error:line_{index}:{type(exc).__name__}"]
        return (events, []) if events else ([], ["evidence_no_events_found"])


def verify_evidence_two_layer(
    evidence_path: Path, mode: str, audio_required: bool = True, project_state: str | None = None
):
    """Validate original renderer event and namespaced pipeline summary."""
    mode = {"neg_sha256": "negative-sha256", "negative_sha256": "negative-sha256"}.get(mode, mode)
    events, load_errors = _load_evidence_events(evidence_path)
    if load_errors:
        return load_errors, {"render_failed_count": 0, "summary_found": False}
    raw_failures = [event for event in events if event.get("event") == "render_failed"]
    raw_blocked = [event for event in events if event.get("event") == "render_blocked"]
    summaries = [event for event in events if event.get("event") == "bound_storyboard_pipeline_result"]
    errors = []
    meta = {"render_failed_count": len(raw_failures), "summary_found": bool(summaries),
            "project_state": None, "render_status": None, "qc_status": None}
    if not summaries:
        errors.append("missing_summary_event:bound_storyboard_pipeline_result")
        summary = {}
    else:
        summary = summaries[-1]
    namespaces = summary.get("namespaces")
    if not isinstance(namespaces, dict):
        namespaces = summary.get("evidence")
    if not isinstance(namespaces, dict):
        namespaces = {key: summary.get(key) for key in ALLOWED_NAMESPACES if isinstance(summary.get(key), dict)}
    if not isinstance(namespaces, dict):
        namespaces = {}
    for namespace in ALLOWED_NAMESPACES:
        if not isinstance(namespaces.get(namespace), dict):
            errors.append(f"summary_missing_namespace:{namespace}")
    project_obj = summary.get("project")
    summary_project_state = summary.get("project_state")
    if summary_project_state is None and isinstance(project_obj, dict):
        summary_project_state = project_obj.get("state")
    project_state = summary_project_state or project_state
    meta["project_state"] = project_state
    binding_ns = namespaces.get("binding") if isinstance(namespaces.get("binding"), dict) else {}
    render_ns = namespaces.get("render") if isinstance(namespaces.get("render"), dict) else {}
    qc_ns = namespaces.get("qc") if isinstance(namespaces.get("qc"), dict) else {}
    meta["binding_status"] = binding_ns.get("status")
    if binding_ns.get("status") != "BOUND":
        errors.append(f"summary_binding_status_not_BOUND:{binding_ns.get('status')}")
    meta["render_status"] = render_ns.get("status")
    meta["qc_status"] = qc_ns.get("status")
    for namespace in ALLOWED_NAMESPACES:
        section = namespaces.get(namespace)
        if not isinstance(section, dict):
            continue
        failures = section.get("failures") or []
        if not isinstance(failures, list):
            errors.append(f"summary_failures_not_list:{namespace}")
            continue
        for index, failure in enumerate(failures):
            if not isinstance(failure, dict):
                errors.append(f"summary_failure_not_object:{namespace}[{index}]")
                continue
            for field in REQUIRED_FAILURE_FIELDS:
                value = failure.get(field)
                if value is None or (isinstance(value, str) and not value.strip()):
                    errors.append(f"summary_missing_field:{namespace}[{index}].{field}")
    if mode in {"smoke", "smoke-a", "smoke-b"}:
        if raw_failures:
            errors.append("unexpected_render_failed_event_in_smoke")
        if raw_blocked or render_ns.get("status") == "BLOCKED" or project_state == "BLOCKED":
            errors.append("smoke_render_preflight_blocked")
        if project_state != "READY_FOR_REVIEW":
            errors.append(f"project_state_not_ready_for_review:{project_state}")
        if render_ns.get("status") != "COMPLETED":
            errors.append(f"summary_render_status_not_COMPLETED:{render_ns.get('status')}")
        if qc_ns.get("status") != "PASSED" or qc_ns.get("qc_passed") is not True:
            errors.append("summary_qc_not_passed")
        expected_audio = mode == "smoke-a" if mode in {"smoke-a", "smoke-b"} else audio_required
        meta["expected_audio_stream"] = "aac_required" if expected_audio else "no_audio_expected"
    elif mode == "negative-sha256":
        if not raw_failures:
            errors.append("missing_raw_event:render_failed")
        for index, event in enumerate(raw_failures):
            payload = event.get("payload") if isinstance(event.get("payload"), dict) else event
            stage = payload.get("stage")
            if not isinstance(stage, str) or not stage.strip():
                errors.append(f"render_failed[{index}].missing_stage")
            for field in REQUIRED_FAILURE_FIELDS:
                value = payload.get(field)
                if value is None or (isinstance(value, str) and not value.strip()):
                    errors.append(f"render_failed[{index}].missing_field:{field}")
        if render_ns.get("status") != "FAILED":
            errors.append(f"summary_render_status_not_FAILED:{render_ns.get('status')}")
        if qc_ns.get("status") != "NOT_RUN":
            errors.append(f"summary_qc_status_not_NOT_RUN:{qc_ns.get('status')}")
        expected = {"criterion": "asset_integrity", "reason": "bound_asset_missing_or_hash_mismatch",
                    "expected": "all_bound_assets_exist_and_match_sha256"}
        matched = any(
            (event.get("payload") if isinstance(event.get("payload"), dict) else event).get("criterion") == expected["criterion"]
            and (event.get("payload") if isinstance(event.get("payload"), dict) else event).get("reason") == expected["reason"]
            and (event.get("payload") if isinstance(event.get("payload"), dict) else event).get("expected") == expected["expected"]
            for event in raw_failures
        )
        if not matched:
            errors.append("raw_render_failed_contract_mismatch:asset_integrity")
    else:
        errors.append(f"unsupported_evidence_mode:{mode}")
    meta["errors"] = errors
    return errors, meta


def _is_structural_evidence_block(errors):
    return any(
        error in {"evidence_missing_or_empty", "evidence_no_events_found"}
        or error.startswith("missing_raw_event:")
        or error.startswith("missing_summary_event:")
        or error.endswith(".missing_stage")
        or ".missing_field:" in error and error.startswith("render_failed[")
        or error.startswith("summary_missing_namespace:")
        or error.startswith("summary_binding_status_not_BOUND:")
        or error == "smoke_render_preflight_blocked"
        or error.startswith("summary_render_status_not_COMPLETED:BLOCKED")
        or error.startswith("project_state_not_ready_for_review:BLOCKED")
        or error == "summary_missing_evidence_namespaces"
        or error.startswith("evidence_ndjson_parse_error:")
        for error in errors
    )



def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, value: object):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _verify_impl(run_dir: Path) -> dict:
    run_dir = run_dir.expanduser()
    assert_no_symlink_in_chain(run_dir, role="run_dir")
    run_dir = run_dir.resolve(strict=True)
    if not run_dir.is_dir():
        raise ValueError("run_dir_not_directory")
    logs = run_dir / "logs"
    assert_no_symlink_in_chain(logs, role="run_logs")
    if not logs.is_dir():
        raise ValueError("run_logs_directory_missing_or_symlink")
    for item in logs.iterdir():
        assert_no_symlink_in_chain(item, role="run_log_artifact")
    for required in ("runner.json", "project-evidence.json", "project-state.json"):
        candidate = logs / required
        if candidate.is_symlink() or not candidate.is_file():
            raise ValueError(f"required_evidence_file_missing_or_symlink:{required}")
    runner = _read(logs / "runner.json")
    evidence, evidence_load_errors = _load_evidence_events(logs / "project-evidence.json")
    state = _read(logs / "project-state.json")
    if not isinstance(runner, dict) or not isinstance(state, dict):
        raise ValueError("runner_or_project_state_not_object")
    if not isinstance(runner.get("bound_storyboard"), dict):
        raise ValueError("bound_storyboard_missing_or_invalid")
    if not isinstance(runner.get("bound_storyboard", {}).get("shots"), list):
        raise ValueError("bound_storyboard_shots_missing_or_invalid")
    mode = runner["mode"]
    summary = next((item for item in reversed(evidence)
                    if item.get("event") == "bound_storyboard_pipeline_result"), None)
    result = {
        "run_id": runner["run_id"],
        "head_sha": runner["head_sha"],
        "mode": mode,
        "checked_at_utc7": datetime.now(UTC7).isoformat(timespec="seconds"),
        "checks": [],
        "verdict": "BLOCKED",
    }

    def check(name: str, passed: bool, actual=None, expected=None):
        result["checks"].append({"name": name, "passed": bool(passed), "actual": actual, "expected": expected})
        return bool(passed)

    bound = runner["bound_storyboard"]
    event_errors, event_meta = verify_evidence_two_layer(
        logs / "project-evidence.json", mode, bool(bound.get("audio_required", True)),
        state.get("state") if isinstance(state, dict) else None,
    )
    if evidence_load_errors:
        event_errors = evidence_load_errors
    all_ok = True
    for error in event_errors:
        all_ok &= check("two_layer_event_contract", False, error, "valid raw and summary evidence")
    check("two_layer_event_metadata", not event_errors, event_meta, "all required event layers and namespaces")
    expected_frames = sum(item["num_frames"] for item in bound["shots"])
    all_ok &= check("project_id_bound_to_run",
                    bound.get("project_id") == f"w29-{runner.get('run_id')}",
                    bound.get("project_id"), f"w29-{runner.get('run_id')}")
    all_ok &= check("runner_mode_supported",
                    mode in {"smoke-a", "smoke-b", "negative-sha256"},
                    mode, ["smoke-a", "smoke-b", "negative-sha256"])
    all_ok &= check("run_id_matches_directory", run_dir.name == runner["run_id"],
                    run_dir.name, runner["run_id"])
    all_ok &= check("head_sha_format", len(runner["head_sha"]) == 40
                    and all(ch in "0123456789abcdef" for ch in runner["head_sha"]),
                    runner["head_sha"], "40 lowercase hexadecimal characters")
    output_dir_recorded = Path(runner.get("output_dir", "")).expanduser()
    expected_output_dir = run_dir / "output"
    assert_no_symlink_in_chain(output_dir_recorded, role="recorded_output_dir")
    assert_no_symlink_in_chain(expected_output_dir, role="expected_output_dir")
    output_path_ok = (
        not output_dir_recorded.is_symlink()
        and not expected_output_dir.is_symlink()
        and output_dir_recorded.resolve() == expected_output_dir.resolve()
    )
    all_ok &= check("output_directory_bound_to_run",
                    output_path_ok, str(output_dir_recorded), str(expected_output_dir))
    auth_path = Path(runner.get("authorization_file", "")).expanduser()
    preflight_path = Path(runner.get("preflight_json", "")).expanduser()
    auth_path_ok = auth_path.is_file() and not auth_path.is_symlink()
    preflight_path_ok = preflight_path.is_file() and not preflight_path.is_symlink()
    auth_hash = _sha256(auth_path) if auth_path_ok else None
    preflight_hash = _sha256(preflight_path) if preflight_path_ok else None
    authorization_binding_ok = (
        auth_hash is not None
        and auth_hash == runner.get("authorization_file_sha256")
        and runner.get("authorization_file_unchanged_after_run") is True
        and runner.get("authorization_still_in_window_after_run") is True
    )
    all_ok &= check("authorization_file_binding",
                    authorization_binding_ok,
                    {"sha256": auth_hash, "unchanged": runner.get("authorization_file_unchanged_after_run"),
                     "in_window": runner.get("authorization_still_in_window_after_run")},
                    "authorization hash unchanged and window valid after run")
    preflight_doc = _read(preflight_path) if preflight_hash else {}
    try:
        authorization_doc = _read(auth_path) if auth_hash else {}
    except (OSError, ValueError, json.JSONDecodeError):
        authorization_doc = {}
    try:
        auth_starts = datetime.fromisoformat(authorization_doc["valid_from_utc7"])
        auth_ends = datetime.fromisoformat(authorization_doc["valid_until_utc7"])
        run_started = datetime.fromisoformat(runner["started_at_utc7"])
        run_finished = datetime.fromisoformat(runner["finished_at_utc7"])
        authorization_window_covers_run = (
            auth_starts.utcoffset() == timedelta(hours=7) and auth_ends.utcoffset() == timedelta(hours=7)
            and run_started.utcoffset() == timedelta(hours=7) and run_finished.utcoffset() == timedelta(hours=7)
            and auth_starts <= run_started <= run_finished <= auth_ends
        )
    except (KeyError, TypeError, ValueError):
        authorization_window_covers_run = False
    all_ok &= check("authorization_window_covers_run",
                    authorization_window_covers_run,
                    {key: authorization_doc.get(key) for key in ("valid_from_utc7", "valid_until_utc7")},
                    "run start and finish both inside approved timezone-aware authorization window")
    auth_contract_ok = (
        authorization_doc.get("code") == "AUTH-W29-05B-RT-002"
        and authorization_doc.get("owner") == "Vinh"
        and authorization_doc.get("owner_decision") == "APPROVED"
        and isinstance(authorization_doc.get("owner_signature"), str)
        and bool(authorization_doc.get("owner_signature", "").strip())
        and authorization_doc.get("branch") == "work/29-hqtt-ai-video-studio"
        and authorization_doc.get("head_sha") == runner["head_sha"]
        and authorization_doc.get("target_machine") == runner.get("authorization_target_machine")
        and mode in authorization_doc.get("allowed_modes", [])
        and authorization_doc.get("evidence_root") is not None
        and Path(authorization_doc.get("evidence_root", "")).expanduser().resolve() == run_dir.parent.resolve()
        and {"pytest", "synthetic_local_assets", "local_ffmpeg_render", "local_ffprobe_qc"}.issubset(
            set(authorization_doc.get("allowlist", []))
        )
        and {"paid_provider_calls", "core_mcp_calls", "main_branch_changes", "merge_or_release"}.issubset(
            set(authorization_doc.get("denylist", []))
        )
    )
    all_ok &= check("authorization_contract",
                    auth_contract_ok,
                    {key: authorization_doc.get(key) for key in
                     ("code", "owner", "owner_decision", "branch", "head_sha", "target_machine", "allowed_modes")},
                    "approved RT-002 owner attestation, allow/deny lists, HEAD, branch, machine and mode")
    preflight_binding_ok = (
        preflight_hash is not None
        and preflight_hash == runner.get("preflight_json_sha256")
        and runner.get("preflight_file_unchanged_after_run") is True
        and preflight_doc.get("verdict") == "PREFLIGHT_READY_CANDIDATE"
        and preflight_doc.get("head_sha") == runner["head_sha"]
        and preflight_doc.get("branch") == "work/29-hqtt-ai-video-studio"
        and preflight_doc.get("target_machine") == runner.get("authorization_target_machine")
        and preflight_doc.get("baseline_sha") == "2f9f28c7e46efff3fe51ef44964ddbeb83ae2ae5"
        and preflight_doc.get("behind") == 0
        and isinstance(preflight_doc.get("ahead"), int)
        and preflight_doc.get("main_snapshot") == runner.get("git_context", {}).get("main_snapshot")
    )
    all_ok &= check("preflight_file_binding",
                    preflight_binding_ok,
                    {"sha256": preflight_hash, "verdict": preflight_doc.get("verdict"),
                     "head_sha": preflight_doc.get("head_sha"),
                     "unchanged": runner.get("preflight_file_unchanged_after_run")},
                    "same successful preflight SHA, HEAD, branch, machine and main-ref snapshot")

    manifest_path = logs / "manifest.json"
    manifest_hash_path = logs / "manifest.sha256"
    manifest_ok = False
    manifest_actual = {}
    try:
        assert_no_symlink_in_chain(manifest_path, role="manifest_json")
        assert_no_symlink_in_chain(manifest_hash_path, role="manifest_sha256")
        manifest_doc = _read(manifest_path)
        hash_record = manifest_hash_path.read_text(encoding="ascii").strip()
        expected_hash = hash_record.split()[0] if len(hash_record.split()) == 2 and hash_record.split()[1] == "manifest.json" else None
        actual_hash = _sha256(manifest_path)
        manifest_ok = (
            isinstance(manifest_doc, dict)
            and manifest_doc.get("stability") == "STABLE"
            and manifest_doc.get("stable") is True
            and manifest_doc.get("run_id") == runner.get("run_id")
            and manifest_doc.get("head_sha") == runner.get("head_sha")
            and Path(manifest_doc.get("root", "")).resolve() == run_dir.resolve()
            and expected_hash == actual_hash
        )
        manifest_actual = {"stability": manifest_doc.get("stability"), "head_sha": manifest_doc.get("head_sha"),
                           "run_id": manifest_doc.get("run_id"), "manifest_sha256": actual_hash,
                           "recorded_sha256": expected_hash}
    except Exception as exc:
        manifest_actual = {"error": f"{type(exc).__name__}: {exc}"}
    all_ok &= check("stable_manifest_contract", manifest_ok, manifest_actual,
                    {"stability": "STABLE", "head_sha": runner.get("head_sha"),
                     "run_id": runner.get("run_id"), "manifest_sha256_matches": True})
    all_ok &= check("bound_expected_frames", runner["bound_storyboard"]["expected_frames"] == expected_frames,
                    runner["bound_storyboard"]["expected_frames"], expected_frames)
    expected_fps_record = float(bound.get("fps", 12.0))
    all_ok &= check("runner_fps_matches_bound",
                    abs(float(runner.get("smoke_fps", expected_fps_record)) - expected_fps_record) < 1e-8,
                    runner.get("smoke_fps", expected_fps_record), expected_fps_record)
    declared_duration = sum(item["declared_duration_seconds"] for item in bound["shots"])
    normalized_duration = sum(item["effective_duration_seconds"] for item in bound["shots"])
    all_ok &= check("brief_duration_kept_separate",
                    runner["brief_duration_seconds"] == bound["brief_duration_seconds"],
                    {"project_brief": runner["brief_duration_seconds"],
                     "storyboard_brief": bound["brief_duration_seconds"]},
                    "preserved independently from normalized QC timeline")
    all_ok &= check("brief_matches_declared_shots",
                    abs(float(bound["brief_duration_seconds"]) - declared_duration) <= 0.001,
                    {"brief": bound["brief_duration_seconds"], "declared_shots": declared_duration},
                    "difference <= 0.001 seconds")
    all_ok &= check("timeline_from_bound_storyboard",
                    abs(float(bound["timeline_duration_seconds"]) - normalized_duration) <= 1e-9,
                    {"bound_timeline": bound["timeline_duration_seconds"],
                     "sum_effective_shots": normalized_duration},
                    "sum of Binder-normalized shot durations")

    if mode == "negative-sha256":
        failure = next((item for item in evidence if item.get("event") == "render_failed"), None)
        expected_fields = {"criterion", "reason", "actual", "expected"}
        valid_failure = (
            failure is not None
            and failure.get("stage") == "asset_integrity_preflight"
            and failure.get("criterion") == "asset_integrity"
            and failure.get("reason") == "bound_asset_missing_or_hash_mismatch"
            and failure.get("expected") == "all_bound_assets_exist_and_match_sha256"
            and "HASH_MISMATCH" in str(failure.get("actual", ""))
            and expected_fields.issubset(failure)
            and all(failure.get(key) not in (None, "") for key in expected_fields)
        )
        all_ok &= check("original_render_failed_event", valid_failure,
                        failure, {"stage": "asset_integrity_preflight", "criterion": "asset_integrity",
                                  "reason": "bound_asset_missing_or_hash_mismatch", "four_fields": True})
        valid_summary = (
            summary is not None
            and summary.get("render", {}).get("status") == "FAILED"
            and summary.get("render", {}).get("run_id") == (failure.get("run_id") if failure else None)
            and summary.get("qc", {}).get("status") == "NOT_RUN"
            and summary.get("qc", {}).get("failures") == []
        )
        all_ok &= check("pipeline_summary_two_namespaces", valid_summary,
                        summary, {"render.status": "FAILED", "qc.status": "NOT_RUN"})
        source_asset = run_dir / "input" / "assets" / "source.ppm"
        bound_asset_sha = bound["shots"][0].get("primary_asset_sha256")
        actual_asset_sha = _sha256(source_asset) if source_asset.is_file() and not source_asset.is_symlink() else None
        all_ok &= check("negative_post_bind_asset_mutation",
                        actual_asset_sha is not None and actual_asset_sha != bound_asset_sha,
                        actual_asset_sha, "different from bound SHA-256")
        all_ok &= check("negative_no_output_directory", not Path(runner["output_dir"]).exists(),
                        Path(runner["output_dir"]).exists(), False)
        all_ok &= check("negative_project_state", state.get("state") == "FAILED", state.get("state"), "FAILED")
        structural = (
            _is_structural_evidence_block(event_errors)
            or not output_path_ok or not auth_path_ok or not preflight_path_ok
            or not auth_contract_ok or not authorization_binding_ok or not preflight_binding_ok
            or not authorization_window_covers_run or not manifest_ok
        )
        result["verdict"] = "BLOCKED" if structural else ("INTENTIONAL_NEGATIVE_CONFIRMED" if all_ok else "FAILED")
    else:
        output_dir = Path(runner["output_dir"])
        mp4s = sorted(output_dir.glob("render-*.mp4")) if output_dir.is_dir() else []
        expected_name = f"render-{runner.get('renderer_run_id')}.mp4"
        one_output = (len(mp4s) == 1 and mp4s[0].is_file()
                      and not mp4s[0].is_symlink()
                      and mp4s[0].stat().st_size > 0 and mp4s[0].name == expected_name)
        all_ok &= check("fresh_nonempty_mp4", one_output,
                        [str(p) for p in mp4s], f"exactly one nonempty {expected_name}")
        source_asset = run_dir / "input" / "assets" / "source.ppm"
        bound_asset_sha = bound["shots"][0].get("primary_asset_sha256")
        actual_asset_sha = _sha256(source_asset) if source_asset.is_file() and not source_asset.is_symlink() else None
        all_ok &= check("smoke_source_asset_integrity",
                        actual_asset_sha is not None and actual_asset_sha == bound_asset_sha,
                        actual_asset_sha, bound_asset_sha)
        if one_output:
            video = mp4s[0]
            os.environ["W29_PROCESS_LOG"] = str(logs / "processes.jsonl")
            ffprobe = shutil.which("ffprobe")
            ffmpeg = shutil.which("ffmpeg")
            if not ffprobe or not ffmpeg:
                all_ok &= check("ffmpeg_tools_available", False, {"ffmpeg": ffmpeg, "ffprobe": ffprobe}, "both available")
            else:
                try:
                    probe = run_command([
                        ffprobe, "-v", "error", "-count_frames", "-show_entries",
                        "format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,"
                        "sample_aspect_ratio,pix_fmt,nb_read_frames,duration",
                        "-of", "json", str(video)
                    ], timeout_seconds=COMMAND_TIMEOUT_SECONDS)
                    metadata = json.loads(probe.stdout)
                    (logs / "ffprobe.json").write_text(
                        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                    )
                except Exception as exc:
                    all_ok &= check("ffprobe_exit_and_json", False,
                                    {"type": type(exc).__name__, "detail": str(exc)},
                                    "ffprobe exit 0 and valid JSON")
                    metadata = {}
                    probe = None
                streams = metadata.get("streams", [])
                videos = [item for item in streams if item.get("codec_type") == "video"]
                audios = [item for item in streams if item.get("codec_type") == "audio"]
                video_meta = videos[0] if len(videos) == 1 else {}
                try:
                    actual_frames = int(video_meta.get("nb_read_frames", -1))
                except (TypeError, ValueError):
                    actual_frames = -1
                try:
                    duration = float((metadata.get("format") or {}).get("duration", "nan"))
                except (TypeError, ValueError):
                    duration = float("nan")
                fps = video_meta.get("avg_frame_rate")
                try:
                    video_duration = float(video_meta.get("duration", "nan"))
                except (TypeError, ValueError):
                    video_duration = float("nan")
                audio_required = bool(bound["audio_required"])
                if probe is not None:
                    all_ok &= check("ffprobe_exit_and_json", probe.returncode == 0 and isinstance(metadata, dict),
                                    probe.returncode, 0)
                all_ok &= check("video_codec", video_meta.get("codec_name") == "h264", video_meta.get("codec_name"), "h264")
                all_ok &= check("dimensions", (video_meta.get("width"), video_meta.get("height")) == (1920, 1080),
                                (video_meta.get("width"), video_meta.get("height")), (1920, 1080))
                expected_fps = float(bound.get("fps", 12.0))
                fps_ok = False
                if isinstance(fps, str) and "/" in fps:
                    numerator, denominator = fps.split("/", 1)
                    try:
                        fps_ok = int(denominator) != 0 and abs(int(numerator) / int(denominator) - expected_fps) < 1e-8
                    except (ValueError, ZeroDivisionError):
                        fps_ok = False
                all_ok &= check("fps", fps_ok, fps, f"{expected_fps:g}/1")
                all_ok &= check("sar", video_meta.get("sample_aspect_ratio") == "1:1",
                                video_meta.get("sample_aspect_ratio"), "1:1")
                all_ok &= check("pixel_format", video_meta.get("pix_fmt") == "yuv420p",
                                video_meta.get("pix_fmt"), "yuv420p")
                all_ok &= check("decoded_frames", actual_frames == expected_frames, actual_frames, expected_frames)
                all_ok &= check("container_duration", abs(duration - bound["timeline_duration_seconds"]) <= TOLERANCE_SECONDS,
                                duration, bound["timeline_duration_seconds"])
                all_ok &= check("video_stream_duration",
                                abs(video_duration - bound["timeline_duration_seconds"]) <= TOLERANCE_SECONDS,
                                video_duration, bound["timeline_duration_seconds"])
                all_ok &= check("container_video_duration_drift",
                                abs(duration - video_duration) <= TOLERANCE_SECONDS,
                                abs(duration - video_duration), f"<= {TOLERANCE_SECONDS}")
                audio_ok = (len(audios) == 1 and audios[0].get("codec_name") == "aac") if audio_required else len(audios) == 0
                all_ok &= check("audio_contract", audio_ok,
                                [{"codec": a.get("codec_name")} for a in audios],
                                "one AAC stream" if audio_required else "no audio stream")
                try:
                    decode = run_command([ffmpeg, "-v", "error", "-i", str(video), "-f", "null", "-"],
                                         timeout_seconds=COMMAND_TIMEOUT_SECONDS)
                    (logs / "ffmpeg-decode.log").write_text(
                        f"exit_code={decode.returncode}\n{decode.stderr or decode.stdout}", encoding="utf-8"
                    )
                    all_ok &= check("ffmpeg_full_decode", decode.returncode == 0,
                                    {"exit_code": decode.returncode, "stderr": decode.stderr[-800:]}, "exit_code=0")
                except Exception as exc:
                    all_ok &= check("ffmpeg_full_decode", False,
                                    {"type": type(exc).__name__, "detail": str(exc)}, "exit_code=0")
                all_ok &= check("pipeline_qc_pass", summary is not None
                                and summary.get("render", {}).get("status") == "COMPLETED"
                                and summary.get("render", {}).get("run_id") == runner.get("renderer_run_id")
                                and summary.get("qc", {}).get("status") == "PASSED"
                                and summary.get("qc", {}).get("qc_passed") is True
                                and summary.get("qc", {}).get("actual", {}).get("decoded_frames") == expected_frames,
                                summary, {"render.status": "COMPLETED", "render.run_id": runner.get("renderer_run_id"),
                                          "qc.status": "PASSED", "qc_passed": True,
                                          "qc.actual.decoded_frames": expected_frames})
                all_ok &= check("project_ready_for_review", state.get("state") == "READY_FOR_REVIEW",
                                state.get("state"), "READY_FOR_REVIEW")
                render_event = next((item for item in evidence if item.get("event") == "render_complete_pending_qc"), None)
                all_ok &= check("output_sha256_bound_to_render_event",
                                render_event is not None
                                and render_event.get("sha256") == _sha256(video)
                                and render_event.get("path") == str(video)
                                and render_event.get("bytes") == video.stat().st_size,
                                {"sha256": render_event.get("sha256") if render_event else None,
                                 "path": render_event.get("path") if render_event else None,
                                 "bytes": render_event.get("bytes") if render_event else None},
                                {"sha256": _sha256(video), "path": str(video), "bytes": video.stat().st_size})
        structural = (
            _is_structural_evidence_block(event_errors)
            or not output_path_ok or not auth_path_ok or not preflight_path_ok
            or not auth_contract_ok or not authorization_binding_ok or not preflight_binding_ok
            or not authorization_window_covers_run
        )
        result["verdict"] = "BLOCKED" if structural else ("SMOKE_VERIFIED_CANDIDATE" if all_ok else "FAILED")
    _write(logs / "verifier.json", result)
    return result



def verify(run_dir: Path) -> dict:
    """Return BLOCKED evidence instead of crashing on incomplete/malformed run folders."""
    try:
        return _verify_impl(run_dir)
    except Exception as exc:
        result = {
            "run_id": Path(run_dir).name,
            "head_sha": None,
            "mode": None,
            "checked_at_utc7": datetime.now(UTC7).isoformat(timespec="seconds"),
            "checks": [{
                "name": "verifier_input_integrity",
                "passed": False,
                "actual": {"type": type(exc).__name__, "detail": str(exc)},
                "expected": "complete, regular, parseable runtime evidence files",
            }],
            "verdict": "BLOCKED",
        }
        try:
            logs = Path(run_dir) / "logs"
            if logs.is_dir() and not logs.is_symlink():
                _write(logs / "verifier.json", result)
        except OSError:
            pass
        return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", required=True, type=Path)
    args = parser.parse_args()
    result = verify(args.run_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["verdict"] in {"SMOKE_VERIFIED_CANDIDATE", "INTENTIONAL_NEGATIVE_CONFIRMED"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
