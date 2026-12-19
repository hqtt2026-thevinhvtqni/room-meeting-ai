# ROOM-HOP Agent View — Work 2222

**Status: SANDBOX COMPLETE**

Màn hình điều phối nhiều Room/Work song song. Core thuần Python · MCP tools · Storage adapter · Preview UI.

## Cấu trúc

| Folder | Nội dung |
|--------|----------|
| `00_ROOT/` | Manifest, README, ACCEPTANCE |
| `01_ORIGINAL/` | seed.json |
| `03_ARCHITECTURE/` | SPEC + schema |
| `04_CODE/` | agent_view · service · storage · mcp_* · bootstrap |
| `05_TEST/` | unit + service + storage tests |
| `06_EVIDENCE/` | test run, journal, registration evidence |
| `07_RELEASE/` | notes, handoff, MCP_REGISTRATION, REGISTER_GUIDE |
| `08_PREVIEW/` | index.html offline UI |

## Nhanh

```python
from bootstrap import register
register(gateway, mode="local")  # 7 tools
```

Mở `08_PREVIEW/index.html` để xem UI offline.

## MCP Tools

- `agent_view.list` / `detail` / `approve` / `reject`
- `agent_view.attach` / `detach` / `progress`
