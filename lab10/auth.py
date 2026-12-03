"""Account registration and password authentication for Lab 10."""

import re

from werkzeug.security import check_password_hash, generate_password_hash

from lab10.database import AuthRepository
from lab10.errors import AuthenticationError, UserAlreadyExistsError


class AuthService:
    """Coordinate password checks, account persistence, and audit history."""

    def __init__(self, database_path=":memory:", repository=None):
        self.repository = repository or AuthRepository(database_path)

    def register(self, username, email, password):
        username = username.strip() if isinstance(username, str) else ""
        email = email.strip().lower() if isinstance(email, str) else ""
        if not re.fullmatch(r"[\w-]{3,32}", username, flags=re.UNICODE):
            raise AuthenticationError(
                "Хэрэглэгчийн нэр 3-32 тэмдэгт, үсэг, тоо, '_' эсвэл '-' байна"
            )
        if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            raise AuthenticationError("Имэйл хаягаа зөв оруулна уу")
        if not isinstance(password, str) or len(password) < 8:
            raise AuthenticationError("Нууц үг дор хаяж 8 тэмдэгт байна")
        if self.repository.find_user(username):
            raise UserAlreadyExistsError("Энэ хэрэглэгчийн нэр бүртгэлтэй байна")
        if self.repository.find_user_by_email(email):
            raise UserAlreadyExistsError("Энэ имэйл хаяг бүртгэлтэй байна")

        password_hash = generate_password_hash(password, method="scrypt")
        return self.repository.create_user(username, email, password_hash)

    def login(self, username, password):
        username = username.strip() if isinstance(username, str) else ""
        user = self.repository.find_user(username) if username else None
        succeeded = bool(
            user
            and isinstance(password, str)
            and check_password_hash(user["password_hash"], password)
        )
        self.repository.record_login_attempt(
            username, user["id"] if user else None, succeeded
        )
        if not succeeded:
            return None
        return {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "created_at": user["created_at"],
        }

    def login_history(self, username, limit=20):
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("limit must be a positive integer")
        return self.repository.list_login_attempts(username, limit)

    def close(self):
        self.repository.close()
