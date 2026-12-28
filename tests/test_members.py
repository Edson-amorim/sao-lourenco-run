"""Testes TDD para o módulo de cadastro de corredores (members)."""

import pytest

from sao_lourenco_run.mailer.service import EmailService, SandboxEmailProvider
from sao_lourenco_run.members.repository import MemberRepository
from sao_lourenco_run.members.service import (
    DuplicateMemberError,
    MemberService,
    MemberValidationError,
)
from sao_lourenco_run.storage.database import Database


def _build_member_service(tmp_path, board_email="diretoria@saolourencorun.org"):
    db = Database(tmp_path / "members.db")
    db.initialize()
    provider = SandboxEmailProvider()
    email_service = EmailService(
        database=db,
        provider=provider,
        sender="São Lourenço Run <contato@saolourencorun.org>",
    )
    repo = MemberRepository(db)
    service = MemberService(
        repository=repo,
        email_service=email_service,
        board_email=board_email,
    )
    return service, provider, email_service


def test_cadastra_corredor_com_sucesso_e_dispara_emails(tmp_path):
    """Cadastro válido deve persistir corredor e enviar boas-vindas e aviso à diretoria."""
    service, provider, _ = _build_member_service(tmp_path)

    result = service.register_member(
        name="  Carlos Eduardo  ",
        email="Carlos@Exemplo.com ",
        phone="(35) 99999-1234",
        pace_level="intermediario",
        accepts_emails=True,
    )

    member = result["member"]
    assert member["id"] is not None
    assert member["name"] == "Carlos Eduardo"
    assert member["email"] == "carlos@exemplo.com"
    assert member["pace_level"] == "intermediario"
    assert member["accepts_emails"] is True

    recipients = [msg["to"] for msg in provider.sent_messages]
    assert "carlos@exemplo.com" in recipients
    assert "diretoria@saolourencorun.org" in recipients


def test_rejeita_email_duplicado(tmp_path):
    """Não deve permitir cadastrar o mesmo e-mail duas vezes."""
    service, _, _ = _build_member_service(tmp_path)
    service.register_member(name="Beatriz", email="bia@exemplo.com")

    with pytest.raises(DuplicateMemberError, match="já está cadastrado"):
        service.register_member(name="Beatriz Silva", email="BIA@EXEMPLO.COM")


@pytest.mark.parametrize(
    ("name", "email", "pace_level"),
    [
        ("", "valido@exemplo.com", "iniciante"),
        ("A", "valido@exemplo.com", "iniciante"),
        ("João Pedro", "email-invalido", "iniciante"),
        ("João Pedro", "joao@exemplo.com", "maratonista-inexistente"),
    ],
)
def test_valida_campos_obrigatorios_e_formatos(tmp_path, name, email, pace_level):
    """Deve rejeitar dados inválidos com erro de validação claro."""
    service, _, _ = _build_member_service(tmp_path)

    with pytest.raises(MemberValidationError):
        service.register_member(name=name, email=email, pace_level=pace_level)


def test_lista_destinatarios_respeita_opt_in_e_filtro_de_nivel(tmp_path):
    """Somente quem aceita comunicados deve entrar na lista de disparo."""
    service, _, _ = _build_member_service(tmp_path)
    service.register_member(
        name="Lucas", email="lucas@exemplo.com", pace_level="iniciante", accepts_emails=True
    )
    service.register_member(
        name="Fernanda", email="fer@exemplo.com", pace_level="avancado", accepts_emails=True
    )
    service.register_member(
        name="Paulo", email="paulo@exemplo.com", pace_level="iniciante", accepts_emails=False
    )

    all_opt_in = service.get_active_recipient_emails()
    assert set(all_opt_in) == {"lucas@exemplo.com", "fer@exemplo.com"}

    only_iniciante = service.get_active_recipient_emails(pace_level="iniciante")
    assert only_iniciante == ["lucas@exemplo.com"]


def test_exporta_lista_de_cadastrados_por_email_para_diretoria(tmp_path):
    """A diretoria deve conseguir receber toda a lista de cadastrados por e-mail."""
    service, provider, _ = _build_member_service(tmp_path)
    service.register_member(name="Marina", email="marina@exemplo.com", pace_level="avancado")
    provider.sent_messages.clear()

    delivery = service.export_members_by_email("presidente@saolourencorun.org")

    assert delivery["recipient_email"] == "presidente@saolourencorun.org"
    assert delivery["status"] == "simulado"
    assert len(provider.sent_messages) == 1
    assert "marina@exemplo.com" in provider.sent_messages[0]["text_body"]
