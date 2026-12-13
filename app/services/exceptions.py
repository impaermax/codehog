"""Application-service exceptions translated to HTTP by the API layer."""

from typing import Any


class LocalizedError(Exception):
    """A safe user-facing error identified by a locale key, not a fixed language."""

    def __init__(self, key: str, **params: Any) -> None:
        super().__init__(key)
        self.key = key
        self.params = params


class ResourceNotFoundError(LocalizedError):
    """The resource does not exist or is not owned by the current user."""


class ResourceLockedError(LocalizedError):
    """The resource exists but its prerequisite is not completed."""
