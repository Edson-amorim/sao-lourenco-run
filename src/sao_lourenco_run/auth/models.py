"""Modelos de domínio para perfis de acesso e contas de usuários."""

from __future__ import annotations

from dataclasses import dataclass

VALID_PROFILES = ("diretor", "associado")


@dataclass(frozen=True)
class UserAccount:
    """Representa uma conta autenticável (Diretor ou Associado)."""

    id: int
    role: str
    name: str
    username: str
    email: str
    phone: str
    pace_level: str
    password_hash: str
    created_at: str

    def to_public_dict(self) -> dict[str, object]:
        """Retorna dados públicos da conta sem expor o hash da senha."""
        return {
            "id": self.id,
            "role": self.role,
            "name": self.name,
            "username": self.username,
            "email": self.email,
            "phone": self.phone,
            "pace_level": self.pace_level,
            "created_at": self.created_at,
        }
