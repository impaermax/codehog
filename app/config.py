"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read_env(path: Path) -> None:
    """Load a local .env file without overriding real environment variables."""
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_read_env(ROOT / ".env")


def _base_path() -> str:
    raw = os.getenv("BASE_PATH", "").strip("/")
    return f"/{raw}" if raw else ""


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _cors_origins() -> tuple[str, ...]:
    """Exact frontend origins allowed to call the API cross-origin."""
    raw = os.getenv("CORS_ORIGINS", "http://127.0.0.1:7100,http://localhost:7100")
    return tuple(origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip())


@dataclass(frozen=True)
class Settings:
    """Typed application settings. Secrets never appear in API responses or logs."""

    api_key: str = field(default_factory=lambda: os.getenv("EXPLABS_API_KEY", ""))
    base_url: str = field(
        default_factory=lambda: os.getenv("EXPLABS_BASE_URL", "https://api.experientiallabs.ai/v1")
    )
    course_model: str = field(
        default_factory=lambda: os.getenv("COURSE_MODEL", "deepseek-v4-flash")
    )
    fallback_model: str = field(
        default_factory=lambda: os.getenv("COURSE_MODEL_FALLBACK", "gpt-5.4-mini")
    )
    admin_password: str = field(
        default_factory=lambda: os.getenv("ADMIN_PASSWORD", "codehog-admin")
    )
    secret_key: str = field(
        default_factory=lambda: os.getenv("SECRET_KEY", "dev-secret-change-me")
    )
    contact_email: str = field(default_factory=lambda: os.getenv("CONTACT_EMAIL", ""))
    base_path: str = field(default_factory=_base_path)
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL", f"sqlite:///{ROOT / 'data' / 'codehog.db'}"
        )
    )
    environment: str = field(default_factory=lambda: os.getenv("APP_ENV", "development").lower())
    cookie_secure: bool = field(
        default_factory=lambda: _as_bool(
            os.getenv("COOKIE_SECURE"), os.getenv("APP_ENV", "development").lower() == "production"
        )
    )
    cookie_samesite: str = field(
        default_factory=lambda: os.getenv("COOKIE_SAMESITE", "lax").strip().lower()
    )
    cors_origins: tuple[str, ...] = field(default_factory=_cors_origins)
    session_max_age_seconds: int = 60 * 60 * 24 * 30
    guest_max_age_seconds: int = 60 * 60 * 24
    code_timeout_sec: float = 5.0
    code_memory_mb: int = 128
    code_output_limit: int = 10_000

    @property
    def ai_enabled(self) -> bool:
        return bool(self.api_key)

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    def validate(self) -> None:
        """Fail fast instead of deploying with unsafe credentials or browser settings."""
        if self.cookie_samesite not in {"lax", "strict", "none"}:
            raise RuntimeError("COOKIE_SAMESITE must be lax, strict or none")
        if self.cookie_samesite == "none" and not self.cookie_secure:
            raise RuntimeError("COOKIE_SAMESITE=none requires COOKIE_SECURE=true")
        if "*" in self.cors_origins:
            raise RuntimeError("CORS_ORIGINS cannot contain * when credentials are enabled")
        if not self.is_production:
            return
        problems = []
        if self.secret_key in {"dev-secret-change-me", "change-me-in-production"}:
            problems.append("SECRET_KEY")
        if self.admin_password in {"codehog-admin", "change-me"}:
            problems.append("ADMIN_PASSWORD")
        if len(self.secret_key) < 32:
            problems.append("SECRET_KEY (minimum 32 characters)")
        if len(self.admin_password) < 12:
            problems.append("ADMIN_PASSWORD (minimum 12 characters)")
        if problems:
            raise RuntimeError("Unsafe production settings: " + ", ".join(problems))


settings = Settings()
