"""Password authentication and expiring signed session cookies."""

from __future__ import annotations

import re

import bcrypt
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import BonusGrant, Level, User, utc_now
from app.repositories.user import UserRepository
from app.services.exceptions import LocalizedError

COOKIE = "codehog_session"
_signer = URLSafeTimedSerializer(settings.secret_key, salt="codehog-auth-v2")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")


class AuthError(LocalizedError):
    """A validation or authentication error safe to show to the user."""


class Auth:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.users = UserRepository(session)

    @staticmethod
    def hash_password(password: str) -> str:
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        try:
            return bcrypt.checkpw(password.encode(), password_hash.encode())
        except (ValueError, TypeError):
            return False

    def register(self, email: str, username: str, password: str, level: Level) -> User:
        email = email.strip().lower()
        username = username.strip()
        if not EMAIL_RE.fullmatch(email):
            raise AuthError("error.email")
        if not 2 <= len(username) <= 64:
            raise AuthError("error.username")
        if not 8 <= len(password) <= 128 or len(password.encode()) > 72:
            raise AuthError("error.password")
        if self.users.by_email(email):
            raise AuthError("error.email_exists")
        if self.users.by_username(username):
            raise AuthError("error.username_exists")

        last_bonus = self.session.scalar(select(func.max(BonusGrant.id))) or 0
        user = User(
            email=email,
            username=username,
            password_hash=self.hash_password(password),
            level=level,
            last_bonus_id=last_bonus,
        )
        self.users.add(user)
        self.session.commit()
        return user

    def login(self, identifier: str, password: str) -> User:
        value = identifier.strip()
        user = self.users.by_email(value.lower()) or self.users.by_username(value)
        if user is None or not self.verify_password(password, user.password_hash):
            raise AuthError("error.invalid_login")
        user.last_login_at = utc_now()
        self.session.commit()
        return user

    @staticmethod
    def sign(user_id: int) -> str:
        return _signer.dumps({"uid": user_id})

    @staticmethod
    def read_session(cookie: str | None) -> int | None:
        if not cookie:
            return None
        try:
            data = _signer.loads(cookie, max_age=settings.session_max_age_seconds)
        except (BadSignature, SignatureExpired, TypeError):
            return None
        user_id = data.get("uid")
        return user_id if isinstance(user_id, int) and user_id > 0 else None
