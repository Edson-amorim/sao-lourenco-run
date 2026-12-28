"""Modelos de domínio do módulo de comunicados da diretoria."""

from __future__ import annotations

from dataclasses import asdict, dataclass

VALID_CATEGORIES = ("geral", "treino", "evento", "aviso")


@dataclass(frozen=True)
class Announcement:
    """Representa um comunicado oficial publicado pela diretoria."""

    id: int
    title: str
    body: str
    author: str
    category: str
    created_at: str
    sent_at: str | None
    recipient_count: int

    def to_dict(self) -> dict[str, object]:
        """Converte o comunicado em dicionário serializável para JSON."""
        return asdict(self)
