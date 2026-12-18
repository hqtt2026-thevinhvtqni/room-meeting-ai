import json
import subprocess

import pytest

import video_studio.process_runner as runner


def test_run_command_passes_timeout_to_communicate(monkeypatch):
    class FakeProcess:
        pid = 123
        returncode = 0
        def __init__(self, *args, **kwargs):
            self.kwargs = kwargs
            assert kwargs.get("stdout") == subprocess.PIPE
            assert kwargs.get("stderr") == subprocess.PIPE
            assert kwargs.get("text") is True
            assert "capture_output" not in kwargs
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


@pytest.mark.parametrize("value", [0, -1, True, None, float("nan"), float("inf")])
def test_run_command_rejects_invalid_timeout(value):
    with pytest.raises(ValueError, match="positive number"):
        runner.run_command(["tool"], timeout_seconds=value)


def test_timeout_config_reads_environment(monkeypatch):
    monkeypatch.setenv("W29_SUBPROCESS_TIMEOUT_SECONDS", "42.5")
    assert runner._load_timeout_seconds() == 42.5


def test_run_command_writes_one_jsonl_process_record(tmp_path, monkeypatch):
    class FakeProcess:
        pid = 789
        returncode = 0
        def __init__(self, *args, **kwargs):
            pass
        def communicate(self, timeout=None):
            return "version", ""
        def poll(self):
            return 0

    log_path = tmp_path / "logs" / "processes.jsonl"
    monkeypatch.setenv("W29_PROCESS_LOG", str(log_path))
    monkeypatch.setattr(runner.subprocess, "Popen", FakeProcess)

    runner.run_command(["tool", "-version"], timeout_seconds=5)
    records = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
    assert len(records) == 1
    assert records[0]["command"] == ["tool", "-version"]
    assert records[0]["status"] == "COMPLETED"
    assert records[0]["return_code"] == 0


def test_timeout_cleanup_never_uses_unbounded_wait(monkeypatch):
    class Pipe:
        closed = False
        def close(self):
            self.closed = True

    class FakeProcess:
        pid = 901
        returncode = None
        stdout = Pipe()
        stderr = Pipe()
        waits = 0
        def __init__(self, *args, **kwargs):
            self.waits = 0
        def communicate(self, timeout=None):
            raise subprocess.TimeoutExpired("tool", timeout, output="partial")
        def poll(self):
            return self.returncode
        def kill(self):
            self.returncode = -9
        def wait(self, timeout=None):
            self.waits += 1
            if self.waits == 1:
                raise subprocess.TimeoutExpired("tool", timeout)
            return self.returncode

    process = FakeProcess()
    monkeypatch.setattr(runner.subprocess, "Popen", lambda *a, **k: process)
    monkeypatch.setattr(runner, "_terminate_process_tree", lambda proc: None)
    with pytest.raises(runner.CommandTimeoutError):
        runner.run_command(["tool"], timeout_seconds=0.01)
    assert process.stdout.closed and process.stderr.closed
    assert process.returncode == -9
