import json
import os
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

os.environ.setdefault("APP_SECRET_KEY", "test-secret-key-with-at-least-32-characters")
os.environ.setdefault("APP_DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.service import create_user
from app.core import clock
from app.core.database import get_db, make_engine
from app.main import app
from app.models import Base

DATA = Path(__file__).parents[1] / "data" / "tenders.json"
SAMPLE = json.loads(DATA.read_text(encoding="utf-8"))
NOW = datetime(2026, 12, 16, 8, 30)
PASSWORD = "correct-horse-battery"


@pytest.fixture
def db() -> Iterator[Session]:
    engine = make_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override() -> Iterator[Session]:
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override
    with factory() as session:
        yield session
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture(autouse=True)
def frozen_time(monkeypatch: pytest.MonkeyPatch) -> datetime:
    monkeypatch.setattr(clock, "now", lambda: NOW)
    return NOW


@pytest.fixture
def anonymous(db: Session) -> TestClient:
    return TestClient(app)


def sign_in(client: TestClient, username: str, password: str = PASSWORD) -> TestClient:
    response = client.post("/api/v1/auth/token", data={"username": username, "password": password})
    assert response.status_code == 200, response.text
    client.headers["Authorization"] = f"Bearer {response.json()['accessToken']}"
    return client


@pytest.fixture
def api(db: Session) -> TestClient:
    create_user(db, "admin.user", PASSWORD, role="admin")
    return sign_in(TestClient(app), "admin.user")


@pytest.fixture
def member_api(db: Session) -> TestClient:
    create_user(db, "member.user", PASSWORD, role="member")
    return sign_in(TestClient(app), "member.user")


@pytest.fixture
def tenders(api: TestClient) -> TestClient:
    assert api.post("/api/v1/tenders/import", json=SAMPLE).status_code == 200
    return api


FREELANCER = {
    "name": "Sample Freelancer",
    "email": "freelancer@example.com",
    "profileType": "SAP functional",
    "sapModules": ["EWM", "TM"],
    "skills": ["Cutover"],
    "legalBasis": "Legitimate interest",
    "dayRateEur": 950,
}
REQUEST = {"title": "EWM consultant for rollout", "profileType": "SAP functional", "clientDayRateEur": 1200}
CANDIDATE = {
    "name": "Sample Candidate",
    "email": "candidate@example.com",
    "roleInterest": "Senior Consultant",
    "seniority": "Senior",
    "expertise": ["EWM", "S/4HANA"],
    "legalBasis": "Pre-contractual measures",
}
JOB = {"title": "Senior SAP EWM Consultant", "roleLevel": "Senior Consultant", "focusAreas": ["EWM"]}
