"""Testes TDD de integração para a API web do São Lourenço Run."""

from sao_lourenco_run.config import AppConfig
from sao_lourenco_run.mailer.service import SandboxEmailProvider
from sao_lourenco_run.web.app import create_app


def _make_client(tmp_path):
    config = AppConfig(
        db_path=tmp_path / "web_test.db",
        board_access_key="chave-secreta-diretoria",
        board_email="diretoria@saolourencorun.org",
        email_mode="sandbox",
    )
    provider = SandboxEmailProvider()
    app = create_app(config=config, email_provider=provider)
    app.config["TESTING"] = True
    return app.test_client(), provider


def test_pagina_inicial_e_health_respondem_200(tmp_path):
    """A página principal e o endpoint de saúde devem responder com sucesso."""
    client, _ = _make_client(tmp_path)

    page = client.get("/")
    assert page.status_code == 200
    assert "São Lourenço Run" in page.get_data(as_text=True)

    health = client.get("/api/health")
    assert health.status_code == 200
    payload = health.get_json()
    assert payload["status"] == "ok"
    assert payload["group"] == "São Lourenço Run"
    assert payload["email_mode"] == "sandbox"


def test_fluxo_completo_cadastro_e_protecao_da_diretoria(tmp_path):
    """Diretoria cadastra corredor, bloqueia cadastro sem autenticação e bloqueia duplicidade."""
    client, provider = _make_client(tmp_path)
    headers = {"X-Board-Key": "chave-secreta-diretoria"}

    # Sem autenticação da diretoria não pode cadastrar nem listar associados
    unauth_create = client.post(
        "/api/members",
        json={"name": "Sem Permissão", "email": "sem@exemplo.com"},
    )
    assert unauth_create.status_code == 401

    resp = client.post(
        "/api/members",
        headers=headers,
        json={
            "name": "Fernanda Lima",
            "email": "fernanda@exemplo.com",
            "phone": "35991112222",
            "pace_level": "intermediario",
            "accepts_emails": True,
        },
    )
    assert resp.status_code == 201
    assert resp.get_json()["member"]["email"] == "fernanda@exemplo.com"
    assert len(provider.sent_messages) == 2  # boas-vindas + aviso à diretoria

    dup = client.post(
        "/api/members",
        headers=headers,
        json={"name": "Fernanda Lima", "email": "fernanda@exemplo.com"},
    )
    assert dup.status_code == 409

    # Sem chave da diretoria -> 401
    assert client.get("/api/members").status_code == 401
    # Com chave incorreta -> 401
    assert client.get("/api/members", headers={"X-Board-Key": "errada"}).status_code == 401
    # Com chave correta -> 200
    members_resp = client.get("/api/members", headers=headers)
    assert members_resp.status_code == 200
    assert len(members_resp.get_json()["members"]) == 1


def test_diretoria_publica_dispara_comunicado_e_exporta_cadastrados_por_email(tmp_path):
    """Diretoria autentica, cadastra corredores, envia comunicado, reenvia, consulta logs e exporta lista."""
    client, provider = _make_client(tmp_path)
    headers = {"X-Board-Key": "chave-secreta-diretoria"}

    client.post(
        "/api/members",
        headers=headers,
        json={"name": "Rafael", "email": "rafael@exemplo.com", "pace_level": "iniciante"},
    )
    client.post(
        "/api/members",
        headers=headers,
        json={"name": "Juliana", "email": "juliana@exemplo.com", "pace_level": "avancado"},
    )
    provider.sent_messages.clear()

    # Sem chave da diretoria não pode publicar
    unauth = client.post(
        "/api/announcements",
        json={
            "title": "Aviso sem permissão",
            "body": "Texto qualquer",
            "author": "Alguém",
        },
    )
    assert unauth.status_code == 401

    # Com chave da diretoria publica e dispara
    created = client.post(
        "/api/announcements",
        headers=headers,
        json={
            "title": "Longão de sábado",
            "body": "Saída às 6h30 na praça central. Levar hidratação.",
            "author": "Diretoria Técnica",
            "category": "treino",
            "send_immediately": True,
        },
    )
    assert created.status_code == 201
    data = created.get_json()
    assert data["dispatch"]["sent"] == 2
    announcement_id = data["announcement"]["id"]

    # Mural público exibe o comunicado
    mural = client.get("/api/announcements")
    assert mural.status_code == 200
    assert len(mural.get_json()["announcements"]) == 1

    # Reenvio sob demanda
    provider.sent_messages.clear()
    resend = client.post(
        f"/api/announcements/{announcement_id}/send",
        headers=headers,
        json={"extra_recipients": ["extra@exemplo.com"]},
    )
    assert resend.status_code == 200
    assert resend.get_json()["dispatch"]["sent"] == 3

    # Exportação da lista de cadastrados por e-mail
    provider.sent_messages.clear()
    export_resp = client.post(
        "/api/members/export-email",
        headers=headers,
        json={"target_email": "secretaria@saolourencorun.org"},
    )
    assert export_resp.status_code == 200
    assert export_resp.get_json()["delivery"]["recipient_email"] == "secretaria@saolourencorun.org"
    assert "rafael@exemplo.com" in provider.sent_messages[0]["text_body"]

    # Histórico de e-mails disponível para a diretoria
    logs_resp = client.get("/api/emails", headers=headers)
    assert logs_resp.status_code == 200
    assert len(logs_resp.get_json()["emails"]) >= 6
