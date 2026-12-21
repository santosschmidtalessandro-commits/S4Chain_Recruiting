from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.auth.schemas import Token, UserOut
from app.auth.service import authenticate
from app.core.config import get_settings
from app.core.deps import DB, CurrentUser
from app.core.security import create_access_token

router = APIRouter(prefix="/auth", tags=["Sign-in"])


@router.post("/token")
def sign_in(db: DB, form: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Token:
    """Exchanges user name and password for an access token."""
    user = authenticate(db, form.username, form.password)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong user name or password")
    return Token(access_token=create_access_token(user.id), expires_in=get_settings().token_minutes * 60)


@router.get("/me")
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
