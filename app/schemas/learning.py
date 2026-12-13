"""Course, lesson, task and profile response contracts.

There are intentionally no answer, solution or test-expectation fields in TaskOut:
the browser receives only what is needed to display an unsolved task.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.auth import UserOut


class LessonSummaryOut(BaseModel):
    id: int
    title: str
    is_completed: bool
    is_open: bool


class ModuleOut(BaseModel):
    id: int
    title: str
    description: str
    lessons: list[LessonSummaryOut]


class CourseOut(BaseModel):
    id: int
    title: str
    summary: str
    progress: int
    modules: list[ModuleOut]


class BonusOut(BaseModel):
    amount: int
    comment: str


class WheelSectorOut(BaseModel):
    coins: int
    weight: int


class DashboardOut(BaseModel):
    user: UserOut
    course: CourseOut
    spins: int
    equipped: dict[str, str]
    bonuses: list[BonusOut]
    sectors: list[WheelSectorOut]


class TaskOut(BaseModel):
    id: int
    kind: str
    prompt: str
    starter_code: str
    options: list[str]
    is_completed: bool


class LessonOut(BaseModel):
    id: int
    title: str
    module_title: str
    theory: str
    xp_reward: int
    coin_reward: int
    is_completed: bool
    tasks: list[TaskOut]
    equipped: dict[str, str]


class TaskAnswer(BaseModel):
    answer: str = Field(default="", max_length=2_000)
    code: str = Field(default="", max_length=20_000)


class CallCheckOut(BaseModel):
    call: str
    expected: Any = None
    got: Any = None
    passed: bool
    error: str = ""


class MedalOut(BaseModel):
    icon: str
    title: str
    description: str


class MemeOut(BaseModel):
    url: str
    caption: str


class LessonRewardOut(BaseModel):
    coins: int
    xp: int
    streak: int
    spins: int
    capped: bool
    medals: list[MedalOut]
    meme: MemeOut | None = None


class TaskResultOut(BaseModel):
    correct: bool
    output: str
    error: str
    checks: list[CallCheckOut]
    explanation: str
    hint: str
    lesson_done: LessonRewardOut | None = None


class SkinOut(BaseModel):
    sku: str
    name: str
    description: str = ""
    price: int
    effective_price: int
    asset_key: str
    tier: int
    slot: str
    owned: bool = False
    is_equipped: bool = False


class RegistrationOptionsOut(BaseModel):
    level: str | None = None
    level_label: str | None = None
    starter_skins: list[SkinOut]


class MedalStatusOut(BaseModel):
    icon: str
    title: str
    description: str
    target: int
    current: int
    earned: bool


class ProfileOut(BaseModel):
    user: UserOut
    course: CourseOut | None = None
    equipped: dict[str, str]
    collection: list[SkinOut]
    medals: list[MedalStatusOut]


class ExperienceOut(BaseModel):
    experience: Literal["", "none", "other", "python"] = ""
