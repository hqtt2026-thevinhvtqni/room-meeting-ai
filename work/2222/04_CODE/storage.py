"""Storage adapters for Agent View.

Core/Service không gọi Drive trực tiếp.
- LocalFileStore: dev/seed (default)
- DriveStore: inject reader/writer từ room adapter
"""
from __future__ import annotations

import json
from abc import ABC, abstractmethod
from copy import deepcopy
from pathlib import Path
from typing import Optional


class AgentViewStoreProtocol(ABC):
    @abstractmethod
    def load_works(self) -> list[dict]: ...

    @abstractmethod
    def save_works(self, works: list[dict]) -> None: ...


class LocalFileStore(AgentViewStoreProtocol):
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load_works(self) -> list[dict]:
        if not self.path.exists():
            return []
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return deepcopy(data)
        return deepcopy(data.get("works", []))

    def save_works(self, works: list[dict]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"works": works}, ensure_ascii=False, indent=2), encoding="utf-8")


class DriveStore(AgentViewStoreProtocol):
    def __init__(self, remote_path: str = "agent_view/seed.json", reader=None, writer=None, fallback: Optional[AgentViewStoreProtocol] = None):
        self.remote_path = remote_path
        self._reader = reader
        self._writer = writer
        self._fallback = fallback

    def load_works(self) -> list[dict]:
        if self._reader is None:
            if self._fallback:
                return self._fallback.load_works()
            raise RuntimeError("DriveStore: reader chưa inject")
        raw = self._reader(self.remote_path)
        data = json.loads(raw) if isinstance(raw, str) else raw
        if isinstance(data, list):
            return deepcopy(data)
        return deepcopy(data.get("works", []))

    def save_works(self, works: list[dict]) -> None:
        if self._writer is None:
            if self._fallback:
                return self._fallback.save_works(works)
            raise RuntimeError("DriveStore: writer chưa inject")
        self._writer(self.remote_path, json.dumps({"works": works}, ensure_ascii=False, indent=2))


def default_local_store(seed_path: str | Path | None = None) -> LocalFileStore:
    if seed_path is None:
        seed_path = Path(__file__).resolve().parents[1] / "01_ORIGINAL" / "seed.json"
    return LocalFileStore(seed_path)
