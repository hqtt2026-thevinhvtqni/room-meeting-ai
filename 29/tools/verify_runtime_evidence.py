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

UTC7 = timezone(timedelta(hours=7))
TOLERANCE_SECONDS = 0.5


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


def verify(run_dir: Path) -> dict:
    run_dir = run_dir.resolve()
    logs = run_dir / "logs"
    runner = _read(logs / "runner.json")
    evidence = _read(logs / "project-evidence.json")
    state = _read(logs / "project-state.json")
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
    expected_frames = sum(item["num_frames"] for item in bound["shots"])
    all_ok = True
    all_ok &= check("run_id_matches_directory", run_dir.name == runner["run_id"],
                    run_dir.name, runner["run_id"])
    all_ok &= check("head_sha_format", len(runner["head_sha"]) == 40
                    and all(ch in "0123456789abcdef" for ch in runner["head_sha"]),
                    runner["head_sha"], "40 lowercase hexadecimal characters")
    auth_path = Path(runner.get("authorization_file", ""))
    preflight_path = Path(runner.get("preflight_json", ""))
    auth_hash = _sha256(auth_path) if auth_path.is_file() else None
    preflight_hash = _sha256(preflight_path) if preflight_path.is_file() else None
    all_ok &= check("authorization_file_binding",
                    auth_hash is not None
                    and auth_hash == runner.get("authorization_file_sha256")
                    and runner.get("authorization_file_unchanged_after_run") is True
                    and runner.get("authorization_still_in_window_after_run") is True,
                    {"sha256": auth_hash, "unchanged": runner.get("authorization_file_unchanged_after_run"),
                     "in_window": runner.get("authorization_still_in_window_after_run")},
                    "authorization hash unchanged and window valid after run")
    preflight_doc = _read(preflight_path) if preflight_hash else {}
    all_ok &= check("preflight_file_binding",
                    preflight_hash is not None
                    and preflight_hash == runner.get("preflight_json_sha256")
                    and runner.get("preflight_file_unchanged_after_run") is True
                    and preflight_doc.get("verdict") == "PREFLIGHT_READY_CANDIDATE"
                    and preflight_doc.get("head_sha") == runner["head_sha"],
                    {"sha256": preflight_hash, "verdict": preflight_doc.get("verdict"),
                     "head_sha": preflight_doc.get("head_sha"),
                     "unchanged": runner.get("preflight_file_unchanged_after_run")},
                    "same successful preflight SHA and HEAD")
    all_ok &= check("bound_expected_frames", runner["bound_storyboard"]["expected_frames"] == expected_frames,
                    runner["bound_storyboard"]["expected_frames"], expected_frames)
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
        actual_asset_sha = _sha256(source_asset) if source_asset.is_file() else None
        all_ok &= check("negative_post_bind_asset_mutation",
                        actual_asset_sha is not None and actual_asset_sha != bound_asset_sha,
                        actual_asset_sha, "different from bound SHA-256")
        all_ok &= check("negative_no_output_directory", not Path(runner["output_dir"]).exists(),
                        Path(runner["output_dir"]).exists(), False)
        all_ok &= check("negative_project_state", state.get("state") == "FAILED", state.get("state"), "FAILED")
        result["verdict"] = "INTENTIONAL_NEGATIVE_CONFIRMED" if all_ok else "FAILED"
    else:
        output_dir = Path(runner["output_dir"])
        mp4s = sorted(output_dir.glob("render-*.mp4")) if output_dir.is_dir() else []
        expected_name = f"render-{runner.get('renderer_run_id')}.mp4"
        one_output = (len(mp4s) == 1 and mp4s[0].is_file()
                      and mp4s[0].stat().st_size > 0 and mp4s[0].name == expected_name)
        all_ok &= check("fresh_nonempty_mp4", one_output,
                        [str(p) for p in mp4s], f"exactly one nonempty {expected_name}")
        source_asset = run_dir / "input" / "assets" / "source.ppm"
        bound_asset_sha = bound["shots"][0].get("primary_asset_sha256")
        actual_asset_sha = _sha256(source_asset) if source_asset.is_file() else None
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
                actual_frames = int(video_meta.get("nb_read_frames", -1))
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
                all_ok &= check("fps", fps == "12/1", fps, "12/1")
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
        result["verdict"] = "SMOKE_VERIFIED_CANDIDATE" if all_ok else "FAILED"
    _write(logs / "verifier.json", result)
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
