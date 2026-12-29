"""Módulo de configuração da aplicação São Lourenço Run."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _parse_bool(value: str | None, default: bool = False) -> bool:
    """Converte uma string de variável de ambiente em booleano."""
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "sim", "yes", "on"}


@dataclass(frozen=True)
class AppConfig:
    """Configurações centralizadas da aplicação."""

    host: str = "127.0.0.1"
    port: int = 8000
    db_path: Path = Path("data/sao_lourenco_run.db")
    board_access_key: str = "diretoria-slr-2026"
    board_email: str = "diretoria@saolourencorun.org"
    email_mode: str = "sandbox"
    email_from: str = "São Lourenço Run <contato@saolourencorun.org>"
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False
    director_name: str = "Diretoria São Lourenço Run"
    director_username: str = "diretor.slr"
    director_email: str = "diretor@saolourencorun.org"
    director_phone: str = "(35) 99999-0001"
    director_password: str = "Diretoria#2026"

    @classmethod
    def from_env(cls, load_dotenv_file: bool = True) -> "AppConfig":
        """Carrega a configuração a partir de variáveis de ambiente e arquivo .env."""
        if load_dotenv_file:
            load_dotenv()

        return cls(
            host=os.getenv("SLR_HOST", "127.0.0.1"),
            port=int(os.getenv("SLR_PORT", "8000")),
            db_path=Path(os.getenv("SLR_DB_PATH", "data/sao_lourenco_run.db")),
            board_access_key=os.getenv("SLR_BOARD_ACCESS_KEY", "diretoria-slr-2026"),
            board_email=os.getenv("SLR_BOARD_EMAIL", "diretoria@saolourencorun.org"),
            email_mode=os.getenv("SLR_EMAIL_MODE", "sandbox").strip().lower(),
            email_from=os.getenv(
                "SLR_EMAIL_FROM", "São Lourenço Run <contato@saolourencorun.org>"
            ),
            smtp_host=os.getenv("SLR_SMTP_HOST", "smtp.gmail.com"),
            smtp_port=int(os.getenv("SLR_SMTP_PORT", "587")),
            smtp_user=os.getenv("SLR_SMTP_USER", ""),
            smtp_password=os.getenv("SLR_SMTP_PASSWORD", ""),
            smtp_use_tls=_parse_bool(os.getenv("SLR_SMTP_USE_TLS"), default=True),
            smtp_use_ssl=_parse_bool(os.getenv("SLR_SMTP_USE_SSL"), default=False),
            director_name=os.getenv("SLR_DIRECTOR_NAME", "Diretoria São Lourenço Run"),
            director_username=os.getenv("SLR_DIRECTOR_USERNAME", "diretor.slr"),
            director_email=os.getenv("SLR_DIRECTOR_EMAIL", "diretor@saolourencorun.org"),
            director_phone=os.getenv("SLR_DIRECTOR_PHONE", "(35) 99999-0001"),
            director_password=os.getenv("SLR_DIRECTOR_PASSWORD", "Diretoria#2026"),
        )
