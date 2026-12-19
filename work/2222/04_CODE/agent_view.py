"""Core logic ROOM-HOP Agent View. Thuần Python, không dependency."""
from copy import deepcopy
from datetime import datetime, timezone

PRIORITY={"needs_you":0,"pinned":1,"working":2,"unread":3,"recent":4,"older":5,"done":6}
DEFAULT_ACTOR="Anh Vinh"

def now_iso(): return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")

def work_progress(work):
    ps=work.get("participants",[])
    return round(sum(p["progress"] for p in ps)/len(ps)) if ps else 0

def derive_status(work,approver=DEFAULT_ACTOR):
    if any(p["status"]=="waiting_approval" for p in work["participants"]): return "needs_you"
    if any(e["status"]=="pending_approval" and e["to"]==approver for e in work["timeline"]): return "needs_you"
    if work["participants"] and all(p["status"]=="done" for p in work["participants"]):
        return "unread" if work.get("unread") else "recent"
    if any(p["status"] in ("working","reviewing") for p in work["participants"]): return "working"
    return work.get("status","recent")

def triage(works,approver=DEFAULT_ACTOR):
    out=[]
    for w in deepcopy(works):
        w["status"]=derive_status(w,approver); w["progress"]=work_progress(w)
        w["mini_timeline"]=[e["from"] for e in w["timeline"] if e["status"]!="planned"]+[w["timeline"][-1]["to"]] if w["timeline"] else []
        out.append(w)
    return sorted(out,key=lambda w:(0 if w["status"]=="needs_you" else 1,0 if w.get("pinned") else 1,PRIORITY.get(w["status"],9),w["id"]))

def approve(work,actor=DEFAULT_ACTOR):
    w=deepcopy(work)
    for e in w["timeline"]:
        if e["status"]=="pending_approval": e["status"]="done"
    for p in w["participants"]:
        if p["status"]=="waiting_approval": p["status"]="done"; p["progress"]=100
    nxt=next((e for e in w["timeline"] if e["status"]=="planned"),None)
    if nxt: nxt["status"]="current"; nxt["at"]=now_iso()
    w["timeline"].append({"at":now_iso(),"from":actor,"to":nxt["to"] if nxt else "Room","note":"Đã duyệt","status":"done"})
    w["status"]=derive_status(w); w["progress"]=work_progress(w); return w

def reject(work,reason,actor=DEFAULT_ACTOR):
    if not reason or not reason.strip(): raise ValueError("reject bắt buộc có lý do")
    w=deepcopy(work)
    cur=next((e for e in reversed(w["timeline"]) if e["status"]=="pending_approval"),None)
    back=cur["from"] if cur else "Mê"
    if cur: cur["status"]="returned"
    for p in w["participants"]:
        if p["ai"]==back: p["status"]="working"
        if p["status"]=="waiting_approval": p["status"]="waiting_peer"
    w["timeline"].append({"at":now_iso(),"from":actor,"to":back,"note":f"Trả lại: {reason.strip()}","status":"returned"})
    w["status"]=derive_status(w); w["progress"]=work_progress(w); return w

def update_progress(work,ai,percent):
    w=deepcopy(work)
    for p in w["participants"]:
        if p["ai"]==ai:
            p["progress"]=max(0,min(100,percent))
            if p["progress"]>=100: p["status"]="done"
    w["status"]=derive_status(w); w["progress"]=work_progress(w); return w

class AgentViewStore:
    """Detach chỉ gỡ client; agent/work không đổi. Attach trả snapshot."""
    def __init__(self,works): self.works=deepcopy(works); self.clients=set()
    def attach(self,client_id): self.clients.add(client_id); return {"client":client_id,"works":triage(self.works)}
    def detach(self,client_id): self.clients.discard(client_id); return {"client":client_id,"detached":True,"works_running":sum(1 for w in triage(self.works) if w["status"]=="working")}
