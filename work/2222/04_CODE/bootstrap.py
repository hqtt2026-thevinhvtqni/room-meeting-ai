"""Bootstrap Agent View vào MCP gateway."""
from __future__ import annotations

import inspect
from typing import Any, Callable, Optional

from mcp_handler import handle, set_service
from mcp_tools import TOOLS
from service import create_service_with_store
from storage import DriveStore, default_local_store


def build_service(mode: str = "local", seed_path: str | None = None, drive_reader: Optional[Callable] = None, drive_writer: Optional[Callable] = None, drive_path: str = "agent_view/seed.json"):
    local = default_local_store(seed_path)
    if mode == "local":
        return create_service_with_store(local)
    if mode == "drive":
        return create_service_with_store(DriveStore(remote_path=drive_path, reader=drive_reader, writer=drive_writer))
    if mode == "drive_with_fallback":
        return create_service_with_store(DriveStore(remote_path=drive_path, reader=drive_reader, writer=drive_writer, fallback=local))
    raise ValueError(f"unknown mode: {mode}")


def register(gateway: Any = None, mode: str = "local", seed_path: str | None = None, drive_reader=None, drive_writer=None) -> dict:
    svc = build_service(mode=mode, seed_path=seed_path, drive_reader=drive_reader, drive_writer=drive_writer)
    set_service(svc)
    registered = []
    if gateway is not None:
        reg = getattr(gateway, "register_tool", None) or getattr(gateway, "add_tool", None)
        if reg is None:
            raise TypeError("gateway thiếu register_tool/add_tool")
        try:
            params = inspect.signature(reg).parameters
            kwargs_style = {"name", "description", "input_schema", "handler"} <= set(params) or any(
                p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
            )
        except (TypeError, ValueError):
            kwargs_style = True
        for t in TOOLS:
            name = t["name"]
            def _make(n):
                return lambda args=None, **kw: handle(n, args or kw or {})
            if kwargs_style:
                reg(name=name, description=t["description"], input_schema=t["inputSchema"], handler=_make(name))
            else:
                reg(name, t["description"], t["inputSchema"], _make(name))
            registered.append(name)
    else:
        registered = [t["name"] for t in TOOLS]
    return {"status": "ok", "mode": mode, "tools": registered, "count": len(registered), "dispatch": "mcp_handler.handle"}


def list_tools() -> list:
    return TOOLS
