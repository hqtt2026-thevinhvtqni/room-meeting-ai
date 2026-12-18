"""Bounded subprocess execution with best-effort process-tree cleanup."""
from __future__ import annotations

import json
import math
import os
import signal
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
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


class AuthorizationDeadlineExceeded(TimeoutError):
    """Raised when the RT-002 wall-clock deadline expires."""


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


def _write_process_record(record: dict) -> None:
    target = os.environ.get("W29_PROCESS_LOG")
    if not target:
        return
    path = Path(target)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def run_command(
    args: Sequence[str],
    *,
    timeout_seconds: float = COMMAND_TIMEOUT_SECONDS,
) -> subprocess.CompletedProcess[str]:
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, (int, float))
        or not math.isfinite(float(timeout_seconds))
        or timeout_seconds <= 0
    ):
        raise ValueError("timeout_seconds must be a positive finite number")
    command = [str(part) for part in args]
    deadline_raw = os.environ.get("W29_AUTHORIZATION_DEADLINE_EPOCH")
    deadline_limited = False
    if deadline_raw:
        try:
            remaining = float(deadline_raw) - time.time()
        except ValueError as exc:
            raise ValueError("W29_AUTHORIZATION_DEADLINE_EPOCH must be a Unix timestamp") from exc
        if not math.isfinite(remaining) or remaining <= 0:
            raise AuthorizationDeadlineExceeded("authorization_expired_mid_run")
        deadline_limited = remaining < float(timeout_seconds)
        timeout_seconds = min(float(timeout_seconds), remaining)
    popen_kwargs = {
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "text": True,
    }
    if os.name == "nt":
        popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        popen_kwargs["start_new_session"] = True
    started_at = datetime.now(timezone.utc).isoformat()
    started_clock = time.monotonic()
    proc = subprocess.Popen(command, **popen_kwargs)
    try:
        stdout, stderr = proc.communicate(timeout=float(timeout_seconds))
    except subprocess.TimeoutExpired as exc:
        _terminate_process_tree(proc)
        try:
            stdout, stderr = proc.communicate(timeout=10)
        except subprocess.TimeoutExpired as final_timeout:
            for pipe in (proc.stdout, proc.stderr):
                if pipe is not None:
                    try:
                        pipe.close()
                    except OSError:
                        pass
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    proc.kill()
                except OSError:
                    pass
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
            stdout = final_timeout.output or exc.output or ""
            stderr = final_timeout.stderr or exc.stderr or ""
        stdout_text = stdout if isinstance(stdout, str) else ""
        stderr_text = stderr if isinstance(stderr, str) else ""
        _write_process_record({
            "started_at_utc": started_at,
            "elapsed_seconds": round(time.monotonic() - started_clock, 3),
            "command": command,
            "timeout_seconds": float(timeout_seconds),
            "return_code": proc.returncode,
            "status": "TIMEOUT",
            "stdout": stdout_text,
            "stderr": stderr_text,
        })
        if deadline_limited:
            raise AuthorizationDeadlineExceeded("authorization_expired_mid_run") from exc
        raise CommandTimeoutError(
            command, float(timeout_seconds), stdout_text, stderr_text,
        ) from exc
    _write_process_record({
        "started_at_utc": started_at,
        "elapsed_seconds": round(time.monotonic() - started_clock, 3),
        "command": command,
        "timeout_seconds": float(timeout_seconds),
        "return_code": proc.returncode,
        "status": "COMPLETED",
        "stdout": stdout or "",
        "stderr": stderr or "",
    })
    return subprocess.CompletedProcess(command, proc.returncode, stdout, stderr)
