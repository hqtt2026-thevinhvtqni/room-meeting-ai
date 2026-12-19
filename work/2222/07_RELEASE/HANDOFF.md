# HANDOFF — Work 2222 Agent View

## Status: SANDBOX COMPLETE

### Đã có đủ
1. Core + Service + Storage (local + Drive inject)
2. 7 MCP tools + bootstrap.register(gateway)
3. Tests (core / service / storage)
4. Preview UI offline
5. Registration package + guide

### Operator làm 1 lần
```python
sys.path.insert(0, ".../04_CODE")
from bootstrap import register
register(gateway, mode="local")
```

### File chính
| Path | Vai trò |
|------|--------|
| `04_CODE/bootstrap.py` | Đăng ký gateway |
| `04_CODE/storage.py` | Local / Drive |
| `08_PREVIEW/index.html` | UI demo |
| `07_RELEASE/REGISTER_GUIDE.md` | Hướng dẫn |
