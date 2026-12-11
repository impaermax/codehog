"""Smoke, authentication and API-boundary tests."""

from tests.conftest import first_task, register


def test_health_json_only_boundary_security_headers_and_cors(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"

    service_info = client.get("/")
    assert service_info.status_code == 200
    assert service_info.json()["service"] == "CodeHogwarts API"
    assert client.get("/static/js/app.js").status_code == 404

    schema = client.get("/hog/openapi.json")
    assert schema.status_code == 200
    assert "/hog/tasks/{task_id}/assistant" in schema.json()["paths"]

    preflight = client.options(
        "/hog/auth/login",
        headers={
            "Origin": "http://127.0.0.1:7100",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == "http://127.0.0.1:7100"
    assert preflight.headers["access-control-allow-credentials"] == "true"

    rejected = client.post("/hog/auth/logout", headers={"Origin": "https://evil.example"})
    assert rejected.status_code == 403


def test_registration_validation_login_and_logout(client):
    weak = client.post(
        "/hog/auth/register",
        json={
            "email": "weak@example.com",
            "username": "weak-hog",
            "password": "short",
            "level": "beginner",
            "skin": "hog-1-1",
        },
    )
    assert weak.status_code == 422

    user = register(client)
    assert user["username"]
    cookie = client.cookies.get("codehog_session")
    assert cookie
    assert client.get("/hog/course").status_code == 200

    assert client.post("/hog/auth/logout").status_code == 200
    assert client.get("/hog/course").status_code == 401
    logged_in = client.post(
        "/hog/auth/login",
        json={"identifier": user["username"], "password": "safe-password-123"},
    )
    assert logged_in.status_code == 200


def test_lesson_does_not_expose_answers_and_checks_ownership(client):
    register(client)
    lesson, _ = first_task(client)
    assert lesson["tasks"]
    for task in lesson["tasks"]:
        assert "answer" not in task
        assert "solution" not in task
        assert "checks" not in task

    client.post("/hog/auth/logout")
    register(client)
    other_users_lesson = client.get(f"/hog/lessons/{lesson['id']}")
    assert other_users_lesson.status_code == 404


def test_placement_can_start_from_zero(client):
    questions = client.get("/hog/test/questions")
    assert questions.status_code == 200
    assert len(questions.json()["questions"]) == 3
    assert client.cookies.get("codehog_guest")

    result = client.post("/hog/test/submit", json={"answers": [], "experience": "none"})
    assert result.status_code == 200
    assert result.json()["from_zero"] is True
    assert result.json()["level"] == "beginner"
    options = client.get("/hog/registration/options")
    assert options.json()["level"] == "beginner"
