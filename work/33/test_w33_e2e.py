"""W33 E2E sandbox - Muc A+B+C logic. Chua noi MCP that."""
import tempfile, pytest
from pathlib import Path
from w33_store import EvidenceStore
from adapter_mcp import RoomAdapter
from gate_w70 import move_gate, can_pass, GateError

def test_store_save_list_verify():
    with tempfile.TemporaryDirectory() as td:
        s=EvidenceStore(td)
        m=s.save(work_id="W33", title="t1", content="hello")
        assert m["evidence_id"]
        assert s.verify(m["evidence_id"])["ok"]
        assert len(s.list("W33"))==1

def test_adapter_room_only():
    with tempfile.TemporaryDirectory() as td:
        s=EvidenceStore(td); a=RoomAdapter(s)
        with pytest.raises(ValueError):
            a.save_from_room(room="OTHER", work_id="W33", title="x", content="y")
        r=a.save_from_room(work_id="W33", title="from room", content="data")
        assert r["evidence"]["room"]=="ROOM-HQTT"
        assert r["mcp"]["mcp_called"] is False

def test_gate_sequence_and_qe_independence():
    with tempfile.TemporaryDirectory() as td:
        s=EvidenceStore(td)
        m=s.save(work_id="W33", title="g", content="x", author="Vinh")
        eid=m["evidence_id"]
        for g in ["G1","G2","G3"]:
            move_gate(s, eid, actor="system", to_gate=g)
        with pytest.raises(GateError):
            move_gate(s, eid, actor="Vinh", to_gate="G4", qe_verdict="PASS")  # QE != author
        move_gate(s, eid, actor="Kha", to_gate="G4", qe_verdict="PASS", note="QE ok")
        with pytest.raises(GateError):
            move_gate(s, eid, actor="Vinh", to_gate="G5", founder_confirm=False)
        m2=move_gate(s, eid, actor="Vinh", to_gate="G5", founder_confirm=True)
        assert can_pass(m2)
