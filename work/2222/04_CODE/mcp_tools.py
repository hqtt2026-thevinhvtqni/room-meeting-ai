"""Khai báo MCP tools — đăng ký vào MCP gateway."""
TOOLS = [
    {"name": "agent_view.list", "description": "List works đã triage kèm AI, tiến độ, mini timeline", "inputSchema": {"type": "object", "properties": {"filter": {"type": "string"}, "query": {"type": "string"}}}},
    {"name": "agent_view.detail", "description": "Chi tiết 1 work: participants + timeline", "inputSchema": {"type": "object", "required": ["work_id"], "properties": {"work_id": {"type": "string"}}}},
    {"name": "agent_view.approve", "description": "Duyệt mốc chờ, ghi evidence", "inputSchema": {"type": "object", "required": ["work_id"], "properties": {"work_id": {"type": "string"}, "actor": {"type": "string", "default": "Anh Vinh"}}}},
    {"name": "agent_view.reject", "description": "Trả lại kèm lý do bắt buộc", "inputSchema": {"type": "object", "required": ["work_id", "reason"], "properties": {"work_id": {"type": "string"}, "reason": {"type": "string"}, "actor": {"type": "string", "default": "Anh Vinh"}}}},
    {"name": "agent_view.attach", "description": "Client attach, nhận snapshot", "inputSchema": {"type": "object", "required": ["client_id"], "properties": {"client_id": {"type": "string"}}}},
    {"name": "agent_view.detach", "description": "Client detach, agent vẫn chạy", "inputSchema": {"type": "object", "required": ["client_id"], "properties": {"client_id": {"type": "string"}}}},
    {"name": "agent_view.progress", "description": "AI tự cập nhật tiến độ", "inputSchema": {"type": "object", "required": ["work_id", "ai", "percent"], "properties": {"work_id": {"type": "string"}, "ai": {"type": "string"}, "percent": {"type": "number"}}}},
]
