"""Repositório SQLite para persistência de comunicados da diretoria."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from sao_lourenco_run.announcements.models import Announcement
from sao_lourenco_run.storage.database import Database


def _row_to_announcement(row: sqlite3.Row) -> Announcement:
    return Announcement(
        id=int(row["id"]),
        title=str(row["title"]),
        body=str(row["body"]),
        author=str(row["author"]),
        category=str(row["category"]),
        created_at=str(row["created_at"]),
        sent_at=str(row["sent_at"]) if row["sent_at"] is not None else None,
        recipient_count=int(row["recipient_count"]),
    )


class AnnouncementRepository:
    """Operações de banco de dados para a tabela announcements."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def create(
        self,
        title: str,
        body: str,
        author: str,
        category: str,
    ) -> Announcement:
        """Persiste um novo comunicado e retorna a entidade criada."""
        created_at = datetime.now(timezone.utc).isoformat()
        with self.database.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO announcements (title, body, author, category, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (title, body, author, category, created_at),
            )
            announcement_id = int(cursor.lastrowid)

        return Announcement(
            id=announcement_id,
            title=title,
            body=body,
            author=author,
            category=category,
            created_at=created_at,
            sent_at=None,
            recipient_count=0,
        )

    def get_by_id(self, announcement_id: int) -> Announcement | None:
        """Busca um comunicado pelo identificador."""
        with self.database.connect() as conn:
            row = conn.execute(
                "SELECT * FROM announcements WHERE id = ?",
                (announcement_id,),
            ).fetchone()
        return _row_to_announcement(row) if row else None

    def list_all(self) -> list[Announcement]:
        """Retorna todos os comunicados do mais recente ao mais antigo."""
        with self.database.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM announcements ORDER BY id DESC"
            ).fetchall()
        return [_row_to_announcement(row) for row in rows]

    def mark_sent(
        self,
        announcement_id: int,
        sent_at: str,
        recipient_count: int,
    ) -> Announcement | None:
        """Atualiza data de envio e contagem de destinatários de um comunicado."""
        with self.database.connect() as conn:
            conn.execute(
                """
                UPDATE announcements
                SET sent_at = ?, recipient_count = ?
                WHERE id = ?
                """,
                (sent_at, recipient_count, announcement_id),
            )
        return self.get_by_id(announcement_id)

    def count(self) -> int:
        """Retorna o total de comunicados cadastrados."""
        with self.database.connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS total FROM announcements").fetchone()
        return int(row["total"])
