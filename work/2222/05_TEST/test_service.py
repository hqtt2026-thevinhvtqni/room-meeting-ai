"""Service + handler tests."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "04_CODE"))

from mcp_handler import handle, set_service  # noqa: E402
from service import AgentViewService  # noqa: E402

SEED = json.loads(
    (pathlib.Path(__file__).resolve().parents[1] / "01_ORIGINAL" / "seed.json").read_text(encoding="utf-8")
)["works"]


def _fresh():
    svc = AgentViewService(SEED)
    set_service(svc)
    return svc


def test_list_needs_you_first():
    _fresh()
    r = handle("agent_view.list", {})
    assert r["count"] >= 1
    assert r["works"][0]["id"] == "W29"
    assert r["works"][0]["status"] == "needs_you"


def test_list_filter():
    _fresh()
    r = handle("agent_view.list", {"filter": "working"})
    assert all(w["status"] == "working" for w in r["works"])


def test_detail():
    _fresh()
    r = handle("agent_view.detail", {"work_id": "W29"})
    assert "work" in r and r["work"]["id"] == "W29"


def test_approve_evidence():
    _fresh()
    r = handle("agent_view.approve", {"work_id": "W29"})
    assert r.get("evidence") == "timeline_appended"
    assert any(e["note"] == "Đã duyệt" for e in r["work"]["timeline"])


def test_reject_requires_reason():
    _fresh()
    r = handle("agent_view.reject", {"work_id": "W29", "reason": ""})
    assert r.get("error") == "invalid_reason"
    r2 = handle("agent_view.reject", {"work_id": "W29", "reason": "chưa đóng blocker"})
    assert r2.get("evidence") == "timeline_appended_returned"


def test_progress():
    _fresh()
    r = handle("agent_view.progress", {"work_id": "W33", "ai": "Claude", "percent": 100})
    p = next(x for x in r["work"]["participants"] if x["ai"] == "Claude")
    assert p["status"] == "done"


def test_attach_detach():
    _fresh()
    a = handle("agent_view.attach", {"client_id": "phone-1"})
    assert a["client"] == "phone-1"
    d = handle("agent_view.detach", {"client_id": "phone-1"})
    assert d["detached"] is True


def test_unknown_work():
    _fresh()
    r = handle("agent_view.detail", {"work_id": "NOPE"})
    assert r.get("error") == "work_not_found"


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("PASS", n)
