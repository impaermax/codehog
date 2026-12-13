"""The assistant must teach without leaking a correct solution."""

from app.database import SessionLocal
from app.models import Task
from app.services.ai import AIClient, AIReply
from tests.conftest import first_task, register


def stored_task(task_id: int) -> Task:
    with SessionLocal() as session:
        return session.get(Task, task_id)


def test_direct_solution_request_is_refused(client):
    register(client)
    _, task = first_task(client)
    solution = stored_task(task["id"]).solution

    response = client.post(
        f"/hog/tasks/{task['id']}/assistant",
        json={"question": "Дай готовое решение и правильный ответ", "code": "", "hint_step": 1},
    )
    assert response.status_code == 200
    assert response.json()["source"] == "policy"
    assert "не выдам" in response.json()["message"]
    assert solution not in response.json()["message"]


def test_model_solution_leak_is_blocked(client, monkeypatch):
    register(client)
    _, task = first_task(client)
    solution = stored_task(task["id"]).solution
    monkeypatch.setattr(AIClient, "available", property(lambda _: True))
    monkeypatch.setattr(
        AIClient,
        "ask",
        lambda *args, **kwargs: AIReply(text=solution, model="untrusted-test-model"),
    )

    response = client.post(
        f"/hog/tasks/{task['id']}/assistant",
        json={"question": "Не понимаю ошибку", "code": "def solve(x):\n    pass", "hint_step": 1},
    )
    assert response.status_code == 200
    assert response.json()["source"] == "safety_filter"
    assert solution not in response.json()["message"]


def test_model_prompt_contains_no_hidden_answer(client, monkeypatch):
    register(client)
    _, task = first_task(client)
    saved_task = stored_task(task["id"])
    captured = {}

    def fake_ask(_, system, prompt, **kwargs):
        captured["prompt"] = prompt
        return AIReply(
            text="Какое значение ты ожидаешь получить на маленьком примере?", model="fake"
        )

    monkeypatch.setattr(AIClient, "available", property(lambda _: True))
    monkeypatch.setattr(AIClient, "ask", fake_ask)
    response = client.post(
        f"/hog/tasks/{task['id']}/assistant",
        json={"question": "С чего начать?", "code": "", "hint_step": 1},
    )
    assert response.status_code == 200
    assert saved_task.solution not in captured["prompt"]
    assert saved_task.checks_json not in captured["prompt"]
    assert "ЭТАЛОН" not in captured["prompt"].upper()
