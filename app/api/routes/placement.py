"""Adaptive placement-test endpoints."""

import secrets

from fastapi import APIRouter, Request, Response

from app.api.deps import GUEST_COOKIE, GuestToken, Language, SessionDep
from app.config import settings
from app.schemas.placement import (
    QuestionsOut,
    TestNextStageOut,
    TestResultOut,
    TestSubmit,
)
from app.services.placement import PlacementService

router = APIRouter(prefix="/test", tags=["placement"])


@router.get("/questions", response_model=QuestionsOut)
def questions(
    request: Request,
    response: Response,
    session: SessionDep,
    lang: Language,
) -> QuestionsOut:
    if not request.cookies.get(GUEST_COOKIE):
        response.set_cookie(
            GUEST_COOKIE,
            secrets.token_urlsafe(24),
            max_age=settings.guest_max_age_seconds,
            httponly=True,
            secure=settings.cookie_secure,
            samesite=settings.cookie_samesite,
            path=settings.base_path or "/",
        )
    return PlacementService(session, lang).first_questions()


@router.post("/submit", response_model=TestNextStageOut | TestResultOut)
def submit(
    body: TestSubmit,
    request: Request,
    session: SessionDep,
    guest: GuestToken,
    lang: Language,
) -> TestNextStageOut | TestResultOut:
    client_host = request.client.host if request.client else "unknown"
    return PlacementService(session, lang).submit(body, guest or client_host)
