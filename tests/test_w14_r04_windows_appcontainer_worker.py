from __future__ import annotations

import os
from pathlib import Path

import pytest

from execution_host.r04_windows_appcontainer_worker import (
    AppContainerWorkerError,
    create_suspended_appcontainer_worker,
)
from execution_host.r04_windows_job_mechanics import WindowsJobMechanics


pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows AppContainer API only")


def test_restricted_appcontainer_worker_is_created_suspended_inside_job():
    system_root = Path(os.environ.get("WINDIR", r"C:\Windows"))
    command = str(system_root / "System32" / "cmd.exe")
    with WindowsJobMechanics() as job:
        app_worker = create_suspended_appcontainer_worker(
            job, command, ["/c", "exit", "0"],
            broker_service_sid=None,
            test_only_allow_missing_broker_sid=True,
        )
        try:
            assert app_worker.appcontainer_sid.startswith("S-1-15-2-")
            assert app_worker.worker.is_in_job(job._job_handle)
            assert app_worker.worker.resume_once() == 1
            assert app_worker.worker.wait_for_exit(15_000)
            assert app_worker.worker.exit_code() == 0
            app_worker.delete_profile_after_exit()
        finally:
            app_worker.worker.close()


def test_production_appcontainer_launch_requires_broker_service_sid():
    with WindowsJobMechanics() as job:
        with pytest.raises(AppContainerWorkerError, match="broker_service_sid_required"):
            create_suspended_appcontainer_worker(
                job, str(Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32" / "cmd.exe"),
                ["/c", "exit", "0"], broker_service_sid=None,
            )
