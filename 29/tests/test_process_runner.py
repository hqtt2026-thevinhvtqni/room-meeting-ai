import subprocess

import pytest

import video_studio.process_runner as runner


def test_run_command_passes_timeout_to_communicate(monkeypatch):
    class FakeProcess:
        pid = 123
        returncode = 0
        def __init__(self, *args, **kwargs):
            self.kwargs = kwargs
        def communicate(self, timeout=None):
            assert timeout == 2.5
            return "out", "err"
        def poll(self):
            return self.returncode

    monkeypatch.setattr(runner.subprocess, "Popen", FakeProcess)
    result = runner.run_command(["tool", "--version"], timeout_seconds=2.5)
    assert result.returncode == 0
    assert result.stdout == "out"


def test_run_command_terminates_process_tree_on_timeout(monkeypatch):
    class FakeProcess:
        pid = 456
        returncode = None
        calls = 0
        def __init__(self, *args, **kwargs):
            pass
        def communicate(self, timeout=None):
            self.calls += 1
            if self.calls == 1:
                raise subprocess.TimeoutExpired("tool", timeout, output="partial")
            self.returncode = -9
            return "partial", "timed out"
        def poll(self):
            return self.returncode
        def kill(self):
            self.returncode = -9

    process = FakeProcess()
    monkeypatch.setattr(runner.subprocess, "Popen", lambda *a, **k: process)
    monkeypatch.setattr(runner, "_terminate_process_tree", lambda proc: setattr(proc, "returncode", -9))
    with pytest.raises(runner.CommandTimeoutError, match="subprocess_timeout") as caught:
        runner.run_command(["tool"], timeout_seconds=0.01)
    assert caught.value.timeout_seconds == 0.01
    assert "tool" in caught.value.args_command


@pytest.mark.parametrize("value", [0, -1, True, None])
def test_run_command_rejects_invalid_timeout(value):
    with pytest.raises(ValueError, match="positive number"):
        runner.run_command(["tool"], timeout_seconds=value)
