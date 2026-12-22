from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import demo_data
from app.privacy import service as privacy
from tests.conftest import CANDIDATE, FREELANCER, JOB, REQUEST


def test_due_list_and_purge(api: TestClient) -> None:
    old = api.post("/api/v1/candidates", json={**CANDIDATE, "retentionUntil": "2026-12-01"}).json()
    soon = api.post("/api/v1/freelancers", json={**FREELANCER, "retentionUntil": "2026-12-30"}).json()
    later = api.post("/api/v1/candidates", json={**CANDIDATE, "name": "Kept Sample"}).json()
    job_id = api.post("/api/v1/jobs", json=JOB).json()["id"]
    api.post(f"/api/v1/jobs/{job_id}/applications", json={"candidateId": old["id"]})

    due = api.get("/api/v1/privacy/due", params={"withinDays": 30}).json()
    assert [(d["type"], d["id"], d["overdue"]) for d in due] == [
        ("candidate", old["id"], True),
        ("freelancer", soon["id"], False),
    ]
    assert api.get("/api/v1/privacy/due", params={"withinDays": 0}).json()[0]["id"] == old["id"]

    assert api.post("/api/v1/privacy/purge").json() == {"freelancers": 0, "candidates": 1}
    assert api.get(f"/api/v1/candidates/{old['id']}").status_code == 404
    assert api.get(f"/api/v1/jobs/{job_id}").json()["applications"] == []
    assert api.get(f"/api/v1/candidates/{later['id']}").status_code == 200
    assert api.get(f"/api/v1/freelancers/{soon['id']}").status_code == 200
    purge = api.get("/api/v1/audit", params={"entity": "privacy"}).json()["items"][0]
    assert purge["changes"] == {"freelancer": [], "candidate": [old["id"]]} and purge["username"] == "admin.user"


def test_purge_without_user_for_scheduled_runs(db: Session, api: TestClient) -> None:
    api.post("/api/v1/freelancers", json={**FREELANCER, "retentionUntil": "2026-12-01"})
    assert privacy.purge(db, user_id=None).freelancers == 1


def test_demo_data_loads_once(db: Session, tenders: TestClient) -> None:
    result = demo_data.load(db)
    assert result.model_dump() == {
        "freelancers": 6,
        "staffing_requests": 2,
        "proposals": 3,
        "jobs": 3,
        "candidates": 8,
        "applications": 5,
        "opportunities": 1,
    }
    assert not demo_data.is_empty(db)
    requests = tenders.get("/api/v1/staffing-requests").json()["items"]
    assert all(r["tenderId"] for r in requests)
    best = tenders.get(f"/api/v1/staffing-requests/{requests[0]['id']}").json()["proposals"][0]
    assert best["score"]["label"] == "Priority" and best["readyForApproval"]
    assert {d["overdue"] for d in tenders.get("/api/v1/privacy/due").json()} == {True, False}
    names = [f["name"] for f in tenders.get("/api/v1/freelancers").json()["items"]]
    assert all(n.startswith("Sample ") for n in names)
    try:
        demo_data.load(db)
    except ValueError:
        pass
    else:
        raise AssertionError("demo data must not load twice")


def test_demo_data_refuses_real_data(db: Session, api: TestClient) -> None:
    api.post("/api/v1/staffing-requests", json=REQUEST)
    try:
        demo_data.load(db)
    except ValueError as error:
        assert "without freelancers" in str(error)
    else:
        raise AssertionError("demo data must not mix with real data")
