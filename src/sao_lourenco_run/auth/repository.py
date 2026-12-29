"""Persistência SQLite de contas de usuários e tokens de sessão."""

from __future__ import annotations

from datetime import datetime, timezone
import sqlite3

from sao_lourenco_run.auth.models import UserAccount
from sao_lourenco_run.storage.database import Database


class UserRepository:
    """Repositório SQLite para contas (diretor e associado) e sessões."""

    def __init__(self, database: Database) -> None:
        self.database = database

    @staticmethod
    def _row_to_account(row: sqlite3.Row) -> UserAccount:
        return UserAccount(
            id=int(row["id"]),
            role=str(row["role"]),
            name=str(row["name"]),
            username=str(row["username"]),
            email=str(row["email"]),
            phone=str(row["phone"]),
            pace_level=str(row["pace_level"]),
            password_hash=str(row["password_hash"]),
            created_at=str(row["created_at"]),
        )

    def create_user(
        self,
        *,
        role: str,
        name: str,
        username: str,
        email: str,
        phone: str,
        password_hash: str,
        pace_level: str = "iniciante",
    ) -> UserAccount:
        created_at = datetime.now(timezone.utc).isoformat()
        with self.database.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (
                    role, name, username, email, phone, pace_level, password_hash, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (role, name, username, email, phone, pace_level, password_hash, created_at),
            )
            user_id = int(cursor.lastrowid)
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return self._row_to_account(row)

    def find_by_id(self, user_id: int) -> UserAccount | None:
        with self.database.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return self._row_to_account(row) if row is not None else None

    def find_by_username(self, username: str) -> UserAccount | None:
        with self.database.connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ?", (username.lower(),)
            ).fetchone()
        return self._row_to_account(row) if row is not None else None

    def find_by_email(self, email: str) -> UserAccount | None:
        with self.database.connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE email = ?", (email.lower(),)
            ).fetchone()
        return self._row_to_account(row) if row is not None else None

    def find_by_phone(self, normalized_phone: str) -> UserAccount | None:
        if not normalized_phone:
            return None
        with self.database.connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE phone = ?", (normalized_phone,)
            ).fetchone()
        return self._row_to_account(row) if row is not None else None

    def create_session(self, token: str, user_id: int) -> None:
        created_at = datetime.now(timezone.utc).isoformat()
        with self.database.connect() as conn:
            conn.execute(
                "INSERT INTO user_sessions (token, user_id, created_at) VALUES (?, ?, ?)",
                (token, user_id, created_at),
            )

    def find_user_by_token(self, token: str) -> UserAccount | None:
        if not token:
            return None
        with self.database.connect() as conn:
            row = conn.execute(
                """
                SELECT u.*
                FROM user_sessions s
                INNER JOIN users u ON u.id = s.user_id
                WHERE s.token = ?
                """,
                (token,),
            ).fetchone()
        return self._row_to_account(row) if row is not None else None

    def delete_session(self, token: str) -> None:
        with self.database.connect() as conn:
            conn.execute("DELETE FROM user_sessions WHERE token = ?", (token,))

    def delete_user(self, user_id: int) -> bool:
        with self.database.connect() as conn:
            conn.execute("DELETE FROM user_sessions WHERE user_id = ?", (user_id,))
            cursor = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        return cursor.rowcount > 0

    def count_by_role(self, role: str) -> int:
        with self.database.connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS total FROM users WHERE role = ?", (role,)
            ).fetchone()
        return int(row["total"])

    def list_by_role(self, role: str) -> list[UserAccount]:
        with self.database.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM users WHERE role = ? ORDER BY name ASC", (role,)
            ).fetchall()
        return [self._row_to_account(row) for row in rows]
