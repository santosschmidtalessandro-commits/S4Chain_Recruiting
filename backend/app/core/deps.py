"""Request dependencies: database session, signed-in user, paging."""

from typing import Annotated

from fastapi import Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.auth.models import User
from app.core.database import get_db
from app.core.security import read_access_token

DB = Annotated[Session, Depends(get_db)]

_bearer = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


def get_current_user(db: DB, token: Annotated[str, Depends(_bearer)]) -> User:
    user_id = read_access_token(token)
    user = db.get(User, user_id) if user_id is not None else None
    if user is None or not user.is_active:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Not signed in or session expired", headers={"WWW-Authenticate": "Bearer"}
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Administrator rights required")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


class Paging:
    def __init__(
        self,
        limit: Annotated[int, Query(ge=1, le=200)] = 50,
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> None:
        self.limit = limit
        self.offset = offset


PageParams = Annotated[Paging, Depends()]
