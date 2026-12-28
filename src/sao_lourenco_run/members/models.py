"""Modelos de domínio do módulo de corredores."""

from __future__ import annotations

from dataclasses import asdict, dataclass

VALID_PACE_LEVELS = ("iniciante", "intermediario", "avancado")


@dataclass(frozen=True)
class Member:
    """Representa um corredor cadastrado no grupo São Lourenço Run."""

    id: int
    name: str
    email: str
    phone: str
    pace_level: str
    accepts_emails: bool
    created_at: str

    def to_dict(self) -> dict[str, object]:
        """Converte o corredor em dicionário serializável para JSON."""
        return asdict(self)
