"""Learner-facing course, registration-option and profile use cases."""

from sqlalchemy.orm import Session

from app.models import User
from app.repositories.game import GameRepository
from app.repositories.learning import LearningRepository
from app.schemas.learning import (
    BonusOut,
    DashboardOut,
    LessonOut,
    MedalStatusOut,
    ProfileOut,
    RegistrationOptionsOut,
    TaskOut,
    WheelSectorOut,
)
from app.services.admin import AdminService
from app.services.awards import MedalService
from app.services.course import CourseGenerator
from app.services.economy import SECTORS, Economy
from app.services.exceptions import ResourceLockedError, ResourceNotFoundError
from app.services.prefetch import prefetch_lessons
from app.services.presenters import course_out, equipped_assets, skin_out, user_out
from app.services.testbank import AdaptiveTest


class LearningService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.learning = LearningRepository(session)
        self.game = GameRepository(session)
        self.economy = Economy(session)

    def registration_options(self, guest_token: str) -> RegistrationOptionsOut:
        attempt = self.learning.latest_guest_attempt(guest_token)
        level = attempt.determined_level if attempt else None
        starters = self.game.starter_items()
        return RegistrationOptionsOut(
            level=level.value if level else None,
            level_label=level.label if level else None,
            starter_skins=[skin_out(item, self.economy, User(coins=0), None) for item in starters],
        )

    def dashboard(self, user: User) -> DashboardOut:
        bonuses = AdminService(self.session).grant_pending(user)
        self.economy.check_streak(user)
        course = self.learning.active_course(user.id) or CourseGenerator(self.session).create(user)
        return DashboardOut(
            user=user_out(user),
            course=course_out(course),
            spins=self.economy.available_spins(user),
            equipped=equipped_assets(user),
            bonuses=[BonusOut(amount=item.amount, comment=item.comment) for item in bonuses],
            sectors=[WheelSectorOut(coins=coins, weight=weight) for coins, weight in SECTORS],
        )

    def lesson(self, lesson_id: int, user: User) -> LessonOut:
        lesson = self.learning.lesson_for_user(lesson_id, user.id)
        if lesson is None:
            raise ResourceNotFoundError("error.lesson_not_found")
        if lesson.id not in lesson.module.course.open_lessons:
            raise ResourceLockedError("error.lesson_locked")
        attempt = self.learning.latest_user_attempt(user.id)
        weak_topics = AdaptiveTest.weak_topics(attempt.answers) if attempt else []
        CourseGenerator(self.session).fill_lesson(lesson, user, weak_topics)
        prefetch_lessons(user.id)
        return LessonOut(
            id=lesson.id,
            title=lesson.title,
            module_title=lesson.module.title,
            theory=lesson.theory,
            xp_reward=lesson.xp_reward,
            coin_reward=lesson.coin_reward,
            is_completed=lesson.is_completed,
            tasks=[
                TaskOut(
                    id=task.id,
                    kind=task.kind.value,
                    prompt=task.prompt,
                    starter_code=task.starter_code,
                    options=task.options,
                    is_completed=task.is_completed,
                )
                for task in lesson.tasks
            ],
            equipped=equipped_assets(user),
        )

    def profile(self, user: User) -> ProfileOut:
        medals = MedalService(self.session)
        medals.check(user)
        course = self.learning.active_course(user.id)
        collection = sorted(
            (owned for owned in user.items if owned.item.tier),
            key=lambda owned: owned.item.sort_order,
        )
        return ProfileOut(
            user=user_out(user),
            course=course_out(course) if course else None,
            equipped=equipped_assets(user),
            collection=[skin_out(owned.item, self.economy, user, owned) for owned in collection],
            medals=[
                MedalStatusOut(
                    icon=medal.icon,
                    title=medal.title,
                    description=medal.description,
                    target=medal.target_value,
                    current=current,
                    earned=earned,
                )
                for medal, earned, current in medals.all_with_status(user)
            ],
        )
