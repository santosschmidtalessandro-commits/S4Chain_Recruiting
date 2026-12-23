from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.core import clock
from tests.conftest import REQUEST, SAMPLE

ID = SAMPLE[0]["id"]
URL = f"/api/v1/tenders/{ID}/assessment"


def all_tenders(api: TestClient, **params: object) -> list[dict]:
    return api.get("/api/v1/tenders", params={"limit": 200, **params}).json()["items"]


def test_import_keeps_every_field(tenders: TestClient) -> None:
    stored = {t["id"]: t for t in all_tenders(tenders)}
    assert len(stored) == 20
    for notice in SAMPLE:
        assert {k: stored[notice["id"]][k] for k in notice} == notice


def test_import_is_safe_to_repeat(tenders: TestClient) -> None:
    tenders.patch(URL, json={"owner": "Sales"})
    result = tenders.post("/api/v1/tenders/import", json=SAMPLE).json()
    assert result == {"created": 0, "updated": 0, "replaced": 0, "ignored": 0}
    assert tenders.get(f"/api/v1/tenders/{ID}").json()["assessment"]["owner"] == "Sales"


def test_partial_updates_are_merged(tenders: TestClient) -> None:
    tenders.patch(URL, json={"scores": {"references": 4}})
    tenders.patch(URL, json={"scores": {"capacity": 2}, "favourite": True})
    body = tenders.patch(URL, json={"owner": "Sales"}).json()["assessment"]
    assert body["scores"]["references"] == 4 and body["scores"]["capacity"] == 2
    assert body["favourite"] is True and body["owner"] == "Sales"


def test_null_clears_one_rating(tenders: TestClient) -> None:
    body = tenders.patch(URL, json={"scores": {"technicalFit": None}}).json()
    assert body["assessment"]["scores"]["technicalFit"] is None
    assert "technical_fit" in body["score"]["openCriteria"]


@pytest.mark.parametrize(
    "body",
    [
        {"scores": {"references": 6}},
        {"scores": {"references": -1}},
        {"scores": {"references": True}},
        {"scores": {"price": 3}},
        {"status": "Maybe"},
        {"unknown": 1},
        {"owner": None},
        {"owner": "x" * 301},
        {"scores": None},
        {"nextAction": "x" * 5001},
        {"marginPercent": 101},
        {"availableConsultants": -1},
        {"sapModules": "EWM"},
    ],
)
def test_wrong_values_are_refused(tenders: TestClient, body: dict) -> None:
    assert tenders.patch(URL, json=body).status_code == 422
    assert tenders.get(f"/api/v1/tenders/{ID}").json()["assessment"]["updatedAt"] is None


def test_unknown_tender(tenders: TestClient) -> None:
    assert tenders.patch("/api/v1/tenders/1-2026/assessment", json={"owner": "A"}).status_code == 404
    assert tenders.get("/api/v1/tenders/not-an-id").status_code == 422


def test_new_version_takes_over_assessment_request_and_history(tenders: TestClient) -> None:
    tenders.patch(URL, json={"owner": "Sales"})
    request_id = tenders.post("/api/v1/staffing-requests", json={**REQUEST, "tenderId": ID}).json()["id"]
    newer = {
        **SAMPLE[0],
        "id": "900000-2026",
        "versions": [
            {"id": "900000-2026", "published": "2026-12-17", "deadline": SAMPLE[0]["deadline"]},
            *SAMPLE[0]["versions"],
        ],
    }
    assert tenders.post("/api/v1/tenders/import", json=[newer]).json()["replaced"] == 1
    result = tenders.post("/api/v1/tenders/import", json=SAMPLE).json()
    assert result["ignored"] == 1

    ids = [t["id"] for t in all_tenders(tenders)]
    assert len(ids) == 20 and "900000-2026" in ids and ID not in ids
    assert tenders.get("/api/v1/tenders/900000-2026").json()["assessment"]["owner"] == "Sales"
    assert tenders.get(f"/api/v1/staffing-requests/{request_id}").json()["tenderId"] == "900000-2026"
    history = tenders.get("/api/v1/audit", params={"entity": "tender", "entityId": "900000-2026"}).json()
    assert [e["action"] for e in history["items"]] == ["assess"]


