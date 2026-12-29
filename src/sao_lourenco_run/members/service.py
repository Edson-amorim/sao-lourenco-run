"""Regras de negócio do módulo de cadastro de corredores."""

from __future__ import annotations

import re

from sao_lourenco_run.mailer.service import EmailService
from sao_lourenco_run.mailer.templates import (
    render_board_new_member_email,
    render_members_report_email,
    render_welcome_email,
)
from sao_lourenco_run.members.models import VALID_PACE_LEVELS
from sao_lourenco_run.members.repository import MemberRepository

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class MemberValidationError(ValueError):
    """Erro disparado quando os dados informados no cadastro são inválidos."""


class DuplicateMemberError(ValueError):
    """Erro disparado ao tentar cadastrar um e-mail já existente."""


def validate_email(email: str) -> str:
    """Valida e normaliza um endereço de e-mail."""
    normalized = (email or "").strip().lower()
    if not normalized or not EMAIL_REGEX.match(normalized):
        raise MemberValidationError("Informe um endereço de e-mail válido.")
    return normalized


class MemberService:
    """Orquestra validação, cadastro e notificações por e-mail de corredores."""

    def __init__(
        self,
        repository: MemberRepository,
        email_service: EmailService,
        board_email: str = "",
    ) -> None:
        self.repository = repository
        self.email_service = email_service
        self.board_email = board_email.strip().lower()

    def register_member(
        self,
        name: str,
        email: str,
        phone: str = "",
        pace_level: str = "iniciante",
        accepts_emails: bool = True,
    ) -> dict[str, object]:
        """Valida, cadastra o corredor e dispara e-mail de boas-vindas e aviso à diretoria."""
        clean_name = (name or "").strip()
        if len(clean_name) < 2:
            raise MemberValidationError("Informe o nome completo com pelo menos 2 caracteres.")

        clean_email = validate_email(email)
        clean_phone = (phone or "").strip()
        clean_pace = (pace_level or "iniciante").strip().lower()
        if clean_pace not in VALID_PACE_LEVELS:
            raise MemberValidationError(
                "Nível de corrida inválido. Escolha entre iniciante, intermediário ou avançado."
            )

        if self.repository.find_by_email(clean_email) is not None:
            raise DuplicateMemberError("Este e-mail já está cadastrado no São Lourenço Run.")

        member = self.repository.create(
            name=clean_name,
            email=clean_email,
            phone=clean_phone,
            pace_level=clean_pace,
            accepts_emails=bool(accepts_emails),
        )

        welcome = render_welcome_email(name=member.name, pace_level=member.pace_level)
        welcome_delivery = self.email_service.send_email(
            recipient_email=member.email,
            subject=welcome.subject,
            text_body=welcome.text_body,
            html_body=welcome.html_body,
            kind="boas_vindas",
        )

        board_delivery = None
        if self.board_email:
            board_notice = render_board_new_member_email(
                name=member.name,
                email=member.email,
                phone=member.phone,
                pace_level=member.pace_level,
                accepts_emails=member.accepts_emails,
            )
            board_delivery = self.email_service.send_email(
                recipient_email=self.board_email,
                subject=board_notice.subject,
                text_body=board_notice.text_body,
                html_body=board_notice.html_body,
                kind="cadastro_diretoria",
            )

        return {
            "member": member.to_dict(),
            "welcome_email": welcome_delivery,
            "board_notification": board_delivery,
        }

    def list_members(self) -> list[dict[str, object]]:
        """Retorna todos os corredores cadastrados em formato de dicionário."""
        return [member.to_dict() for member in self.repository.list_all()]

    def count_members(self) -> int:
        """Retorna a quantidade total de corredores cadastrados."""
        return self.repository.count()

    def get_active_recipient_emails(self, pace_level: str | None = None) -> list[str]:
        """Lista os e-mails ativos para envio de comunicados, com filtro opcional por nível."""
        if pace_level:
            clean_pace = pace_level.strip().lower()
            if clean_pace not in VALID_PACE_LEVELS:
                raise MemberValidationError("Filtro de nível de corrida inválido.")
            return self.repository.list_email_recipients(pace_level=clean_pace)
        return self.repository.list_email_recipients()

    def export_members_by_email(self, target_email: str | None = None) -> dict[str, object]:
        """Envia o relatório completo de corredores cadastrados para um e-mail da diretoria."""
        destination = validate_email(target_email or self.board_email)
        members = self.list_members()
        report = render_members_report_email(members)
        return self.email_service.send_email(
            recipient_email=destination,
            subject=report.subject,
            text_body=report.text_body,
            html_body=report.html_body,
            kind="relatorio_cadastrados",
        )

    def remove_member(self, member_id: int) -> bool:
        """Remove um corredor pelo ID."""
        return self.repository.delete_by_id(member_id)

    def remove_member_by_email(self, email: str) -> bool:
        """Remove um corredor pelo e-mail."""
        return self.repository.delete_by_email(email)
