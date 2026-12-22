import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.tenders import ted

TED_SAMPLE = json.loads((Path(__file__).parent / "data" / "ted_search_sample.json").read_text(encoding="utf-8"))
NOTICES = {n["publication-number"]: n for n in TED_SAMPLE["notices"]}


def fake_ted(pages: list[list[dict[str, Any]]], status: int = 200) -> tuple[httpx.Client, list[dict[str, Any]]]:
    """A client that answers like TED, one page per request, and records the request bodies."""
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        if status != 200:
            return httpx.Response(status, json={"message": "bad query"})
        index = len(bodies) - 1
        token = f"page-{index + 1}" if index + 1 < len(pages) else None
        return httpx.Response(200, json={"notices": pages[index], "iterationNextToken": token, "timedOut": False})

    return httpx.Client(transport=httpx.MockTransport(handler)), bodies


def test_call_for_competition_is_mapped() -> None:
    tender = ted.to_tender(NOTICES["811672-2026"])
    assert tender is not None
    assert tender.id == "811672-2026"
    assert tender.kind == "competition"
    assert tender.title.startswith("Einführung einer integrierten Finanzplanung in der SAP Analytics Cloud")
    assert tender.buyer == "Universitätsklinikum Frankfurt"
    assert str(tender.published) == "2026-11-23"
    assert tender.deadline == "2026-12-21T12:00"
    assert tender.value_eur == 160000.0
    assert tender.sme_suitable is False
    assert tender.url == "https://ted.europa.eu/en/notice/-/detail/811672-2026"
    assert tender.note == "Open procedure. Frankfurt am Main. CPV 72268000, 72263000"
    assert tender.fit == 5
    assert "SAP in the title" in tender.fit_reasons


def test_sap_only_in_description_counts() -> None:
    tender = ted.to_tender(NOTICES["815209-2026"])
    assert tender is not None
    assert "SAP SF Employee Central" in tender.description
    assert tender.fit_reasons[0] == "SAP in the description"
    assert tender.deadline == ""
    assert tender.sme_suitable is True


@pytest.mark.parametrize("number", ["812582-2026", "816645-2026", "817269-2026"])
def test_notices_without_sap_are_skipped(number: str) -> None:
    assert ted.to_tender(NOTICES[number]) is None


def test_missing_fields_and_other_currencies() -> None:
    notice = {
        "publication-number": "1-2026",
        "notice-type": "pin-only",
        "notice-title": {"eng": f"Switzerland {ted.DASH} Software {ted.DASH} SAP S/4HANA roadmap"},
        "estimated-value-proc": "100000",
        "estimated-value-cur-proc": "CHF",
        "deadline-receipt-request-date-lot": ["2027-01-20+01:00", "2027-01-15+01:00"],
    }
    tender = ted.to_tender(notice)
    assert tender is not None
    assert tender.kind == "planning"
    assert tender.title == "SAP S/4HANA roadmap"
    assert tender.value_eur is None
    assert tender.deadline == "2027-01-15"
    assert tender.url == "https://ted.europa.eu/en/notice/-/detail/1-2026"


def test_fetch_pages_through_results_and_imports(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ted, "PAGE_SIZE", 6)
    notices = TED_SAMPLE["notices"]
    client, bodies = fake_ted([notices[:6], notices[6:]])
    result = ted.fetch(db, user=None, days=7, client=client, pause=0)

    assert result.received == 10
    assert result.skipped_without_sap == 5
    assert result.imported.created == 5
    assert bodies[0]["query"].endswith("AND publication-date>=today(-7)")
    assert bodies[0]["paginationMode"] == "ITERATION"
    assert "iterationNextToken" not in bodies[0]
    assert bodies[1]["iterationNextToken"] == "page-1"


def test_fetch_is_safe_to_repeat(db: Session) -> None:
    for _ in range(2):
        client, _bodies = fake_ted([TED_SAMPLE["notices"]])
        result = ted.fetch(db, user=None, client=client, pause=0)
    assert result.imported.created == 0
    assert result.imported.updated == 0


def test_fetch_stops_at_the_limit(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ted.get_settings(), "ted_max_notices", 3)
    client, bodies = fake_ted([TED_SAMPLE["notices"]])
    result = ted.fetch(db, user=None, client=client, pause=0)
    assert result.received == 3
    assert bodies[0]["limit"] == 3


def test_ted_errors_are_reported(db: Session) -> None:
    client, _bodies = fake_ted([[]], status=400)
    with pytest.raises(ted.TedError, match="400"):
        ted.fetch(db, user=None, client=client, pause=0)


def test_endpoint_imports_and_keeps_assessments(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ted, "make_client", lambda: fake_ted([TED_SAMPLE["notices"]])[0])
    response = api.post("/api/v1/tenders/fetch-ted?days=3")
    assert response.status_code == 200, response.text
    assert response.json() == {
        "received": 10,
        "skippedWithoutSap": 5,
        "imported": {"created": 5, "updated": 0, "replaced": 0, "ignored": 0},
    }
    api.patch("/api/v1/tenders/811672-2026/assessment", json={"status": "Qualified", "favourite": True})
    api.post("/api/v1/tenders/fetch-ted")
    tender = api.get("/api/v1/tenders/811672-2026").json()
    assert tender["channel"] == "TED"
    assert tender["assessment"]["favourite"] is True


def test_endpoint_reports_ted_failure(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ted, "make_client", lambda: fake_ted([[]], status=500)[0])
    assert api.post("/api/v1/tenders/fetch-ted").status_code == 502


def test_endpoint_is_for_admins(member_api: TestClient) -> None:
    assert member_api.post("/api/v1/tenders/fetch-ted").status_code == 403
