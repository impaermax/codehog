"""Presentation-time localization for canonical Russian learning content.

The database keeps one canonical version, so grading and course dependencies stay
stable. Locale maps translate only public DTO fields and quiz answers; hidden code,
reference solutions and checks are never changed.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.services.i18n import DEFAULT_LANGUAGE, LANGUAGES, pick_language

LOCALE_DIR = Path(__file__).resolve().parent.parent / "locales"


@lru_cache(maxsize=1)
def _content_maps() -> dict[str, dict[str, str]]:
    return {
        code: json.loads((LOCALE_DIR / f"content_{code}.json").read_text(encoding="utf-8"))
        for code in LANGUAGES
        if code != DEFAULT_LANGUAGE
    }


def content_text(text: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Translate a canonical learner-facing string when a vetted locale entry exists."""
    language = pick_language(language)
    if not text or language == DEFAULT_LANGUAGE:
        return text
    return _content_maps()[language].get(text, text)


def content_list(values: list[str], language: str = DEFAULT_LANGUAGE) -> list[str]:
    return [content_text(value, language) for value in values]
