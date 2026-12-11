"""Contextual hedgehog-tutor endpoint."""

from fastapi import APIRouter

from app.api.deps import RequiredUser, SessionDep
from app.repositories.learning import LearningRepository
from app.schemas.assistant import AssistantOut, AssistantRequest
from app.services.assistant import HedgehogAssistant
from app.services.exceptions import ResourceNotFoundError

router = APIRouter(prefix="/tasks", tags=["assistant"])


@router.post("/{task_id}/assistant", response_model=AssistantOut)
def ask_assistant(
    task_id: int,
    body: AssistantRequest,
    user: RequiredUser,
    session: SessionDep,
) -> AssistantOut:
    task = LearningRepository(session).task_for_user(task_id, user.id)
    if task is None:
        raise ResourceNotFoundError("error.task_not_found")
    return HedgehogAssistant().help(task, body.question, body.code, body.hint_step)
