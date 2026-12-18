from pathlib import Path

import pytest

from video_studio.models import JobState, VideoBrief, VideoProject
from video_studio.qc import run_storyboard_qc
from video_studio.storyboard import BoundStoryboard


def _storyboard(audio_required=True):
    class Shot:
        num_frames = 120
    return BoundStoryboard(
        project_id="qc-test", aspect_ratio="16:9", width=1920, height=1080,
        fps=24, video_codec="h264", audio_codec="aac",
        shots=(Shot(),), timeline_duration_seconds=5.0,
        audio_required=audio_required,
    )


def _metadata():
    return {
        "format": {"duration": "5.000000"},
        "streams": [
            {
                "index": 0, "codec_type": "video", "codec_name": "h264",
                "width": 1920, "height": 1080, "sample_aspect_ratio": "1:1",
                "pix_fmt": "yuv420p", "duration": "5.000000",
                "nb_read_frames": "120",
            },
            {
                "index": 1, "codec_type": "audio", "codec_name": "aac",
                "sample_rate": "48000", "channels": 2, "channel_layout": "stereo",
                "duration": "5.000000",
            },
        ],
    }


def _project(tmp_path: Path):
    final = tmp_path / "final.mp4"
    final.write_bytes(b"mock mp4 bytes")
    project = VideoProject("qc-test", VideoBrief("title", "goal", 5))
    project.artifacts["final_video"] = str(final)
    project.state = JobState.QC_PENDING
    return project, final


def _run(monkeypatch, metadata, *, decode_code=0, decode_detail=""):
    import video_studio.qc as qc
    monkeypatch.setattr(qc, "_run_probe_for_storyboard", lambda path, ffprobe: (metadata, None))
    monkeypatch.setattr(qc, "_run_decode_for_storyboard", lambda path, ffmpeg: (decode_code, decode_detail))
    return qc


def test_storyboard_qc_pass_records_verified_values(tmp_path, monkeypatch):
    project, _ = _project(tmp_path)
    qc = _run(monkeypatch, _metadata())
    qc.run_storyboard_qc(project, _storyboard(), ffprobe_path="ffprobe", ffmpeg_path="ffmpeg")
    evidence = project.evidence[-1]
    assert project.state == JobState.READY_FOR_REVIEW
    assert evidence["qc_passed"] is True
    assert evidence["failures"] == []
    assert evidence["verified"]["video_codec"] == "h264"
    assert evidence["verified"]["dimensions"] == "1920x1080"
    assert evidence["verified"]["sar"] == "1:1"
    assert evidence["verified"]["pixel_format"] == "yuv420p"
    assert evidence["verified"]["decoded_frames"] == 120
    assert evidence["verified"]["container_duration_deviation"] == {
        "measured": "5.0000s", "deviation": "0.0000s", "absolute_deviation": "0.0000s"
    }
    assert evidence["verified"]["video_duration_deviation"] == {
        "measured": "5.0000s", "deviation": "0.0000s", "absolute_deviation": "0.0000s"
    }
    assert evidence["verified"]["container_video_duration_drift"] == "0.0000s"
    assert evidence["verified"]["duration_tolerance"] == "0.5000s"


