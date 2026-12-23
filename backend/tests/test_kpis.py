from fastapi.testclient import TestClient

from tests.conftest import CANDIDATE, FREELANCER, JOB, REQUEST

OPPORTUNITY = {
    "title": "SAP S/4HANA rollout support",
    "channel": "Supplier portal",
    "platform": "Group supplier portal",
    "buyer": "Sample Logistics Group",
    "deadline": "2027-01-20",
    "valueEur": 300000,
}
CHECKS = ["statusReview", "agencyWorkReview", "contractReview", "clientApproval", "privacyReview", "evidenceReview"]


def test_manual_opportunity_lifecycle(tenders: TestClient) -> None:
    created = tenders.post("/api/v1/tenders", json=OPPORTUNITY)
    assert created.status_code == 201, created.text
    opp = created.json()
    assert opp["id"] == "OPP-1" and opp["channel"] == "Supplier portal" and opp["url"] == ""
    assert opp["score"]["label"] == "Needs input", "no automatic technical fit of 0 for manual entries"
    assert tenders.post("/api/v1/tenders", json={**OPPORTUNITY, "title": "Second"}).json()["id"] == "OPP-2"

    url = "/api/v1/tenders/OPP-1"
    changed = tenders.patch(url, json={"deadline": "2027-02-01", "url": "https://example.com/rfp"}).json()
    assert changed["deadline"] == "2027-02-01" and changed["url"] == "https://example.com/rfp"
    assessed = tenders.patch(f"{url}/assessment", json={"status": "Qualified"}).json()
    assert assessed["assessment"]["status"] == "Qualified"

    listed = tenders.get("/api/v1/tenders", params={"channel": "Supplier portal"}).json()
    assert [t["id"] for t in listed["items"]] == ["OPP-2", "OPP-1"], "sorted by deadline"
    rid = tenders.post("/api/v1/staffing-requests", json={**REQUEST, "tenderId": "OPP-1"}).json()["id"]

    assert tenders.delete(url).status_code == 204
    assert tenders.get(url).status_code == 404
    assert tenders.get(f"/api/v1/staffing-requests/{rid}").json()["tenderId"] is None


def test_ted_notices_are_not_edited_by_hand(tenders: TestClient) -> None:
    ted = tenders.get("/api/v1/tenders", params={"limit": 1}).json()["items"][0]["id"]
    assert tenders.patch(f"/api/v1/tenders/{ted}", json={"title": "Changed"}).status_code == 409
    assert tenders.delete(f"/api/v1/tenders/{ted}").status_code == 409


def test_invalid_opportunities_are_refused(api: TestClient) -> None:
    for change in ({"channel": "TED"}, {"title": ""}, {"url": "javascript:x"}, {"deadline": "soon"}, {"kind": "x"}):
        assert api.post("/api/v1/tenders", json={**OPPORTUNITY, **change}).status_code == 422
    assert api.get("/api/v1/tenders/OPP-x").status_code == 422


def test_acquisition_kpis(tenders: TestClient) -> None:
    tenders.post("/api/v1/tenders", json=OPPORTUNITY)
    ids = [t["id"] for t in tenders.get("/api/v1/tenders", params={"limit": 5}).json()["items"]]
    bid = ["Qualified", "Bid/no-bid", "Submitted"]
    paths = [["Qualified"], bid, [*bid, "Won"], [*bid, "Lost"], ["No bid"]]
    for tid, path, revenue in zip(ids, paths, [100000, 200000, 50000, 70000, 10000], strict=True):
        for status in path:
            body = {"status": status, "revenuePotentialEur": revenue}
            assert tenders.patch(f"/api/v1/tenders/{tid}/assessment", json=body).status_code == 200
    data = tenders.get("/api/v1/kpis").json()
    a = data["acquisition"]
    assert a["newOpportunities"] == 21 and a["newByChannel"] == {"TED": 20, "Supplier portal": 1}
    assert (a["qualified"], a["bidsSubmitted"], a["won"], a["lost"], a["noBid"]) == (4, 3, 1, 1, 1)
    assert a["winRatePercent"] == 50 and a["openPipelineValueEur"] == 300000
    assert data["days"] == 30 and a["targets"]["bidsSubmitted"] == "4 per month"
    assert tenders.get("/api/v1/kpis", params={"days": 0}).status_code == 422


def test_freelancer_kpis(api: TestClient) -> None:
    f1 = api.post("/api/v1/freelancers", json=FREELANCER).json()["id"]
    f2 = api.post("/api/v1/freelancers", json={**FREELANCER, "name": "Second Sample"}).json()["id"]
    rid = api.post("/api/v1/staffing-requests", json=REQUEST).json()["id"]
    for fid, rate in ((f1, 950), (f2, 1000)):
        body = {"freelancerId": fid, "contractorDayRateEur": rate, "expensesPerDayEur": 50}
        api.post(f"/api/v1/staffing-requests/{rid}/proposals", json=body)
    f = api.get("/api/v1/kpis").json()["freelancers"]
    assert (f["newRequests"], f["openRequests"], f["proposalsPerOpenRequest"]) == (1, 1, 2)
    assert f["averageMarginPercent"] == 14.6  # mean of 200/1200 = 16.7 % and 150/1200 = 12.5 %
    assert f["shortlistDays"] is not None and f["shortlistDays"] < 1
    assert f["availabilityToCheck"] == 2


def test_recruiting_kpis_follow_stage_history(api: TestClient) -> None:
    job = api.post("/api/v1/jobs", json=JOB).json()["id"]
    people = [api.post("/api/v1/candidates", json={**CANDIDATE, "name": f"Sample {i}"}).json()["id"] for i in range(3)]
    apps = [api.post(f"/api/v1/jobs/{job}/applications", json={"candidateId": c}).json()["id"] for c in people]
    paths = [
        ["Contacted", "Response", "Initial interview", "Technical interview", "Offer", "Contract"],
        ["Contacted", "Response", "Initial interview", "Rejected"],
        ["Contacted", "No interest"],
    ]
    for aid, path in zip(apps, paths, strict=True):
        for stage in path:
            api.patch(f"/api/v1/applications/{aid}", json={"stage": stage})
    api.patch(f"/api/v1/applications/{apps[0]}", json={"notes": "No stage change"})
    r = api.get("/api/v1/kpis").json()["recruiting"]
    assert (r["identified"], r["contacted"], r["responses"]) == (3, 3, 2)
    assert r["responseRatePercent"] == 66.7
    assert (r["initialInterviews"], r["technicalInterviews"], r["offers"], r["hires"]) == (2, 1, 1, 1)
    assert r["offerAcceptancePercent"] == 100 and r["timeToHireDays"] is not None
    assert r["targets"]["responseRate"] == "30 %"


def test_stage_history_is_deleted_with_the_candidate(api: TestClient) -> None:
    job = api.post("/api/v1/jobs", json=JOB).json()["id"]
    cid = api.post("/api/v1/candidates", json=CANDIDATE).json()["id"]
    aid = api.post(f"/api/v1/jobs/{job}/applications", json={"candidateId": cid}).json()["id"]
    api.patch(f"/api/v1/applications/{aid}", json={"stage": "Contacted"})
    assert api.get("/api/v1/kpis").json()["recruiting"]["contacted"] == 1
    api.delete(f"/api/v1/candidates/{cid}")
    assert api.get("/api/v1/kpis").json()["recruiting"]["contacted"] == 0
