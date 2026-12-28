"""Módulo de envio de e-mails e templates do São Lourenço Run."""

from sao_lourenco_run.mailer.service import (
    EmailProvider,
    EmailService,
    SandboxEmailProvider,
    SmtpEmailProvider,
    build_email_provider,
)
from sao_lourenco_run.mailer.templates import (
    RenderedEmail,
    render_announcement_email,
    render_board_new_member_email,
    render_members_report_email,
    render_welcome_email,
)

__all__ = [
    "EmailProvider",
    "EmailService",
    "RenderedEmail",
    "SandboxEmailProvider",
    "SmtpEmailProvider",
    "build_email_provider",
    "render_announcement_email",
    "render_board_new_member_email",
    "render_members_report_email",
    "render_welcome_email",
]
