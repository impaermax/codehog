"""Complete registration transaction: account, placement result, skin and course."""

from sqlalchemy.orm import Session

from app.models import Level, User
from app.repositories.game import GameRepository
from app.repositories.learning import LearningRepository
from app.schemas.auth import RegisterIn
from app.services.auth import Auth
from app.services.course import CourseGenerator
from app.services.economy import Economy
from app.services.prefetch import prefetch_lessons
from app.services.testbank import AdaptiveTest


class RegistrationService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.learning = LearningRepository(session)
        self.game = GameRepository(session)

    def register(self, data: RegisterIn, guest_token: str) -> User:
        user = Auth(self.session).register(
            data.email, data.username, data.password, Level(data.level)
        )
        # Welcome gift: one wheel spin so the wheel is playable on day one
        # (one spin is earned per LESSONS_PER_SPIN rewarded lessons).
        user.lessons_since_wheel = 5
        weak_topics: list[str] = []
        experience = ""
        attempt = self.learning.latest_guest_attempt(guest_token)
        if attempt and attempt.user_id is None:
            attempt.user_id = user.id
            weak_topics = AdaptiveTest.weak_topics(attempt.answers)
            experience = attempt.experience
            self.session.commit()

        starters = self.game.starter_items()
        starter = self.game.item_by_sku(data.skin, active_only=True)
        if starter is None or starter.tier != 1:
            starter = next(iter(starters), None)
        if starter is not None:
            Economy(self.session).buy(user, starter)

        CourseGenerator(self.session).create(user, weak_topics, experience=experience)
        prefetch_lessons(user.id)
        return user