@pytest.mark.parametrize(
    "mutate,criterion,reason,actual,expected",
    [
        (lambda m: m["streams"].__setitem__(0, {"codec_type": "audio", "codec_name": "aac"}), "codec", "missing_video_stream", None, "at_least_1_video_stream"),
        (lambda m: m["streams"][0].update(codec_name="hevc"), "codec", "video_codec_mismatch", "hevc", "h264"),
        (lambda m: m["streams"].pop(), "codec", "missing_required_audio_stream", None, "aac"),
        (lambda m: m["streams"][1].update(codec_name="opus"), "codec", "audio_codec_mismatch", "opus", "aac"),
        (lambda m: m["streams"][0].update(width=1280), "dimensions_sar", "resolution_mismatch", "1280x1080", "1920x1080"),
        (lambda m: m["streams"][0].update(sample_aspect_ratio="4:3"), "dimensions_sar", "sar_mismatch", "4:3", "1:1"),
        (lambda m: m["format"].update(duration="6.0"), "duration", "duration_mismatch",
         {"measured": "6.0000s", "deviation": "1.0000s", "absolute_deviation": "1.0000s"},
         {"timeline_duration": "5.0000s", "tolerance": "+/-0.5000s"}),
        (lambda m: m["streams"][0].update(duration="6.0"), "duration", "container_stream_duration_drift",
         {"container": "5.0000s", "video_stream": "6.0000s", "absolute_drift": "1.0000s"},
         {"maximum_container_stream_drift": "0.5000s"}),
        (lambda m: m["streams"][0].update(pix_fmt="yuv444p"), "pixel_format", "pixel_format_mismatch", "yuv444p", "yuv420p"),
        (lambda m: m["streams"][0].update(nb_read_frames="119"), "decode_frames", "decoded_frame_count_mismatch", 119, 120),
    ],
)
def test_storyboard_qc_records_specific_failures(
    tmp_path, monkeypatch, mutate, criterion, reason, actual, expected
):
    project, _ = _project(tmp_path)
    metadata = _metadata()
    mutate(metadata)
    qc = _run(monkeypatch, metadata)
    qc.run_storyboard_qc(project, _storyboard(), ffprobe_path="ffprobe", ffmpeg_path="ffmpeg")
    assert project.state == JobState.FAILED
    failures = project.evidence[-1]["failures"]
    assert {
        "criterion": criterion, "reason": reason,
        "actual": actual, "expected": expected,
    } in failures


def test_decode_nonzero_exit_is_failure_even_when_probe_frame_count_matches(tmp_path, monkeypatch):
    project, _ = _project(tmp_path)
    qc = _run(monkeypatch, _metadata(), decode_code=1, decode_detail="corrupt bitstream")
    qc.run_storyboard_qc(project, _storyboard(), ffprobe_path="ffprobe", ffmpeg_path="ffmpeg")
    failure = next(f for f in project.evidence[-1]["failures"] if f["reason"] == "ffmpeg_decode_failed")
    assert failure["criterion"] == "decode_frames"
    assert failure["actual"].startswith("exit_code=1")
    assert failure["expected"] == "exit_code=0"


def test_probe_failure_populates_all_probe_criteria_instead_of_pass(tmp_path, monkeypatch):
    import video_studio.qc as qc
    project, _ = _project(tmp_path)
    monkeypatch.setattr(qc, "_run_probe_for_storyboard", lambda path, ffprobe: (None, "ffprobe_exit_code=2"))
    monkeypatch.setattr(qc, "_run_decode_for_storyboard", lambda path, ffmpeg: (0, ""))
    qc.run_storyboard_qc(project, _storyboard(), ffprobe_path="ffprobe", ffmpeg_path="ffmpeg")
    failures = project.evidence[-1]["failures"]
    for criterion in ("codec", "dimensions_sar", "duration", "pixel_format", "decode_frames"):
        assert any(item["criterion"] == criterion for item in failures)
    assert project.state == JobState.FAILED


def test_audio_not_required_does_not_fail_when_audio_stream_absent(tmp_path, monkeypatch):
    project, _ = _project(tmp_path)
    metadata = _metadata()
    metadata["streams"].pop()
    qc = _run(monkeypatch, metadata)
    qc.run_storyboard_qc(project, _storyboard(audio_required=False), ffprobe_path="ffprobe", ffmpeg_path="ffmpeg")
    assert project.state == JobState.READY_FOR_REVIEW
    assert project.evidence[-1]["qc_passed"] is True


