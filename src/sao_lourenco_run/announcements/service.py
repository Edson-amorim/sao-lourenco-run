"""Regras de negócio do módulo de comunicados da diretoria."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

from sao_lourenco_run.announcements.models import VALID_CATEGORIES
from sao_lourenco_run.announcements.repository import AnnouncementRepository
from sao_lourenco_run.mailer.service import EmailService
from sao_lourenco_run.mailer.templates import render_announcement_email
from sao_lourenco_run.members.service import MemberService, validate_email


class AnnouncementValidationError(ValueError):
    """Erro disparado quando os dados do comunicado são inválidos."""


class AnnouncementNotFoundError(LookupError):
    """Erro disparado quando o comunicado solicitado não existe."""


class AnnouncementService:
    """Gerencia publicação de comunicados da diretoria e disparo para e-mails."""

    def __init__(
        self,
        repository: AnnouncementRepository,
        member_service: MemberService,
        email_service: EmailService,
    ) -> None:
        self.repository = repository
        self.member_service = member_service
        self.email_service = email_service

    def create_announcement(
        self,
        title: str,
        body: str,
        author: str,
        category: str = "geral",
        send_immediately: bool = True,
        target_pace_level: str | None = None,
        extra_recipients: Iterable[str] | None = None,
    ) -> dict[str, object]:
        """Valida, salva o comunicado e opcionalmente dispara por e-mail."""
        clean_title = (title or "").strip()
        if len(clean_title) < 3:
            raise AnnouncementValidationError(
                "O título do comunicado deve ter pelo menos 3 caracteres."
            )

        clean_body = (body or "").strip()
        if len(clean_body) < 5:
            raise AnnouncementValidationError(
                "O texto do comunicado deve ter pelo menos 5 caracteres."
            )

        clean_author = (author or "").strip()
        if len(clean_author) < 2:
            raise AnnouncementValidationError(
                "Informe o nome ou cargo do responsável pela diretoria."
            )

        clean_category = (category or "geral").strip().lower()
        if clean_category not in VALID_CATEGORIES:
            raise AnnouncementValidationError(
                "Categoria inválida. Escolha entre geral, treino, evento ou aviso."
            )

        announcement = self.repository.create(
            title=clean_title,
            body=clean_body,
            author=clean_author,
            category=clean_category,
        )

        if not send_immediately:
            return {"announcement": announcement.to_dict(), "dispatch": None}

        return self.send_announcement(
            announcement_id=announcement.id,
            target_pace_level=target_pace_level,
            extra_recipients=extra_recipients,
        )

    def send_announcement(
        self,
        announcement_id: int,
        target_pace_level: str | None = None,
        extra_recipients: Iterable[str] | None = None,
    ) -> dict[str, object]:
        """Envia ou reenvia um comunicado salvo para todos os e-mails cadastrados."""
        announcement = self.repository.get_by_id(announcement_id)
        if announcement is None:
            raise AnnouncementNotFoundError("Comunicado não encontrado.")

        recipients = list(
            self.member_service.get_active_recipient_emails(pace_level=target_pace_level)
        )
        if extra_recipients:
            for item in extra_recipients:
                cleaned = item.strip()
                if cleaned:
                    recipients.append(validate_email(cleaned))

        rendered = render_announcement_email(
            title=announcement.title,
            body=announcement.body,
            author=announcement.author,
            category=announcement.category,
        )
        dispatch = self.email_service.send_bulk(
            recipients=recipients,
            subject=rendered.subject,
            text_body=rendered.text_body,
            html_body=rendered.html_body,
            kind="comunicado",
        )

        sent_at = datetime.now(timezone.utc).isoformat()
        updated = self.repository.mark_sent(
            announcement_id=announcement.id,
            sent_at=sent_at,
            recipient_count=int(dispatch["sent"]),
        )
        return {
            "announcement": updated.to_dict() if updated else announcement.to_dict(),
            "dispatch": dispatch,
        }

    def list_announcements(self) -> list[dict[str, object]]:
        """Lista todos os comunicados da diretoria."""
        return [item.to_dict() for item in self.repository.list_all()]

    def count_announcements(self) -> int:
        """Retorna a quantidade de comunicados publicados."""
        return self.repository.count()
