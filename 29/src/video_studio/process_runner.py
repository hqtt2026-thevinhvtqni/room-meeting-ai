"""Bounded subprocess execution with best-effort process-tree cleanup."""
from __future__ import annotations

import math
import os
import signal
import subprocess
from typing import Sequence

def _load_timeout_seconds() -> float:
    raw = os.environ.get("W29_SUBPROCESS_TIMEOUT_SECONDS", "300")
    try:
        value = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError("W29_SUBPROCESS_TIMEOUT_SECONDS must be a positive finite number") from exc
    if not math.isfinite(value) or value <= 0:
        raise ValueError("W29_SUBPROCESS_TIMEOUT_SECONDS must be a positive finite number")
    return value


COMMAND_TIMEOUT_SECONDS = _load_timeout_seconds()


class CommandTimeoutError(TimeoutError):
    def __init__(self, args: Sequence[str], timeout_seconds: float, stdout: str = "", stderr: str = ""):
        self.args_command = tuple(str(part) for part in args)
        self.timeout_seconds = timeout_seconds
        self.stdout_text = stdout or ""
        self.stderr_text = stderr or ""
        super().__init__(
            f"subprocess_timeout timeout_seconds={timeout_seconds:g} "
            f"command={self.args_command!r}"
        )


def _terminate_process_tree(proc: subprocess.Popen[str]) -> None:
    """Terminate the process group/tree; fall back to killing the direct child."""
    if proc.poll() is not None:
        return
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                capture_output=True, text=True, timeout=10, check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            pass
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (OSError, ProcessLookupError):
            pass
    if proc.poll() is None:
        try:
            proc.kill()
        except OSError:
            pass


def run_command(
    args: Sequence[str],
    *,
    timeout_seconds: float = COMMAND_TIMEOUT_SECONDS,
) -> subprocess.CompletedProcess[str]:
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be a positive number")
    command = [str(part) for part in args]
    popen_kwargs = {
        "capture_output": True,
        "text": True,
    }
    if os.name == "nt":
        popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        popen_kwargs["start_new_session"] = True
    proc = subprocess.Popen(command, **popen_kwargs)
    try:
        stdout, stderr = proc.communicate(timeout=float(timeout_seconds))
    except subprocess.TimeoutExpired as exc:
        _terminate_process_tree(proc)
        try:
            stdout, stderr = proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()
        raise CommandTimeoutError(
            command, float(timeout_seconds),
            stdout if isinstance(stdout, str) else "",
            stderr if isinstance(stderr, str) else "",
        ) from exc
    return subprocess.CompletedProcess(command, proc.returncode, stdout, stderr)
