"""Authentication, account and interface bootstrap contracts."""

from pydantic import BaseModel, Field

from app.models import Level


class RegisterIn(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    username: str = Field(min_length=2, max_length=64)
    password: str = Field(min_length=8, max_length=128)
    level: Level = Level.BEGINNER
    skin: str = Field(default="hog-1-1", max_length=64)


class LoginIn(BaseModel):
    identifier: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    id: int
    username: str
    level: str
    level_label: str
    xp: int
    coins: int
    balance_display: str
    streak_current: int
    streak_best: int
    rank: int
    is_admin: bool


class BootstrapOut(BaseModel):
    base_path: str
    language: str
    languages: dict[str, str]
    translations: dict[str, str]
    contact_email: str
    user: UserOut | None = None


class LanguageIn(BaseModel):
    code: str = Field(min_length=2, max_length=2)
