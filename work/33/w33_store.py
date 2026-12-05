"""W33 - Muc A: Shared File Evidence Hub - Store."""
import hashlib, json, time, uuid
from pathlib import Path
class EvidenceStore:
    def __init__(self, root):
        self.root=Path(root); (self.root/"files").mkdir(parents=True, exist_ok=True); (self.root/"index").mkdir(parents=True, exist_ok=True)
    def _meta_path(self, eid):
        return self.root/"index"/f"{eid}.json"
    def save(self, *, work_id, title, content=None, source_path=None, author="Vinh", tags=None, source="local", room=None):
        if not work_id or not title: raise ValueError("work_id va title la bat buoc")
        if source_path is None and content is None: raise ValueError("can source_path hoac content")
        eid=str(uuid.uuid4())[:8]; ts=int(time.time())
        if source_path is not None:
            src=Path(source_path)
            if not src.exists(): raise FileNotFoundError(f"khong thay file: {source_path}")
            data=src.read_bytes(); filename=src.name
        else:
            data=content.encode("utf-8") if isinstance(content,str) else content; filename=f"{eid}.txt"
        sha=hashlib.sha256(data).hexdigest(); dest=self.root/"files"/f"{eid}_{filename}"; dest.write_bytes(data)
        meta={"evidence_id":eid,"work_id":work_id,"title":title,"author":author,"tags":tags or [],"filename":filename,"stored_as":dest.name,"sha256":sha,"size":len(data),"created_at":ts,"status":"SAVED","source":source,"room":room,"gate":"G0","qe":None,"founder_approved":False}
        self._meta_path(eid).write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding="utf-8"); return meta
    def get(self, eid):
        p=self._meta_path(eid)
        if not p.exists(): raise KeyError(f"khong thay evidence: {eid}")
        meta=json.loads(p.read_text(encoding="utf-8")); data=(self.root/"files"/meta["stored_as"]).read_bytes(); return meta,data
    def list(self, work_id=None):
        out=[]
        for p in sorted((self.root/"index").glob("*.json")):
            m=json.loads(p.read_text(encoding="utf-8"))
            if work_id is None or m["work_id"]==work_id: out.append(m)
        return out
    def verify(self, eid):
        meta,data=self.get(eid); return {"evidence_id":eid,"ok":hashlib.sha256(data).hexdigest()==meta["sha256"],"sha256":meta["sha256"]}
    def update_meta(self, eid, **kw):
        meta,_=self.get(eid); meta.update(kw); self._meta_path(eid).write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding="utf-8"); return meta
