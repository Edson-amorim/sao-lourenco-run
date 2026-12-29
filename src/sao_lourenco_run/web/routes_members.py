"""Rotas HTTP do módulo de cadastro de corredores."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from sao_lourenco_run.members.service import (
    DuplicateMemberError,
    MemberValidationError,
)
from sao_lourenco_run.web.auth import require_board_key

members_bp = Blueprint("members", __name__, url_prefix="/api/members")


@members_bp.post("")
@require_board_key
def register_member():
    """Cadastra um novo corredor/associado (exclusivo para a diretoria)."""
    payload = request.get_json(silent=True) or {}
    member_service = current_app.config["SLR_MEMBER_SERVICE"]
    try:
        result = member_service.register_member(
            name=str(payload.get("name", "")),
            email=str(payload.get("email", "")),
            phone=str(payload.get("phone", "")),
            pace_level=str(payload.get("pace_level", "iniciante")),
            accepts_emails=bool(payload.get("accepts_emails", True)),
        )
    except MemberValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except DuplicateMemberError as exc:
        return jsonify({"error": str(exc)}), 409

    return jsonify(result), 201


@members_bp.get("")
@require_board_key
def list_members():
    """Retorna a lista de corredores cadastrados (exclusivo para a diretoria)."""
    member_service = current_app.config["SLR_MEMBER_SERVICE"]
    return jsonify({"members": member_service.list_members()}), 200


@members_bp.post("/export-email")
@require_board_key
def export_members_email():
    """Envia a listagem completa de cadastrados para o e-mail indicado pela diretoria."""
    payload = request.get_json(silent=True) or {}
    member_service = current_app.config["SLR_MEMBER_SERVICE"]
    target_email = str(payload.get("target_email", "")).strip() or None
    try:
        delivery = member_service.export_members_by_email(target_email=target_email)
    except MemberValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({"delivery": delivery}), 200


@members_bp.delete("/<int:member_id>")
@require_board_key
def remove_member(member_id: int):
    """Remove um corredor cadastrado (ação exclusiva do perfil Diretor)."""
    member_service = current_app.config["SLR_MEMBER_SERVICE"]
    removed = member_service.remove_member(member_id)
    if not removed:
        return jsonify({"error": "Corredor não encontrado para remoção."}), 404
    return jsonify({"message": "Corredor removido com sucesso."}), 200
