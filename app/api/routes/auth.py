"""Authentication and registration JSON endpoints."""

from fastapi import APIRouter, Response, status

from app.api.deps import CurrentUser, GuestToken, Language, SessionDep
from app.config import settings
from app.schemas.auth import LoginIn, RegisterIn, UserOut
from app.schemas.common import StatusOut
from app.services.auth import COOKIE, Auth
from app.services.presenters import user_out
from app.services.registration import RegistrationService

router = APIRouter(prefix="/auth", tags=["auth"])


def set_session_cookie(response: Response, user_id: int) -> None:
    response.set_cookie(
        COOKIE,
        Auth.sign(user_id),
        max_age=settings.session_max_age_seconds,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path=settings.base_path or "/",
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(
    body: RegisterIn,
    response: Response,
    session: SessionDep,
    guest: GuestToken,
    language: Language,
) -> UserOut:
    user = RegistrationService(session).register(body, guest)
    set_session_cookie(response, user.id)
    return user_out(user, language)


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, response: Response, session: SessionDep, language: Language) -> UserOut:
    user = Auth(session).login(body.identifier, body.password)
    set_session_cookie(response, user.id)
    return user_out(user, language)


@router.post("/logout", response_model=StatusOut)
def logout(response: Response) -> StatusOut:
    response.delete_cookie(
        COOKIE,
        path=settings.base_path or "/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
    )
    return StatusOut()


@router.get("/me", response_model=UserOut | None)
def me(user: CurrentUser, language: Language) -> UserOut | None:
    return user_out(user, language) if user else None
