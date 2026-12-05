"""W33 evidence store: atomic local publication and immutable evidence identity."""
import hashlib
import json
import os
import re
import time
import uuid
from pathlib import Path

_EID_RE = re.compile(r"^[0-9a-f]{32}$")
_MUTABLE_META = {"gate", "qe", "founder_approved", "founder_actor"}

class EvidenceStore:
    def __init__(self, root):
        self.root = Path(root)
        self.files = self.root / "files"
        self.index = self.root / "index"
        self.events = self.root / "events.jsonl"
        self.files.mkdir(parents=True, exist_ok=True)
        self.index.mkdir(parents=True, exist_ok=True)

    def _meta_path(self, eid):
        if not isinstance(eid, str) or not _EID_RE.fullmatch(eid):
            raise ValueError("evidence_id khong hop le")
        return self.index / f"{eid}.json"

    def _atomic_write(self, destination, data):
        tmp = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.tmp")
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        fd = os.open(tmp, flags, 0o600)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(tmp, destination)
            try:
                dfd = os.open(destination.parent, os.O_RDONLY)
                try:
                    os.fsync(dfd)
                finally:
                    os.close(dfd)
            except (OSError, AttributeError):
                pass
        finally:
            try:
                tmp.unlink()
            except FileNotFoundError:
                pass

    def append_event(self, event):
        raw = (json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        fd = os.open(self.events, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            os.write(fd, raw)
            os.fsync(fd)
        finally:
            os.close(fd)

    def save(self, *, work_id, title, content=None, source_path=None,
             author="Vinh", tags=None, source="local", room=None):
        if not isinstance(work_id, str) or not work_id.strip():
            raise ValueError("work_id va title la bat buoc")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("work_id va title la bat buoc")
        if (source_path is None) == (content is None):
            raise ValueError("chi duoc cung cap mot trong source_path hoac content")
        if source_path is not None:
            src = Path(source_path)
            if not src.is_file():
                raise FileNotFoundError(f"khong thay file: {source_path}")
            data = src.read_bytes()
            filename = src.name
        else:
            if isinstance(content, str):
                data = content.encode("utf-8")
            elif isinstance(content, (bytes, bytearray, memoryview)):
                data = bytes(content)
            else:
                raise TypeError("content phai la str hoac bytes")
            filename = "evidence.bin"
        eid = uuid.uuid4().hex
        ts = int(time.time())
        digest = hashlib.sha256(data).hexdigest()
        stored_as = f"{eid}_{filename}"
        dest = self.files / stored_as
        self._atomic_write(dest, data)
        meta = {
            "evidence_id": eid, "work_id": work_id, "title": title,
            "author": author, "tags": list(tags or []), "filename": filename,
            "stored_as": stored_as, "sha256": digest, "size": len(data),
            "created_at": ts, "status": "SAVED", "source": source,
            "room": room, "gate": "G0", "qe": None, "founder_approved": False
        }
        self._atomic_write(self._meta_path(eid),
                           json.dumps(meta, ensure_ascii=False, indent=2).encode("utf-8"))
        self.append_event({"event": "EVIDENCE_SAVED", "evidence_id": eid,
                           "work_id": work_id, "sha256": digest, "ts": ts})
        return meta

    def _read_unverified(self, eid):
        p = self._meta_path(eid)
        if not p.is_file():
            raise KeyError(f"khong thay evidence: {eid}")
        meta = json.loads(p.read_text(encoding="utf-8"))
        stored_as = meta.get("stored_as")
        if not isinstance(stored_as, str) or Path(stored_as).name != stored_as:
            raise ValueError("stored_as khong hop le")
        data_path = self.files / stored_as
        if data_path.parent.resolve() != self.files.resolve():
            raise ValueError("evidence path escape")
        return meta, data_path.read_bytes()

    def get(self, eid):
        meta, data = self._read_unverified(eid)
        actual = hashlib.sha256(data).hexdigest()
        if actual != meta.get("sha256") or len(data) != meta.get("size"):
            raise IOError("evidence integrity verification failed")
        return meta, data

    def list(self, work_id=None):
        out = []
        for p in sorted(self.index.glob("*.json")):
            m = json.loads(p.read_text(encoding="utf-8"))
            if work_id is None or m.get("work_id") == work_id:
                out.append(m)
        return out

    def verify(self, eid):
        meta, data = self._read_unverified(eid)
        actual = hashlib.sha256(data).hexdigest()
        return {"evidence_id": eid,
                "ok": actual == meta.get("sha256") and len(data) == meta.get("size"),
                "expected_sha256": meta.get("sha256"), "actual_sha256": actual,
                "expected_size": meta.get("size"), "actual_size": len(data)}

    def update_meta(self, eid, **changes):
        raise PermissionError("metadata changes are restricted to the Gate service")

    def _set_gate_metadata(self, eid, **changes):
        unknown = set(changes) - _MUTABLE_META
        if unknown:
            raise ValueError(f"metadata fields are immutable: {sorted(unknown)}")
        meta, _ = self.get(eid)
        meta.update(changes)
        self._atomic_write(self._meta_path(eid),
                           json.dumps(meta, ensure_ascii=False, indent=2).encode("utf-8"))
        return meta
