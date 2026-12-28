"""Serviço e provedores de disparo de e-mails do São Lourenço Run."""

from __future__ import annotations

import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import Iterable, Protocol

from sao_lourenco_run.config import AppConfig
from sao_lourenco_run.storage.database import Database


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class EmailProvider(Protocol):
    """Contrato para provedores de envio de e-mail."""

    mode: str

    def send(
        self,
        sender: str,
        recipient_email: str,
        subject: str,
        text_body: str,
        html_body: str,
    ) -> None:
        """Executa o envio de um único e-mail."""


class SandboxEmailProvider:
    """Provedor de simulação local para desenvolvimento e testes TDD."""

    mode = "sandbox"

    def __init__(self) -> None:
        self.sent_messages: list[dict[str, str]] = []

    def send(
        self,
        sender: str,
        recipient_email: str,
        subject: str,
        text_body: str,
        html_body: str,
    ) -> None:
        self.sent_messages.append(
            {
                "from": sender,
                "to": recipient_email,
                "subject": subject,
                "text_body": text_body,
                "html_body": html_body,
            }
        )


class SmtpEmailProvider:
    """Provedor de envio real via protocolo SMTP (TLS ou SSL)."""

    mode = "smtp"

    def __init__(
        self,
        host: str,
        port: int,
        user: str = "",
        password: str = "",
        use_tls: bool = True,
        use_ssl: bool = False,
        timeout: int = 15,
    ) -> None:
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.use_tls = use_tls
        self.use_ssl = use_ssl
        self.timeout = timeout

    def send(
        self,
        sender: str,
        recipient_email: str,
        subject: str,
        text_body: str,
        html_body: str,
    ) -> None:
        msg = EmailMessage()
        msg["From"] = sender
        msg["To"] = recipient_email
        msg["Subject"] = subject
        msg.set_content(text_body)
        if html_body:
            msg.add_alternative(html_body, subtype="html")

        if self.use_ssl:
            with smtplib.SMTP_SSL(self.host, self.port, timeout=self.timeout) as server:
                if self.user:
                    server.login(self.user, self.password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as server:
                if self.use_tls:
                    server.starttls()
                if self.user:
                    server.login(self.user, self.password)
                server.send_message(msg)


def build_email_provider(config: AppConfig) -> EmailProvider:
    """Instancia o provedor SMTP real ou o Sandbox conforme a configuração."""
    if config.email_mode == "smtp":
        return SmtpEmailProvider(
            host=config.smtp_host,
            port=config.smtp_port,
            user=config.smtp_user,
            password=config.smtp_password,
            use_tls=config.smtp_use_tls,
            use_ssl=config.smtp_use_ssl,
        )
    return SandboxEmailProvider()


class EmailService:
    """Orquestra envios individuais e em lote com histórico persistido no banco."""

    def __init__(
        self,
        database: Database,
        provider: EmailProvider,
        sender: str,
    ) -> None:
        self.database = database
        self.provider = provider
        self.sender = sender

    def send_email(
        self,
        recipient_email: str,
        subject: str,
        text_body: str,
        html_body: str,
        kind: str,
    ) -> dict[str, object]:
        """Envia um e-mail e registra o resultado na tabela email_logs."""
        status = "simulado" if self.provider.mode == "sandbox" else "enviado"
        error_message = ""
        try:
            self.provider.send(
                sender=self.sender,
                recipient_email=recipient_email,
                subject=subject,
                text_body=text_body,
                html_body=html_body,
            )
        except Exception as exc:  # noqa: BLE001
            status = "erro"
            error_message = str(exc)

        created_at = _utc_now_iso()
        with self.database.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO email_logs (
                    recipient_email, subject, body, kind, status, error_message, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    recipient_email,
                    subject,
                    text_body,
                    kind,
                    status,
                    error_message,
                    created_at,
                ),
            )
            log_id = cursor.lastrowid

        return {
            "id": log_id,
            "recipient_email": recipient_email,
            "subject": subject,
            "kind": kind,
            "status": status,
            "error_message": error_message,
            "created_at": created_at,
        }

    def send_bulk(
        self,
        recipients: Iterable[str],
        subject: str,
        text_body: str,
        html_body: str,
        kind: str,
    ) -> dict[str, object]:
        """Envia um e-mail para múltiplos destinatários, tolerando falhas individuais."""
        unique_recipients = list(dict.fromkeys(r.strip().lower() for r in recipients if r.strip()))
        sent = 0
        failed = 0
        results = []

        for recipient in unique_recipients:
            result = self.send_email(
                recipient_email=recipient,
                subject=subject,
                text_body=text_body,
                html_body=html_body,
                kind=kind,
            )
            results.append(result)
            if result["status"] == "erro":
                failed += 1
            else:
                sent += 1

        return {
            "total": len(unique_recipients),
            "sent": sent,
            "failed": failed,
            "mode": self.provider.mode,
            "results": results,
        }

    def list_logs(self, limit: int = 50) -> list[dict[str, object]]:
        """Retorna os últimos e-mails disparados/simulados em ordem decrescente."""
        with self.database.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, recipient_email, subject, body, kind, status, error_message, created_at
                FROM email_logs
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]
