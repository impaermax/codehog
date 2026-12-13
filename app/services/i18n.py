"""Interface translations loaded from versioned JSON locale files.

Every supported language contains the same complete key set. The UI never silently
falls back to Russian when English or Chechen is selected.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

DEFAULT_LANGUAGE = "ru"
LOCALE_DIR = Path(__file__).resolve().parent.parent / "locales"

LANGUAGES = {
    "ru": "РУС",
    "en": "ENG",
    "ce": "НОХЧ",
}


@lru_cache(maxsize=1)
def _load_locales() -> dict[str, dict[str, str]]:
    locales = {
        code: json.loads((LOCALE_DIR / f"{code}.json").read_text(encoding="utf-8"))
        for code in LANGUAGES
    }
    key_sets = {code: set(strings) for code, strings in locales.items()}
    reference = key_sets[DEFAULT_LANGUAGE]
    incomplete = {
        code: sorted(reference ^ keys) for code, keys in key_sets.items() if keys != reference
    }
    if incomplete:
        raise RuntimeError(f"Inconsistent locale keys: {incomplete}")
    return locales


def get_translations(lang: str) -> dict[str, str]:
    """Return the complete dictionary for a supported language."""
    return dict(_load_locales()[pick_language(lang)])


def translate(lang: str, key: str, **params: Any) -> str:
    """Translate one server-side message and interpolate its named parameters."""
    text = get_translations(lang)[key]
    return text.format(**params) if params else text


def level_label(lang: str, level: str) -> str:
    return translate(lang, f"level.{level}")


def pick_language(value: str | None) -> str:
    """Return a supported language code or the default one."""
    return value if value in LANGUAGES else DEFAULT_LANGUAGE
