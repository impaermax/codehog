"""Shared FastAPI dependencies: database session and authenticated principals."""

from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import User
from app.services.auth import COOKIE, Auth
from app.services.i18n import pick_language, translate

SessionDep = Annotated[Session, Depends(get_session)]
GUEST_COOKIE = "codehog_guest"
LANG_COOKIE = "lang"


def current_user(request: Request, session: SessionDep) -> User | None:
    user_id = Auth.read_session(request.cookies.get(COOKIE))
    return session.get(User, user_id) if user_id is not None else None


CurrentUser = Annotated[User | None, Depends(current_user)]


def require_user(request: Request, user: CurrentUser) -> User:
    if user is None:
        language = pick_language(request.cookies.get(LANG_COOKIE))
        raise HTTPException(status_code=401, detail=translate(language, "error.auth_required"))
    return user


RequiredUser = Annotated[User, Depends(require_user)]


def require_admin(request: Request, user: RequiredUser) -> User:
    if not user.is_admin:
        language = pick_language(request.cookies.get(LANG_COOKIE))
        raise HTTPException(status_code=403, detail=translate(language, "error.admin_required"))
    return user


AdminUser = Annotated[User, Depends(require_admin)]


def guest_token(request: Request) -> str:
    return request.cookies.get(GUEST_COOKIE, "")


GuestToken = Annotated[str, Depends(guest_token)]


def request_language(request: Request) -> str:
    return pick_language(request.cookies.get(LANG_COOKIE))


Language = Annotated[str, Depends(request_language)]
