"""Rotas HTTP do módulo de comunicados da diretoria e histórico de e-mails."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from sao_lourenco_run.announcements.service import (
    AnnouncementNotFoundError,
    AnnouncementValidationError,
)
from sao_lourenco_run.members.service import MemberValidationError
from sao_lourenco_run.web.auth import require_board_key

announcements_bp = Blueprint("announcements", __name__, url_prefix="/api")


def _parse_extra_recipients(raw_value) -> list[str]:
    """Aceita lista ou string separada por vírgula/ponto-e-vírgula."""
    if raw_value is None:
        return []
    if isinstance(raw_value, list):
        return [str(item).strip() for item in raw_value if str(item).strip()]
    if isinstance(raw_value, str):
        normalized = raw_value.replace(";", ",")
        return [part.strip() for part in normalized.split(",") if part.strip()]
    return []


@announcements_bp.get("/announcements")
def list_announcements():
    """Lista publicamente os comunicados oficiais da diretoria."""
    service = current_app.config["SLR_ANNOUNCEMENT_SERVICE"]
    return jsonify({"announcements": service.list_announcements()}), 200


@announcements_bp.post("/announcements")
@require_board_key
def create_announcement():
    """Publica um novo comunicado da diretoria e opcionalmente dispara por e-mail."""
    payload = request.get_json(silent=True) or {}
    service = current_app.config["SLR_ANNOUNCEMENT_SERVICE"]
    target_pace = str(payload.get("target_pace_level", "")).strip() or None
    extra_recipients = _parse_extra_recipients(payload.get("extra_recipients"))

    try:
        result = service.create_announcement(
            title=str(payload.get("title", "")),
            body=str(payload.get("body", "")),
            author=str(payload.get("author", "")),
            category=str(payload.get("category", "geral")),
            send_immediately=bool(payload.get("send_immediately", True)),
            target_pace_level=target_pace,
            extra_recipients=extra_recipients,
        )
    except (AnnouncementValidationError, MemberValidationError) as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(result), 201


@announcements_bp.post("/announcements/<int:announcement_id>/send")
@require_board_key
def send_announcement(announcement_id: int):
    """Dispara ou reenvia um comunicado salvo para os e-mails cadastrados."""
    payload = request.get_json(silent=True) or {}
    service = current_app.config["SLR_ANNOUNCEMENT_SERVICE"]
    target_pace = str(payload.get("target_pace_level", "")).strip() or None
    extra_recipients = _parse_extra_recipients(payload.get("extra_recipients"))

    try:
        result = service.send_announcement(
            announcement_id=announcement_id,
            target_pace_level=target_pace,
            extra_recipients=extra_recipients,
        )
    except AnnouncementNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except MemberValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(result), 200


@announcements_bp.get("/emails")
@require_board_key
def list_email_logs():
    """Retorna o histórico recente de e-mails enviados ou simulados."""
    email_service = current_app.config["SLR_EMAIL_SERVICE"]
    return jsonify({"emails": email_service.list_logs(limit=100)}), 200
