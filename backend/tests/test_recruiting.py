import pytest
from fastapi.testclient import TestClient

from tests.conftest import CANDIDATE, JOB

KEYS = [
    "sapItExpertise",
    "projectExperience",
    "methodology",
    "communication",
    "teamwork",
    "languages",
    "motivation",
    "certifications",
]


@pytest.fixture
def job(api: TestClient) -> dict:
    response = api.post("/api/v1/jobs", json=JOB)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def candidate(api: TestClient) -> dict:
    response = api.post("/api/v1/candidates", json=CANDIDATE)
    assert response.status_code == 201, response.text
    return response.json()


def test_job_defaults_and_update(api: TestClient, job: dict) -> None:
    assert job["status"] == "Open" and job["headcount"] == 1
    url = f"/api/v1/jobs/{job['id']}"
    body = api.patch(url, json={"status": "On hold", "headcount": 2}).json()
    assert body["status"] == "On hold" and body["title"] == JOB["title"]
    assert api.patch(url, json={"title": None}).status_code == 422
    assert [j["id"] for j in api.get("/api/v1/jobs", params={"status": "On hold"}).json()["items"]] == [job["id"]]
    assert api.get("/api/v1/jobs", params={"status": "Open"}).json()["items"] == []


@pytest.mark.parametrize("change", [{"roleLevel": "Astronaut"}, {"headcount": 0}, {"workMode": "Moon"}, {"title": ""}])
def test_invalid_jobs_are_refused(api: TestClient, change: dict) -> None:
    assert api.post("/api/v1/jobs", json={**JOB, **change}).status_code == 422


def apply(api: TestClient, job_id: int, candidate_id: int, **fields: object) -> dict:
    response = api.post(f"/api/v1/jobs/{job_id}/applications", json={"candidateId": candidate_id, **fields})
    assert response.status_code == 201, response.text
    return response.json()


def test_candidate_defaults(candidate: dict) -> None:
    assert candidate["retentionUntil"] == "2027-06-14"  # 16 Dec 2026 + 180 days
    assert candidate["interest"] == "Unknown" and candidate["talentPool"] is False


@pytest.mark.parametrize(
    "change",
    [
        {"legalBasis": None},
        {"roleInterest": "Astronaut"},
        {"salaryExpectationEur": -5},
        {"yearsExperience": 99},
        {"seniority": "Guru"},
        {"email": "not-an-email"},
    ],
)
def test_invalid_candidates_are_refused(api: TestClient, change: dict) -> None:
    body = {k: v for k, v in {**CANDIDATE, **change}.items() if v is not None}
    assert api.post("/api/v1/candidates", json=body).status_code == 422


def test_talent_pool_and_expertise_filters(api: TestClient, candidate: dict) -> None:
    api.patch(f"/api/v1/candidates/{candidate['id']}", json={"talentPool": True})
    api.post("/api/v1/candidates", json={**CANDIDATE, "name": "Other Sample", "expertise": ["FI/CO"]})

    def names(**params: object) -> list[str]:
        return [c["name"] for c in api.get("/api/v1/candidates", params=params).json()["items"]]

    assert names(talentPool=True) == [CANDIDATE["name"]]
    assert names(expertise="FI/CO") == ["Other Sample"]
    assert names(roleInterest="Senior Consultant") == ["Other Sample", CANDIDATE["name"]]
    assert names(q="s/4hana") == [CANDIDATE["name"]]


def test_erasure_keeps_no_personal_values(api: TestClient, candidate: dict) -> None:
    api.patch(f"/api/v1/candidates/{candidate['id']}", json={"salaryExpectationEur": 85000})
    assert api.delete(f"/api/v1/candidates/{candidate['id']}").status_code == 204
    assert api.get(f"/api/v1/candidates/{candidate['id']}").status_code == 404
    log = api.get("/api/v1/audit", params={"entity": "candidate"}).json()["items"]
    text = str(log)
    assert CANDIDATE["name"] not in text and CANDIDATE["email"] not in text and "85000" not in text
    assert [e["action"] for e in log] == ["delete", "update", "create"]


