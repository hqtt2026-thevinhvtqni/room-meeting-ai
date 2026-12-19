import sys,json,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"04_CODE"))
from agent_view import triage,approve,reject,update_progress,AgentViewStore
seed=json.loads((pathlib.Path(__file__).resolve().parents[1]/"01_ORIGINAL"/"seed.json").read_text(encoding="utf-8"))["works"]
def test_triage_needs_you_first(): assert triage(seed)[0]["id"]=="W29" and triage(seed)[0]["status"]=="needs_you"
def test_progress_derived(): assert triage(seed)[0]["progress"]==93
def test_approve_appends_evidence():
    w=approve(seed[0]); assert any(e["note"]=="Đã duyệt" for e in w["timeline"]) and w["status"]!="needs_you"
def test_reject_requires_reason():
    try: reject(seed[0]," "); assert False
    except ValueError: pass
    w=reject(seed[0],"chưa đóng blocker"); assert w["timeline"][-1]["status"]=="returned"
def test_detach_keeps_work():
    s=AgentViewStore(seed); s.attach("phone"); d=s.detach("phone"); assert d["detached"] and s.attach("phone")["works"]
def test_progress_update(): assert update_progress(seed[1],"Claude",100)["participants"][0]["status"]=="done"
def test_triage_needs_you_before_pinned():
    works=[{"id":"A","title":"t","status":"working","pinned":True,"unread":False,"participants":[{"ai":"X","status":"working","progress":50}],"timeline":[]},{"id":"B","title":"t","status":"working","pinned":False,"unread":False,"participants":[{"ai":"X","status":"waiting_approval","progress":50}],"timeline":[]}]
    assert triage(works)[0]["id"]=="B"
if __name__=="__main__":
    for n,f in list(globals().items()):
        if n.startswith("test_"): f(); print("PASS",n)
