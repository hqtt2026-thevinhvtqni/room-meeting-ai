"""MCP tool handlers — map agent_view.* vào AgentViewService."""
from typing import Optional

from agent_view import DEFAULT_ACTOR
from service import AgentViewService, create_service_from_seed

_service: Optional[AgentViewService] = None


def get_service() -> AgentViewService:
    global _service
    if _service is None:
        _service = create_service_from_seed()
    return _service


def set_service(svc: AgentViewService) -> None:
    global _service
    _service = svc


def handle(tool_name: str, arguments: dict) -> dict:
    svc = get_service()
    name = tool_name.replace("agent_view.", "")
    if name == "list":
        return svc.list(status_filter=arguments.get("filter"), query=arguments.get("query"))
    if name == "detail":
        return svc.detail(work_id=arguments["work_id"])
    if name == "approve":
        return svc.approve(work_id=arguments["work_id"], actor=arguments.get("actor", DEFAULT_ACTOR))
    if name == "reject":
        return svc.reject(work_id=arguments["work_id"], reason=arguments.get("reason", ""), actor=arguments.get("actor", DEFAULT_ACTOR))
    if name == "progress":
        return svc.progress(work_id=arguments["work_id"], ai=arguments["ai"], percent=float(arguments["percent"]))
    if name == "attach":
        return svc.attach(client_id=arguments["client_id"])
    if name == "detach":
        return svc.detach(client_id=arguments["client_id"])
    return {"error": "unknown_tool", "tool": tool_name}


from mcp_tools import TOOLS  # noqa: E402

HANDLERS = {t["name"]: handle for t in TOOLS}