def test_deleting_a_job(api: TestClient, job: dict) -> None:
    assert api.delete(f"/api/v1/jobs/{job['id']}").status_code == 204
    assert api.get(f"/api/v1/jobs/{job['id']}").status_code == 404


def test_overview_counts_recruiting(api: TestClient, job: dict, candidate: dict) -> None:
    api.patch(f"/api/v1/candidates/{candidate['id']}", json={"talentPool": True})
    api.post("/api/v1/candidates", json={**CANDIDATE, "name": "Old Sample", "retentionUntil": "2026-12-01"})
    apply(api, job["id"], candidate["id"])
    data = api.get("/api/v1/overview").json()["recruiting"]
    assert data == {"openJobs": 1, "activeApplications": 1, "talentPool": 1, "deletionOverdue": 1}


def test_recruiting_needs_sign_in(anonymous: TestClient) -> None:
    assert anonymous.get("/api/v1/jobs").status_code == 401
    assert anonymous.get("/api/v1/candidates").status_code == 401


def test_application_scoring(api: TestClient, job: dict, candidate: dict) -> None:
    a = apply(api, job["id"], candidate["id"])
    assert a["stage"] == "Identified"
    assert a["score"]["label"] == "Needs input" and (a["score"]["low"], a["score"]["high"]) == (20, 100)
    url = f"/api/v1/applications/{a['id']}"
    scored = api.patch(url, json={"scores": dict.fromkeys(KEYS, 4), "stage": "Initial interview"}).json()
    assert scored["score"]["label"] == "Scored" and scored["score"]["low"] == 80
    assert scored["stage"] == "Initial interview"
    assert api.patch(url, json={"mandatoryRequirementsMet": False}).json()["score"]["label"] == "Not suitable"
    assert api.patch(url, json={"stage": "Hired"}).status_code == 422
    assert api.patch(url, json={"scores": {"teamwork": 0}}).status_code == 422


def test_job_ranks_applications(api: TestClient, job: dict, candidate: dict) -> None:
    other = api.post("/api/v1/candidates", json={**CANDIDATE, "name": "Other Sample"}).json()
    apply(api, job["id"], candidate["id"], scores=dict.fromkeys(KEYS, 2))
    apply(api, job["id"], other["id"], scores=dict.fromkeys(KEYS, 5))
    assert api.post(f"/api/v1/jobs/{job['id']}/applications", json={"candidateId": other["id"]}).status_code == 409
    detail = api.get(f"/api/v1/jobs/{job['id']}").json()
    assert [a["candidate"]["id"] for a in detail["applications"]] == [other["id"], candidate["id"]]
    assert api.get("/api/v1/jobs").json()["items"][0]["applicationCount"] == 2
    listed = api.get(f"/api/v1/candidates/{candidate['id']}/applications").json()
    assert [a["job"]["id"] for a in listed] == [job["id"]]


def test_deleting_a_job_or_candidate_removes_applications(api: TestClient, job: dict, candidate: dict) -> None:
    apply(api, job["id"], candidate["id"])
    assert api.delete(f"/api/v1/candidates/{candidate['id']}").status_code == 204
    assert api.get(f"/api/v1/jobs/{job['id']}").json()["applications"] == []
    second = api.post("/api/v1/candidates", json=CANDIDATE).json()
    apply(api, job["id"], second["id"])
    assert api.delete(f"/api/v1/jobs/{job['id']}").status_code == 204
    assert api.get(f"/api/v1/candidates/{second['id']}/applications").json() == []
    assert api.get(f"/api/v1/candidates/{second['id']}").status_code == 200


def test_application_log_keeps_no_personal_values(api: TestClient, job: dict, candidate: dict) -> None:
    a = apply(api, job["id"], candidate["id"])
    api.patch(f"/api/v1/applications/{a['id']}", json={"notes": "Strong EWM background"})
    log = api.get("/api/v1/audit", params={"entity": "application"}).json()["items"]
    assert "Strong EWM" not in str(log) and log[0]["changes"] == {"fields": ["notes"]}


def test_recruiting_scorecard(api: TestClient) -> None:
    card = api.get("/api/v1/scorecards").json()["recruiting"]
    assert sum(c["weight"] for c in card["criteria"]) == 100 and len(card["criteria"]) == 8
