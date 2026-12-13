"""Isolated test application and API helpers."""

import os
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ["APP_ENV"] = "test"
os.environ["BASE_PATH"] = ""
os.environ["DATABASE_URL"] = "sqlite:///./data/test-codehog.db"
os.environ["EXPLABS_API_KEY"] = ""
os.environ["SECRET_KEY"] = "test-secret-key-with-more-than-32-characters"

from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402

TEST_DB = Path("data/test-codehog.db")


@pytest.fixture(scope="session")
def client():
    TEST_DB.unlink(missing_ok=True)
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()
    TEST_DB.unlink(missing_ok=True)


@pytest.fixture(autouse=True)
def disable_background_prefetch(monkeypatch):
    monkeypatch.setattr("app.services.registration.prefetch_lessons", lambda _: None)
    monkeypatch.setattr("app.services.learning.prefetch_lessons", lambda _: None)


def register(client: TestClient) -> dict:
    suffix = uuid.uuid4().hex[:10]
    response = client.post(
        "/hog/auth/register",
        json={
            "email": f"learner-{suffix}@example.com",
            "username": f"hog-{suffix}",
            "password": "safe-password-123",
            "level": "beginner",
            "skin": "hog-1-1",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def first_task(client: TestClient) -> tuple[dict, dict]:
    course = client.get("/hog/course")
    assert course.status_code == 200, course.text
    lesson_id = course.json()["course"]["modules"][0]["lessons"][0]["id"]
    lesson = client.get(f"/hog/lessons/{lesson_id}")
    assert lesson.status_code == 200, lesson.text
    return lesson.json(), lesson.json()["tasks"][-1]
