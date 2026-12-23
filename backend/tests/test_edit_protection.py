"""Edit protection: a change based on an outdated version is refused instead of overwriting newer work."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.freelancers.models import Freelancer
from tests.conftest import CANDIDATE, FREELANCER, JOB, REQUEST

API = "/api/v1"


def new_freelancer(api: TestClient) -> tuple[str, str]:
    return f"{API}/freelancers/{api.post(f'{API}/freelancers', json=FREELANCER).json()['id']}", "notes"


def new_request(api: TestClient) -> tuple[str, str]:
    return f"{API}/staffing-requests/{api.post(f'{API}/staffing-requests', json=REQUEST).json()['id']}", "owner"


def new_proposal(api: TestClient) -> tuple[str, str]:
    fid = api.post(f"{API}/freelancers", json=FREELANCER).json()["id"]
    rid = api.post(f"{API}/staffing-requests", json=REQUEST).json()["id"]
    pid = api.post(f"{API}/staffing-requests/{rid}/proposals", json={"freelancerId": fid}).json()["id"]
    return f"{API}/proposals/{pid}", "owner"


def new_job(api: TestClient) -> tuple[str, str]:
    return f"{API}/jobs/{api.post(f'{API}/jobs', json=JOB).json()['id']}", "owner"


def new_candidate(api: TestClient) -> tuple[str, str]:
    return f"{API}/candidates/{api.post(f'{API}/candidates', json=CANDIDATE).json()['id']}", "notes"


def new_application(api: TestClient) -> tuple[str, str]:
    jid = api.post(f"{API}/jobs", json=JOB).json()["id"]
    cid = api.post(f"{API}/candidates", json=CANDIDATE).json()["id"]
    aid = api.post(f"{API}/jobs/{jid}/applications", json={"candidateId": cid}).json()["id"]
    return f"{API}/applications/{aid}", "owner"


def new_opportunity(api: TestClient) -> tuple[str, str]:
    body = {"title": "SAP rollout support", "channel": "Direct contact"}
    return f"{API}/tenders/{api.post(f'{API}/tenders', json=body).json()['id']}", "buyer"


RECORDS = [new_freelancer, new_request, new_proposal, new_job, new_candidate, new_application, new_opportunity]


@pytest.mark.parametrize("make", RECORDS)
def test_outdated_change_is_refused(api: TestClient, make: Callable[[TestClient], tuple[str, str]]) -> None:
    url, field = make(api)
    first = api.patch(url, json={field: "First change", "version": 1})
    assert first.status_code == 200, first.text
    assert first.json()["version"] == 2
    stale = api.patch(url, json={field: "Second change", "version": 1})
    assert stale.status_code == 409
    assert stale.json()["detail"].startswith("Someone else saved a change to this record")
    after = api.patch(url, json={field: "First change"}).json()  # unchanged save: shows the stored state
    assert after["version"] == 2 and after[field] == "First change"  # the refused change saved nothing


@pytest.mark.parametrize("make", RECORDS)
def test_without_version_the_last_save_wins(api: TestClient, make: Callable[[TestClient], tuple[str, str]]) -> None:
    url, field = make(api)
    assert api.patch(url, json={field: "A"}).status_code == 200
    assert api.patch(url, json={field: "B"}).json()["version"] == 3
    assert api.patch(url, json={field: "B"}).json()["version"] == 3  # an unchanged save keeps the version


def test_assessment_has_its_own_version(api: TestClient) -> None:
    url, _ = new_opportunity(api)
    tender = api.get(url).json()
    assert tender["version"] == 1 and tender["assessment"]["version"] == 0
    saved = api.patch(f"{url}/assessment", json={"owner": "Sales", "version": 0}).json()
    assert saved["assessment"]["version"] == 1 and saved["version"] == 1
    late = api.patch(f"{url}/assessment", json={"owner": "Other", "version": 0})
    assert late.status_code == 409
    assert api.get(url).json()["assessment"]["owner"] == "Sales"


def test_negative_version_is_invalid(api: TestClient) -> None:
    url, field = new_freelancer(api)
    assert api.patch(url, json={field: "x", "version": -1}).status_code == 422


def test_two_saves_at_the_same_moment(api: TestClient, db: Session) -> None:
    """The database update also checks the version, so a save that started before another one finished fails."""
    url, _ = new_freelancer(api)
    loaded = db.get(Freelancer, int(url.rsplit("/", 1)[1]))
    assert loaded is not None
    api.patch(url, json={"notes": "saved first"})
    loaded.notes = "saved second"
    with pytest.raises(StaleDataError):
        db.commit()
