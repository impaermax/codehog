"""Administrator API contracts."""

from pydantic import BaseModel, Field


class BonusIn(BaseModel):
    amount: int = Field(ge=1, le=100_000)
    comment: str = Field(default="", max_length=255)


class AdminUserRowOut(BaseModel):
    id: int
    username: str
    email: str
    level: str
    stage: str
    lessons_done: int
    total_lessons: int
    coins: int
    streak: int
    skins: int
    last_active: str


class AnalyticsOut(BaseModel):
    total_users: int
    active_today: int
    active_week: int
    tests_taken: int
    registered_after_test: int
    started_course: int
    finished_first_lesson: int
    code_attempts: int
    success_rate: float
    coins_issued: int
    coins_spent: int
    spins: int
    by_level: dict[str, int]
    users: list[AdminUserRowOut]
    registration_rate: float
    first_lesson_rate: float
