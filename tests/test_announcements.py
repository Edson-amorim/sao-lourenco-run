"""Testes TDD para o módulo de comunicados da diretoria (announcements)."""

import pytest

from sao_lourenco_run.announcements.repository import AnnouncementRepository
from sao_lourenco_run.announcements.service import (
    AnnouncementNotFoundError,
    AnnouncementService,
    AnnouncementValidationError,
)
from sao_lourenco_run.mailer.service import EmailService, SandboxEmailProvider
from sao_lourenco_run.members.repository import MemberRepository
from sao_lourenco_run.members.service import MemberService
from sao_lourenco_run.storage.database import Database


def _build_services(tmp_path):
    db = Database(tmp_path / "announcements.db")
    db.initialize()
    provider = SandboxEmailProvider()
    email_service = EmailService(
        database=db,
        provider=provider,
        sender="São Lourenço Run <contato@saolourencorun.org>",
    )
    member_service = MemberService(
        repository=MemberRepository(db),
        email_service=email_service,
        board_email="",
    )
    announcement_service = AnnouncementService(
        repository=AnnouncementRepository(db),
        member_service=member_service,
        email_service=email_service,
    )
    return announcement_service, member_service, provider


def test_diretoria_publica_e_dispara_comunicado_para_todos_emails_ativos(tmp_path):
    """Ao criar comunicado com envio imediato, deve disparar para quem aceita e-mails."""
    announcement_service, member_service, provider = _build_services(tmp_path)
    member_service.register_member(name="Ana", email="ana@exemplo.com", accepts_emails=True)
    member_service.register_member(name="Bruno", email="bruno@exemplo.com", accepts_emails=True)
    member_service.register_member(name="Clara", email="clara@exemplo.com", accepts_emails=False)
    provider.sent_messages.clear()

    result = announcement_service.create_announcement(
        title="Treino especial no Parque das Águas",
        body="Nosso treino de domingo começa às 7h30 na portaria principal.",
        author="Diretoria São Lourenço Run",
        category="treino",
        send_immediately=True,
    )

    announcement = result["announcement"]
    dispatch = result["dispatch"]

    assert announcement["id"] is not None
    assert announcement["sent_at"] is not None
    assert announcement["recipient_count"] == 2
    assert dispatch["total"] == 2
    assert dispatch["sent"] == 2
    assert dispatch["failed"] == 0

    sent_to = {msg["to"] for msg in provider.sent_messages}
    assert sent_to == {"ana@exemplo.com", "bruno@exemplo.com"}


def test_diretoria_pode_salvar_comunicado_e_enviar_depois(tmp_path):
    """Deve permitir publicar no mural sem envio imediato e disparar depois."""
    announcement_service, member_service, provider = _build_services(tmp_path)
    member_service.register_member(name="Diego", email="diego@exemplo.com", pace_level="avancado")
    member_service.register_member(name="Elisa", email="elisa@exemplo.com", pace_level="iniciante")
    provider.sent_messages.clear()

    created = announcement_service.create_announcement(
        title="Reunião geral do grupo",
        body="Definiremos o calendário de provas do próximo trimestre.",
        author="Presidência",
        category="evento",
        send_immediately=False,
    )
    assert created["announcement"]["sent_at"] is None
    assert created["dispatch"] is None
    assert len(provider.sent_messages) == 0

    sent_result = announcement_service.send_announcement(
        announcement_id=created["announcement"]["id"],
        target_pace_level="avancado",
        extra_recipients=["convidado@exemplo.com"],
    )

    assert sent_result["dispatch"]["sent"] == 2
    assert sent_result["announcement"]["recipient_count"] == 2
    sent_to = {msg["to"] for msg in provider.sent_messages}
    assert sent_to == {"diego@exemplo.com", "convidado@exemplo.com"}


@pytest.mark.parametrize(
    ("title", "body", "author", "category"),
    [
        ("Oi", "Mensagem completa suficiente", "Diretor", "geral"),
        ("Título válido", "123", "Diretor", "geral"),
        ("Título válido", "Mensagem completa suficiente", "A", "geral"),
        ("Título válido", "Mensagem completa suficiente", "Diretor", "invalida"),
    ],
)
def test_valida_campos_do_comunicado(tmp_path, title, body, author, category):
    """Deve rejeitar comunicados com título, texto, autor ou categoria inválidos."""
    announcement_service, _, _ = _build_services(tmp_path)

    with pytest.raises(AnnouncementValidationError):
        announcement_service.create_announcement(
            title=title,
            body=body,
            author=author,
            category=category,
            send_immediately=False,
        )


def test_disparo_de_comunicado_inexistente_gera_erro_not_found(tmp_path):
    """Tentar enviar um comunicado que não existe deve lançar AnnouncementNotFoundError."""
    announcement_service, _, _ = _build_services(tmp_path)

    with pytest.raises(AnnouncementNotFoundError):
        announcement_service.send_announcement(announcement_id=999)
