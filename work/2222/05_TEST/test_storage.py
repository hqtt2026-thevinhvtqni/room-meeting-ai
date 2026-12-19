"""Storage adapter tests."""
import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "04_CODE"))

from service import create_service_with_store  # noqa: E402
from storage import DriveStore, LocalFileStore  # noqa: E402

SEED_PATH = pathlib.Path(__file__).resolve().parents[1] / "01_ORIGINAL" / "seed.json"


def test_local_load():
    store = LocalFileStore(SEED_PATH)
    works = store.load_works()
    assert any(w["id"] == "W29" for w in works)


def test_local_load_bare_list():
    with tempfile.TemporaryDirectory() as td:
        path = pathlib.Path(td) / "works.json"
        path.write_text(json.dumps([{"id": "T1", "title": "t", "status": "working", "participants": [], "timeline": []}]), encoding="utf-8")
        assert LocalFileStore(path).load_works()[0]["id"] == "T1"


def test_drive_load_bare_list():
    drive = DriveStore(reader=lambda _p: json.dumps([{"id": "T2"}]), writer=None)
    assert drive.load_works()[0]["id"] == "T2"


def test_local_save_roundtrip():
    with tempfile.TemporaryDirectory() as td:
        path = pathlib.Path(td) / "works.json"
        store = LocalFileStore(path)
        store.save_works([{"id": "T1", "title": "t", "status": "working", "participants": [], "timeline": []}])
        assert store.load_works()[0]["id"] == "T1"


def test_service_persists_on_approve():
    with tempfile.TemporaryDirectory() as td:
        path = pathlib.Path(td) / "works.json"
        path.write_text(SEED_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        store = LocalFileStore(path)
        svc = create_service_with_store(store)
        r = svc.approve("W29")
        assert r.get("evidence") == "timeline_appended"
        w29 = next(w for w in LocalFileStore(path).load_works() if w["id"] == "W29")
        assert any(e.get("note") == "Đã duyệt" for e in w29["timeline"])


def test_drive_fallback():
    local = LocalFileStore(SEED_PATH)
    drive = DriveStore(reader=None, writer=None, fallback=local)
    assert len(drive.load_works()) >= 1


def test_drive_requires_inject():
    drive = DriveStore(reader=None, writer=None, fallback=None)
    try:
        drive.load_works()
        assert False
    except RuntimeError:
        pass


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("PASS", n)
