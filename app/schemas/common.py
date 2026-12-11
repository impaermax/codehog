"""Shared API schemas."""

from pydantic import BaseModel


class ErrorOut(BaseModel):
    detail: str


class StatusOut(BaseModel):
    ok: bool = True


class HealthOut(BaseModel):
    status: str
    version: str
    ai: bool
