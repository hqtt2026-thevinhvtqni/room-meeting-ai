from concurrent.futures import ThreadPoolExecutor

import pytest

from execution_host.dispatch_ledger import DurableDispatchLedger, LedgerConflict


def test_claim_is_durable_across_ledger_restart_and_never_reissued(tmp_path):
    path = tmp_path / "state" / "w14.sqlite3"
    first = DurableDispatchLedger(path)
    args = {
        "grant_id": "GRANT-" + "a" * 32,
        "execution_id": "exec-001",
        "work_id": "W70",
        "request": {"command": ["python", "task.py"], "timeout_seconds": 30},
    }
    assert first.claim(**args)["decision"] == "CLAIMED"

    restarted = DurableDispatchLedger(path)
    replay = restarted.claim(**args)
    assert replay == {"decision": "IN_DOUBT", "state": "DISPATCH_COMMITTED"}


def test_completed_request_replays_recorded_result_without_dispatch(tmp_path):
    ledger = DurableDispatchLedger(tmp_path / "ledger.sqlite3")
    args = {
        "grant_id": "GRANT-" + "b" * 32,
        "execution_id": "exec-002",
        "work_id": "W70",
        "request": {"command": ["python", "task.py"]},
    }
    assert ledger.claim(**args)["decision"] == "CLAIMED"
    result = {"status": "PASS", "execution_id": "exec-002"}
    ledger.complete(grant_id=args["grant_id"], execution_id=args["execution_id"], result=result)
    assert ledger.claim(**args) == {"decision": "REPLAY", "result": result}


def test_same_execution_key_with_changed_payload_is_rejected(tmp_path):
    ledger = DurableDispatchLedger(tmp_path / "ledger.sqlite3")
    base = {
        "grant_id": "GRANT-" + "c" * 32,
        "execution_id": "exec-003",
        "work_id": "W70",
        "request": {"command": ["python", "one.py"]},
    }
    ledger.claim(**base)
    changed = dict(base, request={"command": ["python", "two.py"]})
    with pytest.raises(LedgerConflict):
        ledger.claim(**changed)


def test_concurrent_duplicate_claims_have_one_winner(tmp_path):
    ledger = DurableDispatchLedger(tmp_path / "ledger.sqlite3")
    args = {
        "grant_id": "GRANT-" + "d" * 32,
        "execution_id": "exec-004",
        "work_id": "W70",
        "request": {"command": ["python", "task.py"]},
    }
    with ThreadPoolExecutor(max_workers=12) as pool:
        decisions = list(pool.map(lambda _: ledger.claim(**args)["decision"], range(12)))
    assert decisions.count("CLAIMED") == 1
    assert decisions.count("IN_DOUBT") == 11


def test_completion_requires_existing_dispatch_claim(tmp_path):
    ledger = DurableDispatchLedger(tmp_path / "ledger.sqlite3")
    with pytest.raises(RuntimeError, match="completion_transition_rejected"):
        ledger.complete(
            grant_id="GRANT-" + "e" * 32,
            execution_id="missing",
            result={"status": "PASS"},
        )

# The CI workflow runs this ledger contract suite on the isolated W14 candidate branch.

# CI dependency pin refresh: retain this contract suite as a branch push trigger.

# CI refresh after Core TestClient dependency pinning.

# Trigger CI after adding uvicorn for Core HTTP entrypoint tests.

# CI rerun after adding PyYAML for Core HTTP entrypoint tests.

# Include W14 HTTP route integration coverage in CI.

# Trigger Windows ledger/digest CI validation.
