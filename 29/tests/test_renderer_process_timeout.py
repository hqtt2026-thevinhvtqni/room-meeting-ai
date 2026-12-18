import pytest

from video_studio import renderer
from video_studio.process_runner import CommandTimeoutError


def test_legacy_renderer_uses_bounded_process_runner(monkeypatch):
    seen = {}

    def fake_run(command, *, timeout_seconds):
        seen["command"] = command
        seen["timeout_seconds"] = timeout_seconds
        return type("Result", (), {"returncode": 0, "stderr": "", "stdout": ""})()

    monkeypatch.setattr(renderer, "run_command", fake_run)
    renderer._run(["ffmpeg", "-version"])
    assert seen["command"] == ["ffmpeg", "-version"]
    assert seen["timeout_seconds"] == renderer.COMMAND_TIMEOUT_SECONDS


def test_legacy_renderer_propagates_structured_timeout(monkeypatch):
    timeout = CommandTimeoutError(["ffmpeg", "-i", "input"], 2.0, "", "timeout")

    def fake_run(command, *, timeout_seconds):
        raise timeout

    monkeypatch.setattr(renderer, "run_command", fake_run)
    with pytest.raises(CommandTimeoutError):
        renderer._run(["ffmpeg", "-i", "input"])
