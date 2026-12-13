"""Small, dependency-free HTTP security middleware."""

from __future__ import annotations

import time
from collections import defaultdict, deque
from urllib.parse import urlsplit

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.config import settings


class SecurityMiddleware(BaseHTTPMiddleware):
    """Apply browser protections and reject cross-origin state-changing API calls."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            origin = request.headers.get("origin")
            if origin:
                parsed = urlsplit(origin)
                same_origin = (
                    parsed.netloc == request.headers.get("host", "")
                    and parsed.scheme == request.url.scheme
                )
                allowed_frontend = origin.rstrip("/") in settings.cors_origins
                if not same_origin and not allowed_frontend:
                    return JSONResponse(
                        {"detail": "Запрос с другого сайта отклонён"}, status_code=403
                    )
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data: https:; style-src 'self' 'unsafe-inline' "
            "https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; "
            "script-src 'self' https://cdn.jsdelivr.net; connect-src 'self'; "
            "frame-ancestors 'none'; base-uri 'self'; "
            "form-action 'self'"
        )
        if settings.cookie_secure:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Per-process limits for expensive assistant calls and credential endpoints.

    This deliberately small limiter protects a single deployment worker. A multi-instance
    production deployment should move the counters to Redis.
    """

    def __init__(self, app) -> None:
        super().__init__(app)
        self._requests: dict[tuple[str, str], deque[float]] = defaultdict(deque)

    @staticmethod
    def _rule(path: str) -> tuple[str, int, int] | None:
        if "/assistant" in path:
            return "assistant", 12, 60
        if "/auth/login" in path or "/auth/register" in path:
            return "auth", 20, 60
        return None

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        rule = None if settings.environment == "test" else self._rule(request.url.path)
        if rule is not None:
            name, limit, period = rule
            client = request.client.host if request.client else "unknown"
            key = (name, client)
            now = time.monotonic()
            bucket = self._requests[key]
            while bucket and bucket[0] <= now - period:
                bucket.popleft()
            if len(bucket) >= limit:
                return JSONResponse(
                    {"detail": "Слишком много запросов. Попробуй через минуту."},
                    status_code=429,
                    headers={"Retry-After": str(period)},
                )
            bucket.append(now)
        return await call_next(request)
