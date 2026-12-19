# HANDOFF — Work 2222 Agent View

## Status: SANDBOX COMPLETE

### Đã có đủ
1. Core + Service + Storage (local + Drive inject)
2. 7 MCP tools + bootstrap.register(gateway)
3. Tests (core / service / storage)
4. Registration package + guide

### Chưa có
- Preview UI offline: `08_PREVIEW/` không tồn tại trong import (xem `00_ROOT/SOURCE_PROVENANCE.md`)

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
| `07_RELEASE/REGISTER_GUIDE.md` | Hướng dẫn |
