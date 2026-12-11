"""Localized placement-test content, kept separate from adaptive-test logic."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.services.i18n import DEFAULT_LANGUAGE, LANGUAGES, pick_language

LOCALE_DIR = Path(__file__).resolve().parent.parent / "locales"


@lru_cache(maxsize=1)
def _translations() -> dict[str, dict[str, dict[str, Any]]]:
    return {
        code: json.loads((LOCALE_DIR / f"placement_{code}.json").read_text(encoding="utf-8"))
        for code in LANGUAGES
        if code != DEFAULT_LANGUAGE
    }


def question_content(question: Any, language: str) -> dict[str, Any]:
    """Return display and grading strings without exposing hidden data."""
    language = pick_language(language)
    if language == DEFAULT_LANGUAGE:
        return {
            "topic": question.topic,
            "text": question.text,
            "options": question.options,
            "answer": question.answer,
            "explanation": question.explanation,
        }
    return _translations()[language][question.id]


@lru_cache(maxsize=6)
def _topic_map(language: str) -> dict[str, str]:
    from app.services.testbank import BANK

    return {question.topic: question_content(question, language)["topic"] for question in BANK}


def topic_label(topic: str, language: str) -> str:
    """Translate a canonical weak-topic name used in a saved attempt."""
    if pick_language(language) == DEFAULT_LANGUAGE:
        return topic
    return _topic_map(language).get(topic, topic)
