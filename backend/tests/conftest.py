import json
import os
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

os.environ.setdefault("APP_DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core import clock
from app.core.database import get_db, make_engine
from app.main import app
from app.models import Base

DATA = Path(__file__).parents[1] / "data" / "tenders.json"
SAMPLE = json.loads(DATA.read_text(encoding="utf-8"))
NOW = datetime(2026, 12, 16, 8, 30)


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
def api(db: Session) -> TestClient:
    return TestClient(app)


@pytest.fixture
def tenders(api: TestClient) -> TestClient:
    assert api.post("/api/v1/tenders/import", json=SAMPLE).status_code == 200
    return api
