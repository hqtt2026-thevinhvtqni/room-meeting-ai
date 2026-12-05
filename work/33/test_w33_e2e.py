import tempfile
import pytest
from w33_store import EvidenceStore
from adapter_mcp import RoomAdapter, IntegrationBlocked
from gate_w70 import move_gate, can_pass, GateError, GateDecision

class FakeAuthority:
    def __init__(self, role, subject):
        self.role, self.subject = role, subject
    def authorize(self, *, action, actor, evidence):
        return GateDecision(actor == self.subject, self.subject, self.role,
                            "ALLOW" if actor == self.subject else "DENY")

def test_store_atomic_identity_and_sha():
    with tempfile.TemporaryDirectory() as td:
        s = EvidenceStore(td)
        m = s.save(work_id="W33", title="t", content="hello")
        assert len(m["evidence_id"]) == 32
        assert s.verify(m["evidence_id"])["ok"]
        assert len(s.list("W33")) == 1

def test_store_immutable_metadata_and_path_guard():
    with tempfile.TemporaryDirectory() as td:
        s = EvidenceStore(td)
        m = s.save(work_id="W33", title="t", content=b"x")
        with pytest.raises(PermissionError):
            s.update_meta(m["evidence_id"], sha256="0"*64)
        with pytest.raises(PermissionError):
            s.update_meta(m["evidence_id"], founder_approved=True, gate="G5")
        with pytest.raises(ValueError):
            s.get("../escape")

def test_adapter_fails_closed_without_mcp_and_does_not_save():
    with tempfile.TemporaryDirectory() as td:
        s = EvidenceStore(td)
        a = RoomAdapter(s)
        with pytest.raises(IntegrationBlocked):
            a.save_from_room(work_id="W33", title="blocked", content="x")
        assert s.list("W33") == []

def test_adapter_rejects_other_room():
    with tempfile.TemporaryDirectory() as td:
        a = RoomAdapter(EvidenceStore(td))
        with pytest.raises(ValueError):
            a.save_from_room(room="OTHER", work_id="W33", title="x", content="y")

def test_gate_default_deny():
    with tempfile.TemporaryDirectory() as td:
        s = EvidenceStore(td)
        m = s.save(work_id="W33", title="g", content="x", author="Vinh")
        with pytest.raises(GateError, match="CORE_AUTHORITY_NOT_CONFIGURED"):
            move_gate(s, m["evidence_id"], actor="Kha", to_gate="G1")

def test_gate_qe_founder_roles_and_independence():
    with tempfile.TemporaryDirectory() as td:
        s = EvidenceStore(td)
        m = s.save(work_id="W33", title="g", content="x", author="Vinh")
        eid = m["evidence_id"]
        operator = FakeAuthority("WORK_OPERATOR", "system")
        for g in ["G1", "G2", "G3"]:
            move_gate(s, eid, actor="system", to_gate=g, authority=operator)
        with pytest.raises(GateError):
            move_gate(s, eid, actor="Vinh", to_gate="G4", qe_verdict="PASS",
                      authority=FakeAuthority("QE", "Vinh"))
        move_gate(s, eid, actor="Kha", to_gate="G4", qe_verdict="PASS",
                  authority=FakeAuthority("QE", "Kha"))
        with pytest.raises(GateError):
            move_gate(s, eid, actor="Vinh", to_gate="G5",
                      authority=FakeAuthority("QE", "Vinh"))
        m2 = move_gate(s, eid, actor="Vinh", to_gate="G5",
                       authority=FakeAuthority("FOUNDER", "Vinh"))
        assert can_pass(m2)

def test_get_rejects_tampered_blob_and_verify_reports_failure():
    with tempfile.TemporaryDirectory() as td:
        s = EvidenceStore(td)
        m = s.save(work_id="W33", title="tamper", content="original")
        blob = s.files / m["stored_as"]
        blob.write_bytes(b"tampered")
        assert s.verify(m["evidence_id"])["ok"] is False
        with pytest.raises(IOError, match="integrity"):
            s.get(m["evidence_id"])
