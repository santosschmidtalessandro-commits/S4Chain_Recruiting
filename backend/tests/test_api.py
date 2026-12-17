import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import db
from load import load
from main import app

FILE = ROOT / "data" / "tenders.json"
SAMPLE = json.loads(FILE.read_text(encoding="utf-8"))
ID = SAMPLE[0]["id"]
URL = f"/api/tenders/{ID}/review"


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("TENDER_DB", str(tmp_path / "test.db"))
    load(FILE)
    return TestClient(app)


def new_version(old, new_id):
    version = {"id": new_id, "published": "2026-12-17", "deadline": old["deadline"]}
    return {**old, "id": new_id, "versions": [version, *old["versions"]]}


def test_tenders_match_the_source_file(api):
    assert api.get("/api/tenders").json() == SAMPLE


def test_review_is_saved(api):
    assert api.get("/api/reviews").json() == {}
    assert api.put(URL, json={"scores": {"references": 4}}).status_code == 200
    assert api.get("/api/reviews").json() == {ID: {"scores": {"references": 4}}}


def test_partial_updates_are_merged(api):
    api.put(URL, json={"scores": {"references": 4}})
    api.put(URL, json={"scores": {"capacity": 2}})
    assert api.put(URL, json={"owner": "Test User"}).json() == {
        "scores": {"references": 4, "capacity": 2}, "owner": "Test User"}


def test_not_set_is_kept_as_null(api):
    """An explicit null replaces the suggested technical fit."""
    api.put(URL, json={"scores": {"technical_fit": None}})
    assert api.get("/api/reviews").json()[ID]["scores"] == {"technical_fit": None}


@pytest.mark.parametrize("body", [
    {"scores": {"references": 6}}, {"scores": {"references": -1}}, {"scores": {"references": True}},
    {"scores": {"price": 3}}, {"status": "Maybe"}, {"unknown": 1}, {"owner": None}, {"owner": "x" * 2001},
])
def test_wrong_values_are_refused(api, body):
    assert api.put(URL, json=body).status_code == 422
    assert api.get("/api/reviews").json() == {}


def test_unknown_tender(api):
    assert api.put("/api/tenders/1-2026/review", json={"owner": "A"}).status_code == 404


def test_loading_again_keeps_reviews(api):
    api.put(URL, json={"owner": "Test User"})
    load(FILE)
    assert len(api.get("/api/tenders").json()) == 20
    assert api.get("/api/reviews").json()[ID]["owner"] == "Test User"


def test_review_follows_a_new_version(api):
    api.put(URL, json={"owner": "Test User"})
    db.save_tenders([new_version(SAMPLE[0], "900000-2026")])
    load(FILE)  # the old file must not bring the old version back
    ids = [t["id"] for t in api.get("/api/tenders").json()]
    assert len(ids) == 20 and "900000-2026" in ids and ID not in ids
    assert api.get("/api/reviews").json() == {"900000-2026": {"owner": "Test User", "scores": {}}}


def test_every_change_is_logged(api):
    api.put(URL, json={"status": "Qualified"})
    api.put(URL, json={"status": "Won"})
    with db.connect() as con:
        rows = con.execute("SELECT change FROM review_log ORDER BY id").fetchall()
    assert [json.loads(r[0])["status"] for r in rows] == ["Qualified", "Won"]
