"""Agent View service — persistence-agnostic."""
from copy import deepcopy
from typing import Optional

from agent_view import DEFAULT_ACTOR, AgentViewStore, approve, reject, triage, update_progress
from storage import AgentViewStoreProtocol, default_local_store


class AgentViewService:
    def __init__(self, works: list[dict] | None = None, store: AgentViewStoreProtocol | None = None):
        self._persist: AgentViewStoreProtocol | None = store
        if works is not None:
            initial = works
        elif store is not None:
            initial = store.load_works()
        else:
            initial = []
        self._store = AgentViewStore(initial)

    @property
    def works(self) -> list[dict]:
        return self._store.works

    def _persist_now(self) -> None:
        if self._persist is not None:
            self._persist.save_works(self._store.works)

    def list(self, status_filter: Optional[str] = None, query: Optional[str] = None) -> dict:
        items = triage(self._store.works)
        if status_filter:
            items = [w for w in items if w.get("status") == status_filter]
        if query:
            q = query.lower()
            items = [w for w in items if q in w.get("id", "").lower() or q in w.get("title", "").lower()]
        return {
            "works": [{
                "id": w["id"], "title": w["title"], "status": w["status"],
                "pinned": w.get("pinned", False), "unread": w.get("unread", False),
                "progress": w.get("progress", 0),
                "participants": [{"ai": p["ai"], "role": p["role"], "status": p["status"], "progress": p["progress"]} for p in w.get("participants", [])],
                "mini_timeline": w.get("mini_timeline", []),
            } for w in items],
            "count": len(items),
        }

    def detail(self, work_id: str) -> dict:
        w = self._find(work_id)
        if not w:
            return {"error": "work_not_found", "work_id": work_id}
        full = deepcopy(w)
        t = triage([w])[0]
        full["status"] = t["status"]
        full["progress"] = t["progress"]
        return {"work": full}

    def approve(self, work_id: str, actor: str = DEFAULT_ACTOR) -> dict:
        idx, w = self._find_idx(work_id)
        if w is None:
            return {"error": "work_not_found", "work_id": work_id}
        updated = approve(w, actor=actor)
        self._store.works[idx] = updated
        self._persist_now()
        return {"work": updated, "evidence": "timeline_appended"}

    def reject(self, work_id: str, reason: str, actor: str = DEFAULT_ACTOR) -> dict:
        idx, w = self._find_idx(work_id)
        if w is None:
            return {"error": "work_not_found", "work_id": work_id}
        try:
            updated = reject(w, reason=reason, actor=actor)
        except ValueError as e:
            return {"error": "invalid_reason", "message": str(e)}
        self._store.works[idx] = updated
        self._persist_now()
        return {"work": updated, "evidence": "timeline_appended_returned"}

    def progress(self, work_id: str, ai: str, percent: float) -> dict:
        idx, w = self._find_idx(work_id)
        if w is None:
            return {"error": "work_not_found", "work_id": work_id}
        updated = update_progress(w, ai=ai, percent=percent)
        self._store.works[idx] = updated
        self._persist_now()
        return {"work": updated}

    def attach(self, client_id: str) -> dict:
        return self._store.attach(client_id)

    def detach(self, client_id: str) -> dict:
        return self._store.detach(client_id)

    def _find(self, work_id: str):
        for w in self._store.works:
            if w["id"] == work_id:
                return w
        return None

    def _find_idx(self, work_id: str):
        for i, w in enumerate(self._store.works):
            if w["id"] == work_id:
                return i, w
        return -1, None


def create_service_from_seed(seed_path: str = None, works: list = None) -> AgentViewService:
    if works is not None:
        return AgentViewService(works=works)
    return AgentViewService(store=default_local_store(seed_path))


def create_service_with_store(store: AgentViewStoreProtocol) -> AgentViewService:
    return AgentViewService(store=store)
