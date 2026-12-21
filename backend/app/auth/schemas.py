from datetime import datetime
from typing import Literal

from app.core.schemas import Schema

Role = Literal["admin", "member"]


class Token(Schema):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 - OAuth2 token type, not a secret
    expires_in: int


class UserOut(Schema):
    id: int
    username: str
    role: Role
    is_active: bool
    last_login_at: datetime | None
