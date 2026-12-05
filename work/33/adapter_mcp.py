"""W33 Room HQTT adapter contract. Real MCP integration is deliberately fail-closed."""
from w33_store import EvidenceStore

class IntegrationBlocked(RuntimeError):
    pass

class RoomAdapter:
    def __init__(self, store: EvidenceStore, gateway_url="http://localhost:3001",
                 mcp_port=8030, core_port=8000):
        self.store = store
        self.gateway_url = gateway_url
        self.mcp_port = mcp_port
        self.core_port = core_port
        self.log = []

    def check_config(self):
        ok = (isinstance(self.gateway_url, str)
              and self.gateway_url.startswith(("http://", "https://"))
              and isinstance(self.mcp_port, int) and 1 <= self.mcp_port <= 65535
              and isinstance(self.core_port, int) and 1 <= self.core_port <= 65535)
        return {"ok": ok, "gateway_url": self.gateway_url,
                "mcp_port": self.mcp_port, "core_port": self.core_port,
                "integration": "NOT_CONFIGURED"}

    def call_mcp(self, payload):
        # No verified MCP client/auth contract is available in this source snapshot.
        return {"mcp_called": False, "reason": "MCP_NOT_CONFIGURED"}

    def save_from_room(self, *, room="ROOM-HQTT", work_id, title, content=None,
                       source_path=None, author="Vinh", tags=None):
        if room != "ROOM-HQTT":
            raise ValueError("Muc B chi ho tro ROOM-HQTT")
        result = self.call_mcp({"room": room, "work_id": work_id, "title": title})
        if result.get("mcp_called") is not True:
            self.log.append({"action": "ROOM_SAVE_BLOCKED", "reason": result.get("reason")})
            raise IntegrationBlocked("MCP chua duoc ket noi/xac thuc; khong ghi evidence")
        meta = self.store.save(work_id=work_id, title=title, content=content,
                               source_path=source_path, author=author, tags=tags,
                               source=f"ROOM:{room}", room=room)
        self.store.append_event({"event": "ROOM_MCP_EVIDENCE_ACCEPTED",
                                 "evidence_id": meta["evidence_id"], "room": room})
        return {"evidence": meta, "mcp": result}
