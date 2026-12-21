import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import User
from app.core.database import utcnow
from app.core.security import hash_password, verify_password

MIN_PASSWORD_LENGTH = 12
_USERNAME = re.compile(r"^[a-z0-9._-]{3,80}$")
# Checked when the user does not exist, so a wrong user name takes as long as a wrong password.
_DUMMY_HASH = hash_password("timing-equaliser-not-a-real-password")


def authenticate(db: Session, username: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.username == username.strip().lower()))
    if user is None:
        verify_password(password, _DUMMY_HASH)
        return None
    if not user.is_active or not verify_password(password, user.password_hash):
        return None
    user.last_login_at = utcnow()
    db.commit()
    return user


USERNAME_RULE = "3 to 80 lower-case letters, digits, dots, dashes or underscores, no spaces"


def check_new_username(db: Session, username: str) -> str:
    """Returns the normalised user name, or raises ValueError if it is invalid or taken."""
    username = username.strip().lower()
    if not _USERNAME.match(username):
        raise ValueError(f"User names use {USERNAME_RULE}.")
    if db.scalar(select(User).where(User.username == username)):
        raise ValueError(f"User {username} already exists.")
    return username


def check_password(password: str) -> None:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Passwords need at least {MIN_PASSWORD_LENGTH} characters.")


def create_user(db: Session, username: str, password: str, role: str = "admin") -> User:
    username = check_new_username(db, username)
    check_password(password)
    if role not in {"admin", "member"}:
        raise ValueError("Role must be admin or member.")
    user = User(username=username, password_hash=hash_password(password), role=role)
    db.add(user)
    db.commit()
    return user


def set_password(db: Session, username: str, password: str) -> None:
    check_password(password)
    user = db.scalar(select(User).where(User.username == username.strip().lower()))
    if user is None:
        raise ValueError(f"User {username} does not exist.")
    user.password_hash = hash_password(password)
    db.commit()
