# RELEASE NOTES — Work 2222 ROOM-HOP Agent View v1.1.0

**Date:** 2026-12-19  
**Status:** SANDBOX COMPLETE

## Code (`04_CODE/`)
- `agent_view.py` — core triage / approve / reject / progress
- `service.py` — facade + persist
- `storage.py` — LocalFileStore + DriveStore
- `mcp_tools.py` / `mcp_handler.py` / `bootstrap.py`

## Operator wire
```python
from bootstrap import register
register(gateway, mode="local")
```
