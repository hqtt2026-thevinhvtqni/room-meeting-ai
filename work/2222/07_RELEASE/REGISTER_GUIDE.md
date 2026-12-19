# Đăng ký MCP Tools — Work 2222 Agent View

## Cách gắn (operator, 1 lần)

```python
import sys
sys.path.insert(0, "path/to/04_CODE")

from bootstrap import register

result = register(gateway, mode="local")
print(result)
# → {status: ok, tools: [...], count: 7}
```

## Smoke test
```
agent_view.list {}                → W29 needs_you đầu
agent_view.detail {work_id:W29}   → full timeline
agent_view.approve {work_id:W29}  → evidence Đã duyệt
```

## Preview UI
Mở `08_PREVIEW/index.html` trên browser.
