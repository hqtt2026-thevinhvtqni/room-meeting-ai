import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from execution_host.w10_dispatch import dispatch_to_w10
from execution_host.core_grant import CoreGrantDenied, CoreGrantUnavailable
from execution_host.w10_pipe_client import W10PipeOutcomeUnknown


class FakeLedger:
    def __init__(self, decision="CLAIMED"):
        self.decision = decision
        self.claimed = 0
        self.completed = 0
        self.unknown = 0

    def claim(self, **kwargs):
        self.claimed += 1
        return {"decision": self.decision}

    def complete(self, **kwargs):
        self.completed += 1

    def mark_unknown(self, **kwargs):
        self.unknown += 1


class FakePipe:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = 0

    def send(self, envelope):
        self.calls += 1
        if self.error:
            raise self.error
        return self.response


def args(ledger, pipe, core_claim, released):
    receipt = {
        "execution_id": "exec-1", "request_sha256": "a" * 64,
        "state": "COMPLETED",
    }
    return {
        "work_id": "W70", "grant_id": "GRANT-" + "b" * 32,
        "grant_token": "grant-token-long-enough-123456",
        "operation": "browser.observe.blank.v1", "execution_id": "exec-1",
        "nonce": "n" * 43, "request_sha256": "a" * 64,
        "source_sha256": "c" * 64, "policy_revision": "d" * 64,
        "expires_at": "2099-01-01T00:00:00+00:00",
        "lease_attestation": {"lease_id": "LEASE-" + "e" * 16},
        "ledger": ledger, "pipe_client": pipe,
        "release_lease": lambda lease_id: released.append(lease_id),
        "core_claim": core_claim,
    }


class W14DispatchStateMachineTests(unittest.TestCase):
    def test_dispatch_order_and_release_only_after_verified_terminal_receipt(self):
        events = []
        ledger = FakeLedger()
        pipe = FakePipe({"status": "COMPLETED", "receipt": {
            "execution_id": "exec-1", "request_sha256": "a" * 64, "state": "COMPLETED",
        }})
        def claim(**kwargs):
            events.append("core_claim")
            return {"decision": "CLAIMED_NEW", "claim_ref": "CLAIM-" + "f" * 32}
        original_send = pipe.send
        def send(envelope):
            events.append("w10_send")
            return original_send(envelope)
        pipe.send = send
        released = []
        a = args(ledger, pipe, claim, released)
        original_release = a["release_lease"]
        a["release_lease"] = lambda lease_id: (events.append("release"), original_release(lease_id))
        result = dispatch_to_w10(**a)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(events, ["core_claim", "w10_send", "release"])
        self.assertEqual(ledger.claimed, 1)
        self.assertEqual(ledger.completed, 1)
        self.assertEqual(released, ["LEASE-" + "e" * 16])

    def test_already_claimed_never_sends_or_releases_lease(self):
        ledger = FakeLedger()
        pipe = FakePipe()
        released = []
        result = dispatch_to_w10(**args(
            ledger, pipe, lambda **kwargs: {"decision": "ALREADY_CLAIMED", "claim_ref": "CLAIM-" + "f" * 32},
            released,
        ))
        self.assertEqual(result["status"], "IN_DOUBT")
        self.assertEqual(pipe.calls, 0)
        self.assertEqual(released, [])

    def test_ambiguous_core_claim_never_sends_or_releases_lease(self):
        ledger = FakeLedger()
        pipe = FakePipe()
        released = []
        def claim(**kwargs):
            raise CoreGrantUnavailable("unknown")
        result = dispatch_to_w10(**args(ledger, pipe, claim, released))
        self.assertEqual(result["status"], "IN_DOUBT")
        self.assertEqual(pipe.calls, 0)
        self.assertEqual(released, [])

    def test_core_denial_releases_unused_lease_and_does_not_dispatch(self):
        ledger = FakeLedger()
        pipe = FakePipe()
        released = []
        def claim(**kwargs):
            raise CoreGrantDenied("denied")
        result = dispatch_to_w10(**args(ledger, pipe, claim, released))
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(pipe.calls, 0)
        self.assertEqual(released, ["LEASE-" + "e" * 16])

    def test_pipe_ambiguous_outcome_marks_ledger_unknown_and_retains_lease(self):
        ledger = FakeLedger()
        pipe = FakePipe(error=W10PipeOutcomeUnknown("unknown"))
        released = []
        result = dispatch_to_w10(**args(
            ledger, pipe,
            lambda **kwargs: {"decision": "CLAIMED_NEW", "claim_ref": "CLAIM-" + "f" * 32},
            released,
        ))
        self.assertEqual(result["status"], "IN_DOUBT")
        self.assertEqual(ledger.unknown, 1)
        self.assertEqual(released, [])

    def test_incomplete_or_mismatched_receipt_is_not_accepted(self):
        ledger = FakeLedger()
        pipe = FakePipe({"status": "COMPLETED", "receipt": {
            "execution_id": "other-exec", "request_sha256": "a" * 64, "state": "COMPLETED",
        }})
        released = []
        result = dispatch_to_w10(**args(
            ledger, pipe,
            lambda **kwargs: {"decision": "CLAIMED_NEW", "claim_ref": "CLAIM-" + "f" * 32},
            released,
        ))
        self.assertEqual(result["status"], "IN_DOUBT")
        self.assertEqual(ledger.unknown, 1)
        self.assertEqual(released, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