def test_changes_are_logged_with_user(tenders: TestClient) -> None:
    tenders.patch(URL, json={"favourite": True, "status": "Qualified"})
    assert [t["id"] for t in all_tenders(tenders, favourite=True)] == [ID]
    tenders.patch(URL, json={"status": "Bid/no-bid"})
    tenders.patch(URL, json={"status": "Bid/no-bid"})  # no change, no entry
    log = tenders.get("/api/v1/audit", params={"entity": "tender", "entityId": ID}).json()["items"]
    assert [e["changes"]["status"] for e in log] == ["Bid/no-bid", "Qualified"]
    assert {e["username"] for e in log} == {"admin.user"}


def test_filters_and_paging(tenders: TestClient) -> None:
    tenders.patch(URL, json={"favourite": True, "status": "Qualified"})
    assert [t["id"] for t in all_tenders(tenders, favourite=True)] == [ID]
    assert [t["id"] for t in all_tenders(tenders, status="Qualified")] == [ID]
    assert len(all_tenders(tenders, status="Identified")) == 19
    assert all("S/4" in t["title"] + t["description"] for t in all_tenders(tenders, q="S/4"))
    page = tenders.get("/api/v1/tenders", params={"limit": 5, "offset": 5}).json()
    assert page["total"] == 20 and len(page["items"]) == 5
    deadlines = [t["deadline"] for t in all_tenders(tenders) if t["deadline"]]
    assert deadlines == sorted(deadlines)


def label(api: TestClient, **body: object) -> str:
    return api.patch(URL, json=body).json()["score"]["label"]


def every(value: int) -> dict[str, int]:
    return dict.fromkeys(["technicalFit", "references", "capacity", "commercial", "strategic"], value)


def test_decision_thresholds(tenders: TestClient) -> None:
    assert label(tenders, scores=every(2)) == "No bid"
    assert label(tenders, scores=every(3)) == "Escalate"  # exactly 60
    assert label(tenders, scores={**every(4), "references": 3}) == "Consider bid"  # exactly 75


def test_new_tender_shows_a_range(tenders: TestClient) -> None:
    score = tenders.get(f"/api/v1/tenders/{ID}").json()["score"]
    assert (score["label"], score["low"], score["high"]) == ("Needs input", 30, 100)


@pytest.mark.parametrize("body", [{"blocker": "Reference missing"}, {"mandatoryCriteriaMet": False}])
def test_blockers_win(tenders: TestClient, body: dict) -> None:
    assert label(tenders, scores=every(5), **body) == "No bid"


def test_half_of_the_sample_needs_a_review(tenders: TestClient) -> None:
    assert sum(t["score"]["label"] != "No bid" for t in all_tenders(tenders)) == 10
    assert len(all_tenders(tenders, openOnly=True)) < 20


@pytest.mark.parametrize(
    "now, expected", [(datetime(2027, 1, 4, 18), "Needs input"), (datetime(2027, 1, 5, 0, 30), "No bid")]
)
def test_date_only_deadline_is_open_until_midnight(
    tenders: TestClient, monkeypatch, now: datetime, expected: str
) -> None:
    date_only = {**SAMPLE[1], "id": "123456-2026", "deadline": "2027-01-04", "versions": []}
    tenders.post("/api/v1/tenders/import", json=[date_only])
    monkeypatch.setattr(clock, "now", lambda: now)
    assert tenders.get("/api/v1/tenders/123456-2026").json()["score"]["label"] == expected


def test_register_fields(tenders: TestClient) -> None:
    body = {
        "lot": "Lot 1",
        "contact": "Procurement office",
        "eligibility": "Three S/4HANA references",
        "availableConsultants": 3,
        "revenuePotentialEur": 480000,
        "marginPercent": 18.5,
        "followUpOn": "2026-12-22",
        "sapModules": ["EWM", "S/4HANA"],
    }
    saved = tenders.patch(URL, json=body).json()["assessment"]
    assert {k: saved[k] for k in body} == body


def test_overview_and_scorecard(tenders: TestClient) -> None:
    tenders.patch(URL, json={"favourite": True})
    data = tenders.get("/api/v1/overview").json()["tenders"]
    assert data["total"] == 20 and data["favourites"] == 1
    assert sum(data["decisions"].values()) == data["open"]
    card = tenders.get("/api/v1/scorecards").json()["tenders"]
    assert sum(c["weight"] for c in card["criteria"]) == 100
    assert card["thresholds"] == {"bid": 75, "escalate": 60}
