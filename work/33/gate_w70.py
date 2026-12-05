"""W33 - Muc C: Gate W70 + QE doc lap + Founder duyet. Luat cung, khong nhay coc."""
GATES=["G0","G1","G2","G3","G4","G5"]
class GateError(Exception): pass
def move_gate(store, eid, *, actor, to_gate, qe_verdict=None, founder_confirm=False, note=""):
    meta,_=store.get(eid)
    cur=meta.get("gate","G0")
    if to_gate not in GATES: raise GateError(f"gate khong hop le: {to_gate}")
    if GATES.index(to_gate) != GATES.index(cur)+1:
        raise GateError(f"khong nhay coc: hien tai {cur}, chi duoc len {GATES[GATES.index(cur)+1] if GATES.index(cur)<5 else 'G5'}")
    # QE doc lap: nguoi tao khong duoc duyet QE
    if to_gate=="G4":
        if not qe_verdict or qe_verdict not in ("PASS","FAIL"):
            raise GateError("G4 can qe_verdict PASS|FAIL")
        if actor == meta.get("author"):
            raise GateError("QE phai khac nguoi tao (khong tu duyet)")
        if qe_verdict=="FAIL":
            store.update_meta(eid, gate=cur, qe={"actor":actor,"verdict":"FAIL","note":note})
            return store.get(eid)[0]
    if to_gate=="G5":
        if not founder_confirm:
            raise GateError("G5 can Founder (Vinh) confirm=True")
        if meta.get("qe",{}).get("verdict")!="PASS":
            raise GateError("G5 can QE PASS truoc")
    kw={"gate":to_gate}
    if to_gate=="G4": kw["qe"]={"actor":actor,"verdict":qe_verdict,"note":note}
    if to_gate=="G5": kw["founder_approved"]=True; kw["founder_actor"]=actor
    return store.update_meta(eid, **kw)
def can_pass(meta):
    return meta.get("gate")=="G5" and meta.get("founder_approved") and (meta.get("qe") or {}).get("verdict")=="PASS"
