import pytest
from fastapi.testclient import TestClient

from tests.conftest import FREELANCER


@pytest.fixture
def freelancer(api: TestClient) -> dict:
    response = api.post("/api/v1/freelancers", json=FREELANCER)
    assert response.status_code == 201, response.text
    return response.json()


def test_deletion_date_defaults_to_retention_period(freelancer: dict) -> None:
    assert freelancer["retentionUntil"] == "2027-06-14"  # 16 Dec 2026 + 180 days
    assert freelancer["poolStatus"] == "Active"


def test_deletion_date_can_be_set(api: TestClient) -> None:
    body = api.post("/api/v1/freelancers", json={**FREELANCER, "retentionUntil": "2027-01-31"}).json()
    assert body["retentionUntil"] == "2027-01-31"


@pytest.mark.parametrize(
    "change",
    [
        {"legalBasis": None},
        {"legalBasis": "Because"},
        {"name": None},
        {"email": "not-an-email"},
        {"profileType": "Wizard"},
        {"profileUrl": "javascript:alert(1)"},
        {"dayRateEur": -1},
        {"extra": True},
    ],
)
def test_invalid_freelancers_are_refused(api: TestClient, change: dict) -> None:
    body = {k: v for k, v in {**FREELANCER, **change}.items() if v is not None}
    assert api.post("/api/v1/freelancers", json=body).status_code == 422


def test_update_and_filters(api: TestClient, freelancer: dict) -> None:
    fid = freelancer["id"]
    assert api.patch(f"/api/v1/freelancers/{fid}", json={"name": None}).status_code == 422
    assert api.patch(f"/api/v1/freelancers/{fid}", json={"retentionUntil": None}).status_code == 422
    body = api.patch(f"/api/v1/freelancers/{fid}", json={"location": "Hamburg", "availableFrom": "2027-02-01"}).json()
    assert body["location"] == "Hamburg" and body["name"] == FREELANCER["name"]

    def ids(**params: object) -> list[int]:
        return [f["id"] for f in api.get("/api/v1/freelancers", params=params).json()["items"]]

    assert ids(sapModule="EWM") == [fid] and ids(sapModule="FI/CO") == []
    assert ids(q="cutover") == [fid] and ids(q="Hamburg") == [fid]
    assert ids(availableBy="2027-01-15") == [] and ids(availableBy="2027-02-01") == [fid]
    assert ids(profileType="SAP technical") == [] and ids(poolStatus="Active") == [fid]


def test_unknown_freelancer(api: TestClient) -> None:
    assert api.get("/api/v1/freelancers/999").status_code == 404
    assert api.patch("/api/v1/freelancers/999", json={"location": "Berlin"}).status_code == 404
    assert api.delete("/api/v1/freelancers/999").status_code == 404


def test_erasure_keeps_no_personal_values(api: TestClient, freelancer: dict) -> None:
    api.patch(f"/api/v1/freelancers/{freelancer['id']}", json={"phone": "+49 40 123456"})
    assert api.delete(f"/api/v1/freelancers/{freelancer['id']}").status_code == 204
    assert api.get(f"/api/v1/freelancers/{freelancer['id']}").status_code == 404
    log = api.get("/api/v1/audit", params={"entity": "freelancer"}).json()["items"]
    text = str(log)
    assert FREELANCER["name"] not in text and FREELANCER["email"] not in text and "123456" not in text
    assert [e["action"] for e in log] == ["delete", "update", "create"]
    assert "name" in log[-1]["changes"]["fields"]


def test_overview_counts_pool(api: TestClient, freelancer: dict) -> None:
    api.post("/api/v1/freelancers", json={**FREELANCER, "name": "Paused Sample", "poolStatus": "On hold"})
    api.post("/api/v1/freelancers", json={**FREELANCER, "name": "Old Sample", "retentionUntil": "2026-12-01"})
    assert api.get("/api/v1/overview").json()["freelancers"] == {"pool": 2, "deletionOverdue": 1}


def test_freelancers_need_sign_in(anonymous: TestClient) -> None:
    assert anonymous.get("/api/v1/freelancers").status_code == 401
