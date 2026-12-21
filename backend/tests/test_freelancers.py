import pytest
from fastapi.testclient import TestClient

from tests.conftest import FREELANCER, REQUEST, SAMPLE


@pytest.fixture
def freelancer(api: TestClient) -> dict:
    response = api.post("/api/v1/freelancers", json=FREELANCER)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def request_id(api: TestClient) -> int:
    return api.post("/api/v1/staffing-requests", json=REQUEST).json()["id"]


def propose(api: TestClient, request_id: int, freelancer_id: int, **fields: object) -> dict:
    response = api.post(
        f"/api/v1/staffing-requests/{request_id}/proposals", json={"freelancerId": freelancer_id, **fields}
    )
    assert response.status_code == 201, response.text
    return response.json()


def every(value: int) -> dict[str, int]:
    keys = [
        "technicalExpertise",
        "projectReferences",
        "availability",
        "commercialFit",
        "communication",
        "certifications",
    ]
    return dict.fromkeys(keys, value)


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
    data = api.get("/api/v1/overview").json()["freelancers"]
    assert (data["pool"], data["deletionOverdue"]) == (2, 1)


def test_freelancers_need_sign_in(anonymous: TestClient) -> None:
    assert anonymous.get("/api/v1/freelancers").status_code == 401


def test_request_must_point_to_a_known_tender(api: TestClient) -> None:
    assert api.post("/api/v1/staffing-requests", json={**REQUEST, "tenderId": "1-2026"}).status_code == 422


def test_request_linked_to_tender(tenders: TestClient) -> None:
    tid = SAMPLE[0]["id"]
    created = tenders.post("/api/v1/staffing-requests", json={**REQUEST, "tenderId": tid}).json()
    listed = tenders.get("/api/v1/staffing-requests", params={"tenderId": tid}).json()
    assert [r["id"] for r in listed["items"]] == [created["id"]]


def test_proposal_scoring_and_commercials(api: TestClient, freelancer: dict, request_id: int) -> None:
    p = propose(api, request_id, freelancer["id"], contractorDayRateEur=950, expensesPerDayEur=50)
    assert p["score"]["label"] == "Needs input" and (p["score"]["low"], p["score"]["high"]) == (20, 100)
    assert p["commercials"]["contributionPerDayEur"] == 200 and p["commercials"]["marginPercent"] == 16.7

    url = f"/api/v1/proposals/{p['id']}"
    assert api.patch(url, json={"scores": every(4)}).json()["score"]["label"] == "Priority"  # exactly 80
    assert api.patch(url, json={"scores": {"technicalExpertise": 3}}).json()["score"]["label"] == "Standard"
    assert api.patch(url, json={"mandatoryCriteriaMet": False}).json()["score"]["label"] == "Not suitable"
    assert api.patch(url, json={"scores": {"technicalExpertise": 0}}).status_code == 422


CHECKS = ["statusReview", "agencyWorkReview", "contractReview", "clientApproval", "privacyReview", "evidenceReview"]


def test_approval_gates(api: TestClient, freelancer: dict, request_id: int) -> None:
    p = propose(api, request_id, freelancer["id"], mandatoryCriteriaMet=True)
    assert p["readyForApproval"] is False and p["complianceCleared"] is False
    assert p["openChecks"] == [
        "status_review",
        "agency_work_review",
        "contract_review",
        "client_approval",
        "privacy_review",
        "evidence_review",
    ]
    url = f"/api/v1/proposals/{p['id']}"
    first = api.patch(url, json={"compliance": {"statusReview": True, "contractReview": True}}).json()
    assert first["compliance"]["statusReview"] is True and len(first["openChecks"]) == 4
    rest = api.patch(url, json={"compliance": dict.fromkeys(CHECKS[1:], True)}).json()
    assert rest["compliance"]["statusReview"] is True, "checks merge one by one"
    assert rest["complianceCleared"] and rest["readyForApproval"]
    failed = api.patch(url, json={"compliance": {"agencyWorkReview": False}}).json()
    assert failed["openChecks"] == ["agency_work_review"] and failed["readyForApproval"] is False
    assert api.patch(url, json={"complianceCleared": True}).status_code == 422


