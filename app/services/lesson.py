"""Task submission and lesson-completion use case."""

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Submission, TaskKind, User
from app.repositories.learning import LearningRepository
from app.schemas.learning import (
    CallCheckOut,
    LessonRewardOut,
    MedalOut,
    MemeOut,
    TaskAnswer,
    TaskResultOut,
)
from app.services.awards import MedalService, random_meme
from app.services.economy import Economy
from app.services.exceptions import ResourceNotFoundError
from app.services.sandbox import Sandbox


def _public_url(path: str) -> str:
    if path.startswith(("http://", "https://")) or not path.startswith("/"):
        return path
    return f"{settings.base_path}{path}"


class LessonService:
    def __init__(self, session: Session, sandbox: Sandbox | None = None) -> None:
        self.session = session
        self.learning = LearningRepository(session)
        self.sandbox = sandbox or Sandbox()

    def check(self, task_id: int, body: TaskAnswer, user: User) -> TaskResultOut:
        task = self.learning.task_for_user(task_id, user.id)
        if task is None:
            raise ResourceNotFoundError("error.task_not_found")

        is_correct, output, error, details = False, "", "", []
        if task.kind == TaskKind.CODE:
            result = self.sandbox.run(body.code, task.checks)
            is_correct, output, error = result.passed, result.stdout, result.error
            details = [
                CallCheckOut(
                    call=check.call,
                    expected=check.expected,
                    got=check.got,
                    passed=check.passed,
                    error=check.error,
                )
                for check in result.checks
            ]
            submission = Submission(
                user_id=user.id,
                task_id=task.id,
                code=body.code,
                passed=is_correct,
                output=output[:2000],
                error=error[:2000],
                duration_ms=result.duration_ms,
            )
        else:
            expected = "".join((task.answer or "").split())
            is_correct = "".join(body.answer.split()) == expected
            submission = Submission(
                user_id=user.id, task_id=task.id, code=body.answer, passed=is_correct
            )
        self.session.add(submission)

        if is_correct:
            task.is_completed = True
        lesson = task.lesson
        lesson_result = None
        all_tasks_done = all(item.is_completed for item in lesson.tasks)
        if is_correct and all_tasks_done and not lesson.is_completed:
            lesson.is_completed = True
            self.session.flush()
            outcome = Economy(self.session).complete_lesson(user, lesson.xp_reward)
            medals = MedalService(self.session).check(user)
            meme = random_meme(self.session)
            lesson_result = LessonRewardOut(
                coins=outcome.total_coins,
                xp=outcome.xp,
                streak=outcome.streak,
                spins=outcome.spins_available,
                capped=outcome.reward_capped,
                medals=[
                    MedalOut(icon=medal.icon, title=medal.title, description=medal.description)
                    for medal in medals
                ],
                meme=MemeOut(url=_public_url(meme.image_url), caption=meme.caption)
                if meme
                else None,
            )
        self.session.commit()
        return TaskResultOut(
            correct=is_correct,
            output=output,
            error=error,
            checks=details,
            explanation=task.solution if is_correct else "",
            hint="",
            lesson_done=lesson_result,
        )
