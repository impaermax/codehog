"""Queries for courses and placement attempts.

All ownership checks are concentrated here: API endpoints cannot accidentally expose
another learner's lesson by accepting an arbitrary numeric id.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Course, Lesson, Task, TestAttempt


class LearningRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def active_course(self, user_id: int) -> Course | None:
        return self.session.scalar(
            select(Course)
            .where(Course.user_id == user_id, Course.is_active.is_(True))
            .order_by(Course.id.desc())
        )

    def lesson_for_user(self, lesson_id: int, user_id: int) -> Lesson | None:
        lesson = self.session.get(Lesson, lesson_id)
        if lesson is None or lesson.module.course.user_id != user_id:
            return None
        return lesson

    def task_for_user(self, task_id: int, user_id: int) -> Task | None:
        task = self.session.get(Task, task_id)
        if task is None or task.lesson.module.course.user_id != user_id:
            return None
        return task

    def latest_user_attempt(self, user_id: int) -> TestAttempt | None:
        return self.session.scalar(
            select(TestAttempt)
            .where(TestAttempt.user_id == user_id)
            .order_by(TestAttempt.id.desc())
        )

    def latest_guest_attempt(self, token: str) -> TestAttempt | None:
        if not token:
            return None
        return self.session.scalar(
            select(TestAttempt)
            .where(TestAttempt.session_token == token)
            .order_by(TestAttempt.id.desc())
        )
