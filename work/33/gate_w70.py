"""W33 gate state machine with default-deny authority boundary."""
from dataclasses import dataclass

GATES = ["G0", "G1", "G2", "G3", "G4", "G5"]

class GateError(Exception):
    pass

@dataclass(frozen=True)
class GateDecision:
    allowed: bool
    subject_id: str = ""
    role: str = ""
    reason: str = "DENY"

class DenyAllGateAuthority:
    """Production default until a real Core principal/policy contract is wired."""
    def authorize(self, *, action, actor, evidence):
        return GateDecision(False, reason="CORE_AUTHORITY_NOT_CONFIGURED")

def move_gate(store, eid, *, actor, to_gate, authority=None,
              qe_verdict=None, note=""):
    meta, _ = store.get(eid)
    cur = meta.get("gate", "G0")
    if cur not in GATES or to_gate not in GATES:
        raise GateError("gate state khong hop le")
    if GATES.index(to_gate) != GATES.index(cur) + 1:
        raise GateError("khong duoc nhay coc gate")
    auth = authority or DenyAllGateAuthority()
    action = f"w33.gate.{to_gate.lower()}"
    decision = auth.authorize(action=action, actor=actor, evidence=meta)
    if not getattr(decision, "allowed", False):
        raise GateError(getattr(decision, "reason", "AUTHORIZATION_DENIED"))
    subject = getattr(decision, "subject_id", "")
    role = getattr(decision, "role", "")
    if not subject or subject != actor:
        raise GateError("authenticated subject mismatch")
    if to_gate == "G4":
        if role != "QE" or qe_verdict not in ("PASS", "FAIL"):
            raise GateError("G4 requires authenticated QE role and PASS|FAIL")
        if subject == meta.get("author"):
            raise GateError("QE phai khac nguoi tao")
        qe = {"actor": subject, "role": role, "verdict": qe_verdict, "note": note}
        if qe_verdict == "FAIL":
            updated = store._set_gate_metadata(eid, qe=qe)
            store.append_event({"event": "GATE_QE_FAIL", "evidence_id": eid,
                                "actor": subject, "note": note})
            return updated
        updated = store.update_meta(eid, gate="G4", qe=qe)
        store.append_event({"event": "GATE_QE_PASS", "evidence_id": eid,
                            "actor": subject, "note": note})
        return updated
    elif to_gate == "G5":
        if role != "FOUNDER" or meta.get("qe", {}).get("verdict") != "PASS":
            raise GateError("G5 requires authenticated Founder and prior QE PASS")
        updated = store.update_meta(eid, gate="G5", founder_approved=True,
                                    founder_actor=subject)
        store.append_event({"event": "GATE_FOUNDER_APPROVED", "evidence_id": eid,
                            "actor": subject})
        return updated
    else:
        if role not in ("WORK_OPERATOR", "SYSTEM"):
            raise GateError("gate transition requires authorized operator")
    updated = store.update_meta(eid, gate=to_gate)
    store.append_event({"event": "GATE_ADVANCED", "evidence_id": eid,
                        "from": cur, "to": to_gate, "actor": subject, "role": role})
    return updated

def can_pass(meta):
    return (meta.get("gate") == "G5" and meta.get("founder_approved") is True
            and (meta.get("qe") or {}).get("verdict") == "PASS")
