"""Lab 10: SQLite-backed account authentication and login history."""

from .auth import AuthService
from .errors import AuthenticationError, UserAlreadyExistsError

__all__ = ["AuthService", "AuthenticationError", "UserAlreadyExistsError"]
