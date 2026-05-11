from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterator

from .config import DATABASE_PATH, ensure_data_dirs


@dataclass(frozen=True)
class User:
    id: int
    username: str
    full_name: str
    created_at: str
    is_active: bool


@dataclass(frozen=True)
class LoginLog:
    id: int
    user_id: int | None
    username: str | None
    status: str
    confidence: float | None
    message: str
    created_at: str


class Database:
    def __init__(self, db_path: str | Path = DATABASE_PATH) -> None:
        ensure_data_dirs()
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def session(self) -> Iterator[sqlite3.Connection]:
        connection = self.connect()
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.session() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    full_name TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS login_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    username TEXT,
                    status TEXT NOT NULL CHECK (status IN ('GRANTED', 'DENIED', 'ERROR')),
                    confidence REAL,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id)
                );

                CREATE INDEX IF NOT EXISTS idx_login_logs_created_at
                    ON login_logs(created_at DESC);
                """
            )

    def create_user(self, username: str, full_name: str) -> User:
        username = self._normalize_username(username)
        full_name = full_name.strip()
        if not full_name:
            raise ValueError("Full name is required.")

        now = self._now()
        try:
            with self.session() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO users (username, full_name, created_at, is_active)
                    VALUES (?, ?, ?, 1)
                    """,
                    (username, full_name, now),
                )
                user_id = int(cursor.lastrowid)
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"User '{username}' already exists.") from exc

        return User(user_id, username, full_name, now, True)

    def get_or_create_user(self, username: str, full_name: str) -> User:
        existing = self.get_user_by_username(username)
        if existing:
            if not existing.is_active:
                self.set_user_active(existing.id, True)
                return self.get_user_by_id(existing.id) or existing
            return existing
        return self.create_user(username, full_name)

    def set_user_active(self, user_id: int, is_active: bool) -> None:
        with self.session() as connection:
            connection.execute(
                "UPDATE users SET is_active = ? WHERE id = ?",
                (1 if is_active else 0, user_id),
            )

    def get_user_by_id(self, user_id: int) -> User | None:
        with self.session() as connection:
            row = connection.execute(
                "SELECT * FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        return self._row_to_user(row) if row else None

    def get_user_by_username(self, username: str) -> User | None:
        username = self._normalize_username(username)
        with self.session() as connection:
            row = connection.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,),
            ).fetchone()
        return self._row_to_user(row) if row else None

    def list_active_users(self) -> list[User]:
        with self.session() as connection:
            rows = connection.execute(
                """
                SELECT * FROM users
                WHERE is_active = 1
                ORDER BY username
                """
            ).fetchall()
        return [self._row_to_user(row) for row in rows]

    def record_login(
        self,
        *,
        status: str,
        user_id: int | None = None,
        username: str | None = None,
        confidence: float | None = None,
        message: str = "",
    ) -> LoginLog:
        if status not in {"GRANTED", "DENIED", "ERROR"}:
            raise ValueError("Invalid login status.")

        now = self._now()
        with self.session() as connection:
            cursor = connection.execute(
                """
                INSERT INTO login_logs
                    (user_id, username, status, confidence, message, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, username, status, confidence, message, now),
            )
            log_id = int(cursor.lastrowid)

        return LoginLog(log_id, user_id, username, status, confidence, message, now)

    def list_recent_logs(self, limit: int = 25) -> list[LoginLog]:
        with self.session() as connection:
            rows = connection.execute(
                """
                SELECT * FROM login_logs
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [self._row_to_log(row) for row in rows]

    @staticmethod
    def _normalize_username(username: str) -> str:
        value = username.strip().lower()
        if not value:
            raise ValueError("Username is required.")
        if any(char.isspace() for char in value):
            raise ValueError("Username cannot contain spaces.")
        return value

    @staticmethod
    def _now() -> str:
        return datetime.now().astimezone().isoformat(timespec="seconds")

    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> User:
        return User(
            id=int(row["id"]),
            username=str(row["username"]),
            full_name=str(row["full_name"]),
            created_at=str(row["created_at"]),
            is_active=bool(row["is_active"]),
        )

    @staticmethod
    def _row_to_log(row: sqlite3.Row) -> LoginLog:
        confidence = row["confidence"]
        return LoginLog(
            id=int(row["id"]),
            user_id=row["user_id"],
            username=row["username"],
            status=str(row["status"]),
            confidence=float(confidence) if confidence is not None else None,
            message=str(row["message"]),
            created_at=str(row["created_at"]),
        )
