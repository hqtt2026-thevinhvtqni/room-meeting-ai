from __future__ import annotations

import os
import sys

import pytest

from execution_host.r04_windows_job_mechanics import WindowsJobMechanics


pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows Job Object API only")


def test_worker_is_contained_at_creation_and_resume_returns_one():
    with WindowsJobMechanics() as job:
        worker = job.create_suspended(
            sys.executable, ["-c", "import time; time.sleep(0.05)"]
        )
        try:
            assert worker.pid > 0
            assert worker.is_in_job(job._job_handle)
            assert worker.resume_once() == 1
            assert worker.wait_for_exit(10_000)
            assert worker.exit_code() == 0
        finally:
            worker.close()


def test_kill_on_job_close_terminates_even_a_suspended_worker():
    job = WindowsJobMechanics()
    worker = job.create_suspended(
        sys.executable, ["-c", "import time; time.sleep(30)"]
    )
    try:
        assert worker.is_in_job(job._job_handle)
        job.close()
        assert worker.wait_for_exit(10_000)
    finally:
        worker.close()
        job.close()
