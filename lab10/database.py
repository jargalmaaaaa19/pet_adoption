"""SQLite persistence for Lab 10 accounts and authentication attempts."""

from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from lab10.errors import UserAlreadyExistsError


def utc_timestamp():
    """Return a sortable UTC timestamp suitable for SQLite text storage."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace(
        "+00:00", "Z"
    )


class AuthRepository:
    """Persist users and login attempts in a local SQLite database."""

    def __init__(self, database_path=":memory:"):
        self.database_path = str(database_path)
        if self.database_path != ":memory:":
            Path(self.database_path).expanduser().resolve().parent.mkdir(
                parents=True, exist_ok=True
            )
        self._connection = sqlite3.connect(self.database_path)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._initialize()

    def _initialize(self):
        with self._connection:
            self._connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS login_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    username TEXT NOT NULL,
                    succeeded INTEGER NOT NULL CHECK (succeeded IN (0, 1)),
                    attempted_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_login_attempts_username_time
                    ON login_attempts(username COLLATE NOCASE, attempted_at DESC);
                """
            )

    def find_user(self, username):
        row = self._connection.execute(
            """SELECT id, username, email, password_hash, created_at
               FROM users WHERE username = ? COLLATE NOCASE""",
            (username,),
        ).fetchone()
        return dict(row) if row else None

    def find_user_by_email(self, email):
        row = self._connection.execute(
            "SELECT id FROM users WHERE email = ? COLLATE NOCASE", (email,)
        ).fetchone()
        return dict(row) if row else None

    def create_user(self, username, email, password_hash):
        created_at = utc_timestamp()
        try:
            with self._connection:
                cursor = self._connection.execute(
                    """INSERT INTO users (username, email, password_hash, created_at)
                       VALUES (?, ?, ?, ?)""",
                    (username, email, password_hash, created_at),
                )
        except sqlite3.IntegrityError as error:
            raise UserAlreadyExistsError(
                "Энэ хэрэглэгчийн нэр эсвэл имэйл бүртгэлтэй байна"
            ) from error
        return {
            "id": cursor.lastrowid,
            "username": username,
            "email": email,
            "created_at": created_at,
        }

    def record_login_attempt(self, username, user_id, succeeded):
        with self._connection:
            cursor = self._connection.execute(
                """INSERT INTO login_attempts
                   (user_id, username, succeeded, attempted_at)
                   VALUES (?, ?, ?, ?)""",
                (user_id, username, int(succeeded), utc_timestamp()),
            )
        return cursor.lastrowid

    def list_login_attempts(self, username, limit=20):
        rows = self._connection.execute(
            """SELECT username, succeeded, attempted_at
               FROM login_attempts
               WHERE username = ? COLLATE NOCASE
               ORDER BY id DESC LIMIT ?""",
            (username, limit),
        ).fetchall()
        return [
            {
                "username": row["username"],
                "succeeded": bool(row["succeeded"]),
                "attempted_at": row["attempted_at"],
            }
            for row in rows
        ]

    def close(self):
        self._connection.close()

