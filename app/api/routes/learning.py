"""Course, lesson, task and profile endpoints."""

from fastapi import APIRouter

from app.api.deps import GuestToken, Language, RequiredUser, SessionDep
from app.schemas.learning import (
    DashboardOut,
    LessonOut,
    ProfileOut,
    RegistrationOptionsOut,
    TaskAnswer,
    TaskResultOut,
)
from app.services.learning import LearningService
from app.services.lesson import LessonService

router = APIRouter(tags=["learning"])


@router.get("/registration/options", response_model=RegistrationOptionsOut)
def registration_options(
    session: SessionDep, guest: GuestToken, language: Language
) -> RegistrationOptionsOut:
    return LearningService(session).registration_options(guest, language)


@router.get("/course", response_model=DashboardOut)
def dashboard(user: RequiredUser, session: SessionDep, language: Language) -> DashboardOut:
    return LearningService(session).dashboard(user, language)


@router.get("/lessons/{lesson_id}", response_model=LessonOut)
def lesson(
    lesson_id: int, user: RequiredUser, session: SessionDep, language: Language
) -> LessonOut:
    return LearningService(session).lesson(lesson_id, user, language)


@router.post("/tasks/{task_id}/check", response_model=TaskResultOut)
def check_task(
    task_id: int, body: TaskAnswer, user: RequiredUser, session: SessionDep
) -> TaskResultOut:
    return LessonService(session).check(task_id, body, user)


@router.get("/profile", response_model=ProfileOut)
def profile(user: RequiredUser, session: SessionDep, language: Language) -> ProfileOut:
    return LearningService(session).profile(user, language)
