"""Testes TDD para o módulo de envio de e-mails (mailer)."""

from sao_lourenco_run.mailer.service import (
    EmailService,
    SandboxEmailProvider,
    SmtpEmailProvider,
)
from sao_lourenco_run.mailer.templates import (
    render_announcement_email,
    render_board_new_member_email,
    render_members_report_email,
    render_welcome_email,
)
from sao_lourenco_run.storage.database import Database


def test_templates_geram_assunto_texto_e_html_em_portugues():
    """Todos os templates devem gerar assunto, texto simples e HTML claros."""
    welcome = render_welcome_email(name="Ana Costa", pace_level="intermediario")
    assert "São Lourenço Run" in welcome.subject
    assert "Ana Costa" in welcome.text_body
    assert "Ana Costa" in welcome.html_body

    board_notice = render_board_new_member_email(
        name="Ana Costa",
        email="ana@exemplo.com",
        phone="35988887777",
        pace_level="intermediario",
        accepts_emails=True,
    )
    assert "Novo cadastro" in board_notice.subject
    assert "ana@exemplo.com" in board_notice.text_body

    announcement = render_announcement_email(
        title="Treino de sábado no parque",
        body="Encontro às 7 horas na entrada principal.",
        author="Diretoria Técnica",
        category="treino",
    )
    assert "Treino de sábado no parque" in announcement.subject
    assert "Diretoria Técnica" in announcement.text_body
    assert "Encontro às 7 horas" in announcement.html_body

    report = render_members_report_email(
        members=[
            {
                "name": "Ana Costa",
                "email": "ana@exemplo.com",
                "phone": "35988887777",
                "pace_level": "intermediario",
                "accepts_emails": True,
            }
        ]
    )
    assert "Lista de cadastrados" in report.subject
    assert "ana@exemplo.com" in report.text_body


def test_email_service_envia_e_grava_log_no_modo_sandbox(tmp_path):
    """No modo sandbox deve simular envio e gravar o registro em email_logs."""
    db = Database(tmp_path / "mailer.db")
    db.initialize()
    provider = SandboxEmailProvider()
    service = EmailService(
        database=db,
        provider=provider,
        sender="São Lourenço Run <contato@saolourencorun.org>",
    )

    result = service.send_email(
        recipient_email="joao@exemplo.com",
        subject="Bem-vindo ao São Lourenço Run",
        text_body="Olá João!",
        html_body="<p>Olá João!</p>",
        kind="boas_vindas",
    )

    assert result["status"] == "simulado"
    assert len(provider.sent_messages) == 1
    assert provider.sent_messages[0]["to"] == "joao@exemplo.com"

    logs = service.list_logs()
    assert len(logs) == 1
    assert logs[0]["recipient_email"] == "joao@exemplo.com"
    assert logs[0]["kind"] == "boas_vindas"
    assert logs[0]["status"] == "simulado"


def test_email_service_envio_em_lote_continua_mesmo_se_um_falhar(tmp_path):
    """Se um destinatário falhar, os demais ainda devem receber o comunicado."""
    db = Database(tmp_path / "bulk.db")
    db.initialize()

    class FlakyProvider:
        mode = "smtp"

        def __init__(self):
            self.delivered = []

        def send(self, sender, recipient_email, subject, text_body, html_body):
            if recipient_email == "falha@exemplo.com":
                raise RuntimeError("Caixa postal indisponível")
            self.delivered.append(recipient_email)

    provider = FlakyProvider()
    service = EmailService(
        database=db,
        provider=provider,
        sender="contato@saolourencorun.org",
    )

    summary = service.send_bulk(
        recipients=["ok1@exemplo.com", "falha@exemplo.com", "ok2@exemplo.com"],
        subject="Aviso geral",
        text_body="Mensagem importante",
        html_body="<p>Mensagem importante</p>",
        kind="comunicado",
    )

    assert summary["total"] == 3
    assert summary["sent"] == 2
    assert summary["failed"] == 1
    assert provider.delivered == ["ok1@exemplo.com", "ok2@exemplo.com"]

    logs = service.list_logs()
    assert len(logs) == 3
    errors = [log for log in logs if log["status"] == "erro"]
    assert len(errors) == 1
    assert "Caixa postal indisponível" in errors[0]["error_message"]


def test_smtp_provider_usa_starttls_e_autenticacao(monkeypatch):
    """SmtpEmailProvider deve conectar, iniciar TLS, autenticar e enviar MIME."""
    calls = []

    class FakeSMTP:
        def __init__(self, host, port, timeout=15):
            calls.append(("connect", host, port))

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def starttls(self):
            calls.append(("starttls",))

        def login(self, user, password):
            calls.append(("login", user, password))

        def send_message(self, msg):
            calls.append(("send_message", msg["To"], msg["Subject"]))

    monkeypatch.setattr("smtplib.SMTP", FakeSMTP)

    provider = SmtpEmailProvider(
        host="smtp.teste.org",
        port=587,
        user="bot@teste.org",
        password="123",
        use_tls=True,
        use_ssl=False,
    )
    provider.send(
        sender="contato@saolourencorun.org",
        recipient_email="corredor@teste.org",
        subject="Teste SMTP",
        text_body="Corpo texto",
        html_body="<p>Corpo texto</p>",
    )

    assert calls == [
        ("connect", "smtp.teste.org", 587),
        ("starttls",),
        ("login", "bot@teste.org", "123"),
        ("send_message", "corredor@teste.org", "Teste SMTP"),
    ]
