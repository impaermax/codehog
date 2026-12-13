"""Hedgehog assistant API contracts."""

from pydantic import BaseModel, Field


class AssistantRequest(BaseModel):
    question: str = Field(default="", max_length=1_000)
    code: str = Field(default="", max_length=20_000)
    hint_step: int = Field(default=1, ge=1, le=3)


class AssistantOut(BaseModel):
    message: str
    source: str
    hint_step: int
    can_request_more: bool
