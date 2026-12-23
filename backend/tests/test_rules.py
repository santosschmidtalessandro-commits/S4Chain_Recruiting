"""Exact money values and the allowed order of tender status changes."""

from decimal import Decimal

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app import cli
from app.core import database
from app.tenders import ted
from tests.conftest import FREELANCER, REQUEST

URL = "/api/v1/tenders/OPP-1"
OPPORTUNITY = {"title": "SAP S/4HANA rollout support", "channel": "Direct contact", "valueEur": 250000.5}


@pytest.fixture
def opportunity(api: TestClient) -> TestClient:
    assert api.post("/api/v1/tenders", json=OPPORTUNITY).status_code == 201
    return api


def move(api: TestClient, status: str) -> int:
    return api.patch(f"{URL}/assessment", json={"status": status}).status_code


# Money


def test_amounts_are_exact_and_stay_numbers(api: TestClient) -> None:
    fid = api.post("/api/v1/freelancers", json=FREELANCER).json()["id"]
    rid = api.post("/api/v1/staffing-requests", json={**REQUEST, "clientDayRateEur": 1200.10}).json()["id"]
    body = {
        "freelancerId": fid,
        "contractorDayRateEur": 950.05,
        "expensesPerDayEur": 49.95,
        "intermediaryFeePerDayEur": 0.1,
    }
    c = api.post(f"/api/v1/staffing-requests/{rid}/proposals", json=body).json()["commercials"]
    # With floating point this is 199.99999999999997; with exact amounts it is 200.
    assert c["contributionPerDayEur"] == 200 and isinstance(c["contributionPerDayEur"], float)
    assert c["clientDayRateEur"] == 1200.1 and c["marginPercent"] == 16.7


def test_contribution_may_be_negative(api: TestClient) -> None:
    fid = api.post("/api/v1/freelancers", json=FREELANCER).json()["id"]
    rid = api.post("/api/v1/staffing-requests", json=REQUEST).json()["id"]
    body = {"freelancerId": fid, "contractorDayRateEur": 1250}
    c = api.post(f"/api/v1/staffing-requests/{rid}/proposals", json=body).json()["commercials"]
    assert c["contributionPerDayEur"] == -50 and c["marginPercent"] == -4.2


@pytest.mark.parametrize("value", [950.555, -1, 100_000_000.01, "a lot"])
def test_amounts_need_whole_cents_within_range(api: TestClient, value: object) -> None:
    response = api.post("/api/v1/freelancers", json={**FREELANCER, "dayRateEur": value})
    assert response.status_code == 422


def test_amounts_are_stored_exactly(opportunity: TestClient) -> None:
    assert opportunity.get(URL).json()["valueEur"] == 250000.5
    opportunity.patch(f"{URL}/assessment", json={"revenuePotentialEur": "1234.56"})
    assert opportunity.get(URL).json()["assessment"]["revenuePotentialEur"] == 1234.56
    log = opportunity.get("/api/v1/audit", params={"entity": "tender", "entityId": "OPP-1"}).json()["items"]
    assert log[0]["changes"] == {"revenue_potential_eur": 1234.56}


def test_ted_values_are_rounded_to_cents() -> None:
    notice = {"publication-number": "1-2026", "notice-title": {"eng": "SAP"}, "estimated-value-proc": "1999.999"}
    tender = ted.to_tender(notice)
    assert tender is not None and tender.value_eur == Decimal("2000.00")


# Status order


def test_new_tender_offers_its_next_statuses(opportunity: TestClient) -> None:
    assessment = opportunity.get(URL).json()["assessment"]
    assert assessment["status"] == "Identified"
    assert assessment["nextStatuses"] == ["Qualified", "No bid"]


def test_status_follows_the_bid_process(opportunity: TestClient) -> None:
    for status in ("Qualified", "Bid/no-bid", "Submitted", "Negotiation", "Won"):
        assert move(opportunity, status) == 200
    assert opportunity.get(URL).json()["assessment"]["nextStatuses"] == ["Negotiation"]


@pytest.mark.parametrize(
    ("path", "jump"),
    [([], "Won"), ([], "Submitted"), (["Qualified"], "Lost"), (["Qualified", "Bid/no-bid", "Submitted"], "No bid")],
)
def test_skipping_steps_is_refused(opportunity: TestClient, path: list[str], jump: str) -> None:
    for status in path:
        assert move(opportunity, status) == 200
    response = opportunity.patch(f"{URL}/assessment", json={"status": jump, "owner": "Sales"})
    assert response.status_code == 409
    assert response.json()["detail"].startswith("A tender cannot move from")
    assessment = opportunity.get(URL).json()["assessment"]
    assert assessment["owner"] == ""  # nothing of the refused change is saved


def test_corrections_and_reopening(opportunity: TestClient) -> None:
    assert move(opportunity, "Qualified") == 200
    assert move(opportunity, "Identified") == 200  # one step back
    assert move(opportunity, "No bid") == 200
    assert move(opportunity, "Qualified") == 409
    assert move(opportunity, "Identified") == 200  # reopened
    for status in ("Qualified", "Bid/no-bid", "Submitted", "Lost", "Negotiation", "Won"):
        assert move(opportunity, status) == 200


def test_other_fields_change_without_a_status(opportunity: TestClient) -> None:
    move(opportunity, "Qualified")
    response = opportunity.patch(f"{URL}/assessment", json={"owner": "Sales", "status": "Qualified"})
    assert response.status_code == 200 and response.json()["assessment"]["owner"] == "Sales"


# Migration


def test_migration_rounds_existing_amounts(tmp_path, monkeypatch) -> None:
    engine = database.make_engine(f"sqlite:///{tmp_path / 'old.db'}")
    monkeypatch.setattr(database, "get_engine", lambda: engine)
    config = Config(str(cli.BASE_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(cli.BASE_DIR / "migrations"))
    command.upgrade(config, "0009")
    with engine.begin() as connection:
        connection.execute(
            sa.text(
                "INSERT INTO tenders (id, short_name, kind, channel, title, buyer, description, deadline, "
                "deadline_moved_from, value_eur, platform, note, url, fit, fit_reasons, versions, created_at, "
                "updated_at) VALUES ('1-2026', '', 'competition', 'TED', 'Old notice', '', '', '', '', 1999.999, '', "
                "'', 'https://ted.europa.eu', 0, '[]', '[]', '2026-12-01', '2026-12-01')"
            )
        )
    command.upgrade(config, "head")
    with engine.connect() as connection:
        value = connection.execute(sa.text("SELECT value_eur FROM tenders")).scalar_one()
    assert Decimal(str(value)) == Decimal("2000.00")
    engine.dispose()
