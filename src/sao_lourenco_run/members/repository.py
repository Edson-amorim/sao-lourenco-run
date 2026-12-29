"""Repositório SQLite para persistência de corredores."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from sao_lourenco_run.members.models import Member
from sao_lourenco_run.storage.database import Database


def _row_to_member(row: sqlite3.Row) -> Member:
    return Member(
        id=int(row["id"]),
        name=str(row["name"]),
        email=str(row["email"]),
        phone=str(row["phone"]),
        pace_level=str(row["pace_level"]),
        accepts_emails=bool(row["accepts_emails"]),
        created_at=str(row["created_at"]),
    )


class MemberRepository:
    """Operações de banco de dados para a tabela members."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def create(
        self,
        name: str,
        email: str,
        phone: str,
        pace_level: str,
        accepts_emails: bool,
    ) -> Member:
        """Persiste um novo corredor e retorna a entidade criada."""
        created_at = datetime.now(timezone.utc).isoformat()
        with self.database.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO members (name, email, phone, pace_level, accepts_emails, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (name, email, phone, pace_level, int(accepts_emails), created_at),
            )
            member_id = int(cursor.lastrowid)

        return Member(
            id=member_id,
            name=name,
            email=email,
            phone=phone,
            pace_level=pace_level,
            accepts_emails=accepts_emails,
            created_at=created_at,
        )

    def find_by_email(self, email: str) -> Member | None:
        """Busca um corredor pelo e-mail normalizado."""
        with self.database.connect() as conn:
            row = conn.execute(
                "SELECT * FROM members WHERE email = ?",
                (email.strip().lower(),),
            ).fetchone()
        return _row_to_member(row) if row else None

    def list_all(self) -> list[Member]:
        """Lista todos os corredores cadastrados em ordem decrescente de cadastro."""
        with self.database.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM members ORDER BY id DESC"
            ).fetchall()
        return [_row_to_member(row) for row in rows]

    def list_email_recipients(self, pace_level: str | None = None) -> list[str]:
        """Retorna e-mails de corredores que aceitaram receber comunicados."""
        with self.database.connect() as conn:
            if pace_level:
                rows = conn.execute(
                    """
                    SELECT email FROM members
                    WHERE accepts_emails = 1 AND pace_level = ?
                    ORDER BY id ASC
                    """,
                    (pace_level,),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT email FROM members
                    WHERE accepts_emails = 1
                    ORDER BY id ASC
                    """
                ).fetchall()
        return [str(row["email"]) for row in rows]

    def count(self) -> int:
        """Retorna o total de corredores cadastrados."""
        with self.database.connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS total FROM members").fetchone()
        return int(row["total"])

    def delete_by_id(self, member_id: int) -> bool:
        """Remove um corredor pelo ID."""
        with self.database.connect() as conn:
            cursor = conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
        return cursor.rowcount > 0

    def delete_by_email(self, email: str) -> bool:
        """Remove um corredor pelo e-mail normalizado."""
        with self.database.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM members WHERE email = ?", (email.strip().lower(),)
            )
        return cursor.rowcount > 0
