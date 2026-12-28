"""Testes TDD para os módulos de configuração e armazenamento SQLite."""

from pathlib import Path

from sao_lourenco_run.config import AppConfig
from sao_lourenco_run.storage.database import Database


def test_config_carrega_valores_padrao_quando_sem_variaveis(monkeypatch):
    """Deve fornecer configuração funcional padrão em modo sandbox."""
    for key in (
        "SLR_HOST",
        "SLR_PORT",
        "SLR_DB_PATH",
        "SLR_BOARD_ACCESS_KEY",
        "SLR_BOARD_EMAIL",
        "SLR_EMAIL_MODE",
        "SLR_EMAIL_FROM",
    ):
        monkeypatch.delenv(key, raising=False)

    cfg = AppConfig.from_env(load_dotenv_file=False)

    assert cfg.host == "127.0.0.1"
    assert cfg.port == 8000
    assert cfg.email_mode == "sandbox"
    assert cfg.board_access_key == "diretoria-slr-2026"
    assert cfg.board_email == "diretoria@saolourencorun.org"


def test_config_respeita_variaveis_de_ambiente(monkeypatch, tmp_path):
    """Deve ler variáveis de ambiente personalizadas para SMTP e banco."""
    db_file = tmp_path / "custom.db"
    monkeypatch.setenv("SLR_PORT", "9090")
    monkeypatch.setenv("SLR_DB_PATH", str(db_file))
    monkeypatch.setenv("SLR_EMAIL_MODE", "smtp")
    monkeypatch.setenv("SLR_SMTP_HOST", "smtp.exemplo.org")
    monkeypatch.setenv("SLR_SMTP_PORT", "465")
    monkeypatch.setenv("SLR_SMTP_USE_SSL", "true")
    monkeypatch.setenv("SLR_BOARD_ACCESS_KEY", "segredo-diretoria")

    cfg = AppConfig.from_env(load_dotenv_file=False)

    assert cfg.port == 9090
    assert cfg.db_path == Path(db_file)
    assert cfg.email_mode == "smtp"
    assert cfg.smtp_host == "smtp.exemplo.org"
    assert cfg.smtp_port == 465
    assert cfg.smtp_use_ssl is True
    assert cfg.board_access_key == "segredo-diretoria"


def test_database_inicializa_tabelas_obrigatorias(tmp_path):
    """Ao inicializar, o banco deve criar members, announcements e email_logs."""
    db_path = tmp_path / "subdir" / "slr.db"
    db = Database(db_path)
    db.initialize()

    assert db_path.exists()
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    table_names = {row["name"] for row in rows}

    assert {"members", "announcements", "email_logs"}.issubset(table_names)


def test_database_inicializacao_e_idempotente(tmp_path):
    """Chamar initialize repetidas vezes não deve gerar erro nem apagar dados."""
    db = Database(tmp_path / "slr.db")
    db.initialize()
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO members (name, email, phone, pace_level, accepts_emails, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            ("Maria Silva", "maria@exemplo.com", "35999990000", "intermediario", 1, "2026-12-28T12:00:00Z"),
        )

    db.initialize()

    with db.connect() as conn:
        count = conn.execute("SELECT COUNT(*) AS total FROM members").fetchone()["total"]
    assert count == 1
