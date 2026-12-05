"""W33 - Muc B: Adapter Room HQTT -> W33 qua MCP.
DAY LA BAN MAU / ADAPTER CONTRACT. Chua tu dong noi Core/MCP that.
De noi that: Vinh bat Core :8000 + MCP :8030/Gateway :3001, duyet config, roi thay ham call_mcp() bang client MCP that.
Luong: Room HQTT -> Adapter (kiem tra + SHA) -> W33 Store -> tra evidence_id + trace.
"""
import time
from w33_store import EvidenceStore
class RoomAdapter:
    def __init__(self, store: EvidenceStore, gateway_url="http://localhost:3001", mcp_port=8030, core_port=8000):
        self.store=store; self.gateway_url=gateway_url; self.mcp_port=mcp_port; self.core_port=core_port; self.log=[]
    def check_config(self):
        ok = self.gateway_url.startswith("http") and isinstance(self.mcp_port,int) and isinstance(self.core_port,int)
        r={"ok":ok,"gateway_url":self.gateway_url,"mcp_port":self.mcp_port,"core_port":self.core_port,"note":"Chi kiem tra cau hinh. Chua goi Core/MCP that - can Vinh duyet + bat Core/MCP."}
        self.log.append({"ts":int(time.time()),"action":"CHECK_CONFIG","result":r}); return r
    def call_mcp(self, payload):
        # PLACEHOLDER: cho nay moi la cho goi MCP that. Hien tai chi tra ve mo phong de test logic.
        return {"mcp_called":False,"reason":"SANDBOX - chua noi MCP that, can Vinh duyet + cung cap gateway that","payload":payload}
    def save_from_room(self, *, room="ROOM-HQTT", work_id, title, content=None, source_path=None, author="Vinh", tags=None):
        if room!="ROOM-HQTT": raise ValueError("Muc B chi ho tro Room HQTT (theo chot cua Vinh)")
        mcp=self.call_mcp({"room":room,"work_id":work_id,"title":title})
        meta=self.store.save(work_id=work_id,title=title,content=content,source_path=source_path,author=author,tags=tags,source=f"ROOM:{room}",room=room)
        trace=[{"step":1,"name":"Room gui","room":room},{"step":2,"name":"Adapter kiem tra + SHA","mcp":mcp},{"step":3,"name":"W33 luu","evidence_id":meta["evidence_id"]},{"step":4,"name":"Verify SHA","verify":self.store.verify(meta["evidence_id"])}]
        self.log.append({"ts":int(time.time()),"action":"ROOM->ADAPTER->W33","room":room,"evidence_id":meta["evidence_id"],"status":"SAVED"})
        return {"evidence":meta,"trace":trace,"mcp":mcp}
