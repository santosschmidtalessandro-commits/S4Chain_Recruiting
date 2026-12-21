import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.auth.models import User
from app.auth.service import create_user
from app.core.security import create_access_token, hash_password, verify_password
from tests.conftest import PASSWORD


def test_health_needs_no_sign_in(anonymous: TestClient) -> None:
    assert anonymous.get("/health").json()["status"] == "ok"


@pytest.mark.parametrize(
    "path", ["/api/v1/tenders", "/api/v1/audit", "/api/v1/freelancers", "/api/v1/candidates", "/api/v1/privacy/due"]
)
def test_data_needs_sign_in(anonymous: TestClient, path: str) -> None:
    assert anonymous.get(path).status_code == 401


def test_sign_in_and_me(api: TestClient) -> None:
    me = api.get("/api/v1/auth/me").json()
    assert me["username"] == "admin.user" and me["role"] == "admin" and me["lastLoginAt"]


@pytest.mark.parametrize("username, password", [("admin.user", "wrong-password-123"), ("nobody", PASSWORD)])
def test_wrong_credentials(api: TestClient, username: str, password: str) -> None:
    response = api.post("/api/v1/auth/token", data={"username": username, "password": password})
    assert response.status_code == 401


def test_invalid_token(anonymous: TestClient) -> None:
    response = anonymous.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-token"})
    assert response.status_code == 401


def test_inactive_user_is_locked_out(api: TestClient, db: Session) -> None:
    db.query(User).update({"is_active": False})
    db.commit()
    assert api.get("/api/v1/auth/me").status_code == 401


def test_token_of_deleted_user(anonymous: TestClient) -> None:
    token = create_access_token(999)
    assert anonymous.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_password_hashing() -> None:
    stored = hash_password(PASSWORD)
    assert stored.startswith("scrypt$") and PASSWORD not in stored
    assert verify_password(PASSWORD, stored)
    assert not verify_password("something-else", stored)
    assert not verify_password(PASSWORD, "broken")


@pytest.mark.parametrize(
    "username, password", [("ok.user", "short"), ("Bad Name!", PASSWORD), ("admin.user", PASSWORD)]
)
def test_create_user_rules(api: TestClient, db: Session, username: str, password: str) -> None:
    with pytest.raises(ValueError):
        create_user(db, username, password)


def test_only_admins_can_purge(member_api: TestClient) -> None:
    assert member_api.get("/api/v1/privacy/due").status_code == 200
    assert member_api.post("/api/v1/privacy/purge").status_code == 403
