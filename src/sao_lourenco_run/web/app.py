"""Fábrica da aplicação web Flask integrando todos os módulos do São Lourenço Run."""

from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify, render_template

from sao_lourenco_run.announcements.repository import AnnouncementRepository
from sao_lourenco_run.announcements.service import AnnouncementService
from sao_lourenco_run.auth.repository import UserRepository
from sao_lourenco_run.auth.service import AuthService
from sao_lourenco_run.config import AppConfig
from sao_lourenco_run.mailer.service import (
    EmailProvider,
    EmailService,
    build_email_provider,
)
from sao_lourenco_run.members.repository import MemberRepository
from sao_lourenco_run.members.service import MemberService
from sao_lourenco_run.storage.database import Database
from sao_lourenco_run.web.routes_announcements import announcements_bp
from sao_lourenco_run.web.routes_auth import auth_bp
from sao_lourenco_run.web.routes_members import members_bp


def create_app(
    config: AppConfig | None = None,
    email_provider: EmailProvider | None = None,
) -> Flask:
    """Cria e conecta todos os módulos da aplicação São Lourenço Run."""
    app_config = config or AppConfig.from_env()

    base_dir = Path(__file__).resolve().parent
    app = Flask(
        __name__,
        template_folder=str(base_dir / "templates"),
        static_folder=str(base_dir / "static"),
    )

    database = Database(app_config.db_path)
    database.initialize()

    provider = email_provider or build_email_provider(app_config)
    email_service = EmailService(
        database=database,
        provider=provider,
        sender=app_config.email_from,
    )
    member_service = MemberService(
        repository=MemberRepository(database),
        email_service=email_service,
        board_email=app_config.board_email,
    )
    announcement_service = AnnouncementService(
        repository=AnnouncementRepository(database),
        member_service=member_service,
        email_service=email_service,
    )
    auth_service = AuthService(repository=UserRepository(database))
    auth_service.ensure_default_director(
        name=app_config.director_name,
        username=app_config.director_username,
        email=app_config.director_email,
        phone=app_config.director_phone,
        password=app_config.director_password,
    )

    app.config["SLR_CONFIG"] = app_config
    app.config["SLR_DATABASE"] = database
    app.config["SLR_EMAIL_SERVICE"] = email_service
    app.config["SLR_MEMBER_SERVICE"] = member_service
    app.config["SLR_ANNOUNCEMENT_SERVICE"] = announcement_service
    app.config["SLR_AUTH_SERVICE"] = auth_service

    app.register_blueprint(auth_bp)
    app.register_blueprint(members_bp)
    app.register_blueprint(announcements_bp)

    @app.get("/")
    def index():
        return render_template(
            "index.html",
            email_mode=provider.mode,
            board_email=app_config.board_email,
        )

    @app.get("/api/health")
    def health():
        return (
            jsonify(
                {
                    "status": "ok",
                    "group": "São Lourenço Run",
                    "email_mode": provider.mode,
                    "members_count": member_service.count_members(),
                    "announcements_count": announcement_service.count_announcements(),
                }
            ),
            200,
        )

    return app