def test_missing_audio_stream_fails_when_required(tmp_path, monkeypatch):
    project, _ = _project(tmp_path)
    metadata = _metadata()
    metadata["streams"].pop()
    qc = _run(monkeypatch, metadata)
    qc.run_storyboard_qc(project, _storyboard(audio_required=True), ffprobe_path="ffprobe", ffmpeg_path="ffmpeg")
    assert {
        "criterion": "codec", "reason": "missing_required_audio_stream",
        "actual": None, "expected": "aac",
    } in project.evidence[-1]["failures"]



def test_every_qc_failure_has_the_four_field_contract(tmp_path, monkeypatch):
    project, _ = _project(tmp_path)
    metadata = _metadata()
    metadata["streams"][0].update(codec_name="hevc", width=1280, pix_fmt="yuv444p", nb_read_frames="119")
    metadata["format"]["duration"] = "7.0"
    qc = _run(monkeypatch, metadata, decode_code=1, decode_detail="decode error")

    qc.run_storyboard_qc(
        project, _storyboard(), ffprobe_path="ffprobe", ffmpeg_path="ffmpeg"
    )

    failures = project.evidence[-1]["failures"]
    assert project.state == JobState.FAILED
    assert failures
    assert all(set(item) == {"criterion", "reason", "actual", "expected"} for item in failures)


def test_missing_final_video_records_four_fields_for_all_five_criteria(tmp_path):
    project = VideoProject("qc-test", VideoBrief("title", "goal", 5))
    project.state = JobState.QC_PENDING

    run_storyboard_qc(project, _storyboard())

    failures = project.evidence[-1]["failures"]
    assert project.state == JobState.FAILED
    assert {item["criterion"] for item in failures} == {
        "codec", "dimensions_sar", "duration", "pixel_format", "decode_frames"
    }
    assert all(set(item) == {"criterion", "reason", "actual", "expected"} for item in failures)

def test_storyboard_qc_probe_timeout_is_a_structured_qc_failure(tmp_path, monkeypatch):
    import video_studio.qc as qc
    from video_studio.process_runner import CommandTimeoutError

    def timeout(*args, **kwargs):
        raise CommandTimeoutError(["ffprobe", "input.mp4"], 7.0, stderr="hung")

    monkeypatch.setattr(qc, "run_command", timeout)
    metadata, error = qc._run_probe_for_storyboard(tmp_path / "input.mp4", "ffprobe")
    assert metadata is None
    assert error.startswith("ffprobe_timeout")


def test_storyboard_qc_decode_timeout_is_not_treated_as_success(tmp_path, monkeypatch):
    import video_studio.qc as qc
    from video_studio.process_runner import CommandTimeoutError

    def timeout(*args, **kwargs):
        raise CommandTimeoutError(["ffmpeg", "input.mp4"], 7.0, stderr="hung")

    monkeypatch.setattr(qc, "run_command", timeout)
    exit_code, detail = qc._run_decode_for_storyboard(tmp_path / "input.mp4", "ffmpeg")
    assert exit_code == -2
    assert "ffmpeg_decode_timeout" in detail

def test_storyboard_qc_probe_and_decode_timeouts_fail_closed(tmp_path, monkeypatch):
    import video_studio.qc as qc
    project, _ = _project(tmp_path)
    monkeypatch.setattr(qc, "_run_probe_for_storyboard",
                        lambda path, ffprobe: (None, "ffprobe_timeout timeout_seconds=300"))
    monkeypatch.setattr(qc, "_run_decode_for_storyboard",
                        lambda path, ffmpeg: (-2, "ffmpeg_decode_timeout timeout_seconds=300"))

    qc.run_storyboard_qc(project, _storyboard(), ffprobe_path="ffprobe", ffmpeg_path="ffmpeg")

    failures = project.evidence[-1]["failures"]
    assert project.state == JobState.FAILED
    assert any(f["reason"] == "metadata_probe_failed" and "ffprobe_timeout" in str(f["actual"]) for f in failures)
    assert any(f["reason"] == "ffmpeg_decode_failed" and "ffmpeg_decode_timeout" in str(f["actual"]) for f in failures)
    assert all(set(f) == {"criterion", "reason", "actual", "expected"} for f in failures)
