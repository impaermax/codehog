"""Placement-test API contracts."""

from typing import Literal

from pydantic import BaseModel, Field

Experience = Literal["", "none", "other", "python"]


class QuestionAnswer(BaseModel):
    id: str = Field(max_length=16)
    answer: str = Field(default="", max_length=500)


class TestSubmit(BaseModel):
    answers: list[QuestionAnswer] = Field(default_factory=list, max_length=20)
    experience: Experience = ""


class TestQuestionOut(BaseModel):
    id: str
    difficulty: str
    topic: str
    text: str
    code: str = ""
    options: list[str]


class QuestionsOut(BaseModel):
    questions: list[TestQuestionOut]


class TestNextStageOut(BaseModel):
    done: Literal[False] = False
    questions: list[TestQuestionOut]
    progress: int


class AnswerExplanationOut(BaseModel):
    id: str
    correct: bool
    text: str


class TestResultOut(BaseModel):
    done: Literal[True] = True
    from_zero: bool
    level: str
    level_label: str
    correct: int
    total: int
    weak_topics: list[str]
    explanations: list[AnswerExplanationOut]