def test_intermediary_fee_and_terms(api: TestClient, freelancer: dict, request_id: int) -> None:
    p = propose(
        api,
        request_id,
        freelancer["id"],
        contractorDayRateEur=900,
        expensesPerDayEur=50,
        intermediaryFeePerDayEur=90,
        billingModel="Daily rate",
        hoursPerDay=8,
        paymentTermsDays=30,
    )
    assert p["commercials"]["contributionPerDayEur"] == 160 and p["commercials"]["marginPercent"] == 13.3
    assert (p["billingModel"], p["hoursPerDay"], p["paymentTermsDays"]) == ("Daily rate", 8, 30)
    url = f"/api/v1/proposals/{p['id']}"
    for bad in ({"billingModel": "Per mood"}, {"hoursPerDay": 0}, {"intermediaryFeePerDayEur": -1}):
        assert api.patch(url, json=bad).status_code == 422


def test_availability_freshness(api: TestClient, freelancer: dict) -> None:
    assert freelancer["availabilityStale"] is True  # never checked
    fid = freelancer["id"]
    fresh = api.patch(f"/api/v1/freelancers/{fid}", json={"availabilityCheckedOn": "2026-11-01"}).json()
    assert fresh["availabilityStale"] is False  # 45 days before the frozen today, limit 60
    old = api.post("/api/v1/freelancers", json={**FREELANCER, "availabilityCheckedOn": "2026-10-01"}).json()
    assert old["availabilityStale"] is True

    def ids(**params: object) -> list[int]:
        return [f["id"] for f in api.get("/api/v1/freelancers", params=params).json()["items"]]

    assert ids(availabilityStale=True) == [old["id"]] and ids(availabilityStale=False) == [fid]
    assert api.get("/api/v1/overview").json()["freelancers"]["availabilityStale"] == 1
    assert api.post("/api/v1/freelancers", json={**FREELANCER, "availabilityStale": False}).status_code == 422


def test_duplicate_proposal_and_ranking(api: TestClient, freelancer: dict, request_id: int) -> None:
    second = api.post("/api/v1/freelancers", json={**FREELANCER, "name": "Second Sample"}).json()
    propose(api, request_id, freelancer["id"], scores=every(3))
    propose(api, request_id, second["id"], scores=every(5))
    duplicate = api.post(f"/api/v1/staffing-requests/{request_id}/proposals", json={"freelancerId": second["id"]})
    assert duplicate.status_code == 409
    detail = api.get(f"/api/v1/staffing-requests/{request_id}").json()
    assert [p["freelancer"]["id"] for p in detail["proposals"]] == [second["id"], freelancer["id"]]
    assert detail["proposalCount"] == 2


def test_erasure_removes_proposals(api: TestClient, freelancer: dict, request_id: int) -> None:
    propose(api, request_id, freelancer["id"])
    assert api.delete(f"/api/v1/freelancers/{freelancer['id']}").status_code == 204
    detail = api.get(f"/api/v1/staffing-requests/{request_id}").json()
    assert detail["proposals"] == [] and detail["proposalCount"] == 0


def test_freelancer_shows_where_proposed(api: TestClient, freelancer: dict, request_id: int) -> None:
    propose(api, request_id, freelancer["id"])
    listed = api.get(f"/api/v1/freelancers/{freelancer['id']}/proposals").json()
    assert [p["request"]["id"] for p in listed] == [request_id]


def test_deleting_a_request_removes_its_proposals(api: TestClient, freelancer: dict, request_id: int) -> None:
    propose(api, request_id, freelancer["id"])
    assert api.delete(f"/api/v1/staffing-requests/{request_id}").status_code == 204
    assert api.get(f"/api/v1/freelancers/{freelancer['id']}/proposals").json() == []
    assert api.get(f"/api/v1/freelancers/{freelancer['id']}").status_code == 200


def test_overview_counts_staffing(api: TestClient, freelancer: dict, request_id: int) -> None:
    p = propose(api, request_id, freelancer["id"], scores=every(5), mandatoryCriteriaMet=True)
    api.patch(f"/api/v1/proposals/{p['id']}", json={"compliance": dict.fromkeys(CHECKS, True)})
    data = api.get("/api/v1/overview").json()["freelancers"]
    assert (data["openRequests"], data["priorityProposals"], data["readyForApproval"]) == (1, 1, 1)
    card = api.get("/api/v1/scorecards").json()["freelancers"]
    assert sum(c["weight"] for c in card["criteria"]) == 100 and card["thresholds"] == {"priority": 80}
