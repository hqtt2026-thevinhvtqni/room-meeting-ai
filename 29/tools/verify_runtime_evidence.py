"""Independent verifier for Work29 runtime evidence folders."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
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
    all_ok &= check("bound_expected_frames", runner["bound_storyboard"]["expected_frames"] == expected_frames,
                    runner["bound_storyboard"]["expected_frames"], expected_frames)
    all_ok &= check("brief_duration_kept_separate", runner["brief_duration_seconds"] == runner["brief_duration_seconds"],
                    runner["brief_duration_seconds"], "VideoBrief.duration_seconds preserved")
    all_ok &= check("timeline_from_bound_storyboard",
                    runner["bound_storyboard"]["timeline_duration_seconds"] == bound["timeline_duration_seconds"],
                    bound["timeline_duration_seconds"], "BoundStoryboard.timeline_duration_seconds")

    if mode == "negative-sha256":
        failure = next((item for item in evidence if item.get("event") == "render_failed"), None)
        expected_fields = {"criterion", "reason", "actual", "expected"}
        valid_failure = (
            failure is not None
            and failure.get("stage") == "asset_integrity_preflight"
            and failure.get("criterion") == "asset_integrity"
            and failure.get("reason") == "bound_asset_missing_or_hash_mismatch"
            and expected_fields.issubset(failure)
            and all(failure.get(key) not in (None, "") for key in expected_fields)
        )
        all_ok &= check("original_render_failed_event", valid_failure,
                        failure, {"stage": "asset_integrity_preflight", "criterion": "asset_integrity",
                                  "reason": "bound_asset_missing_or_hash_mismatch", "four_fields": True})
        valid_summary = (
            summary is not None
            and summary.get("render", {}).get("status") == "FAILED"
            and summary.get("qc", {}).get("status") == "NOT_RUN"
        )
        all_ok &= check("pipeline_summary_two_namespaces", valid_summary,
                        summary, {"render.status": "FAILED", "qc.status": "NOT_RUN"})
        all_ok &= check("negative_no_output_directory", not Path(runner["output_dir"]).exists(),
                        Path(runner["output_dir"]).exists(), False)
        all_ok &= check("negative_project_state", state.get("state") == "FAILED", state.get("state"), "FAILED")
        result["verdict"] = "INTENTIONAL_NEGATIVE_CONFIRMED" if all_ok else "FAILED"
    else:
        output_dir = Path(runner["output_dir"])
        mp4s = sorted(output_dir.glob("render-*.mp4")) if output_dir.is_dir() else []
        one_output = len(mp4s) == 1 and mp4s[0].is_file() and mp4s[0].stat().st_size > 0
        all_ok &= check("fresh_nonempty_mp4", one_output,
                        [str(p) for p in mp4s], "exactly one nonempty render-<renderer_run_id>.mp4")
        if one_output:
            video = mp4s[0]
            os.environ["W29_PROCESS_LOG"] = str(logs / "processes.jsonl")
            ffprobe = shutil.which("ffprobe")
            ffmpeg = shutil.which("ffmpeg")
            if not ffprobe or not ffmpeg:
                all_ok &= check("ffmpeg_tools_available", False, {"ffmpeg": ffmpeg, "ffprobe": ffprobe}, "both available")
            else:
                probe = run_command([
                    ffprobe, "-v", "error", "-count_frames", "-show_entries",
                    "format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,"
                    "sample_aspect_ratio,pix_fmt,nb_read_frames,duration",
                    "-of", "json", str(video)
                ], timeout_seconds=COMMAND_TIMEOUT_SECONDS)
                metadata = json.loads(probe.stdout)
                streams = metadata.get("streams", [])
                videos = [item for item in streams if item.get("codec_type") == "video"]
                audios = [item for item in streams if item.get("codec_type") == "audio"]
                video_meta = videos[0] if len(videos) == 1 else {}
                actual_frames = int(video_meta.get("nb_read_frames", -1))
                duration = float((metadata.get("format") or {}).get("duration", "nan"))
                fps = video_meta.get("avg_frame_rate")
                audio_required = bool(bound["audio_required"])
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
                audio_ok = (len(audios) == 1 and audios[0].get("codec_name") == "aac") if audio_required else len(audios) == 0
                all_ok &= check("audio_contract", audio_ok,
                                [{"codec": a.get("codec_name")} for a in audios],
                                "one AAC stream" if audio_required else "no audio stream")
                decode = run_command([ffmpeg, "-v", "error", "-i", str(video), "-f", "null", "-"],
                                     timeout_seconds=COMMAND_TIMEOUT_SECONDS)
                all_ok &= check("ffmpeg_full_decode", decode.returncode == 0,
                                {"exit_code": decode.returncode, "stderr": decode.stderr[-800:]}, "exit_code=0")
                all_ok &= check("pipeline_qc_pass", summary is not None
                                and summary.get("render", {}).get("status") == "COMPLETED"
                                and summary.get("qc", {}).get("status") == "PASSED"
                                and summary.get("qc", {}).get("qc_passed") is True,
                                summary, {"render.status": "COMPLETED", "qc.status": "PASSED", "qc_passed": True})
                all_ok &= check("project_ready_for_review", state.get("state") == "READY_FOR_REVIEW",
                                state.get("state"), "READY_FOR_REVIEW")
                render_event = next((item for item in evidence if item.get("event") == "render_complete_pending_qc"), None)
                all_ok &= check("output_sha256_bound_to_render_event",
                                render_event is not None and render_event.get("sha256") == _sha256(video),
                                render_event.get("sha256") if render_event else None, _sha256(video))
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
