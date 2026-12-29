"""Rotas HTTP de seleção de perfil, cadastro de associado, login e sessão."""

from __future__ import annotations

from flask import Blueprint, current_app, g, jsonify, request

from sao_lourenco_run.auth.service import (
    AuthValidationError,
    DirectorOnlyError,
    DuplicateAccountError,
    InvalidCredentialsError,
    ProfileMismatchError,
    ProfileRequiredError,
    UserNotFoundError,
)
from sao_lourenco_run.members.service import DuplicateMemberError, MemberValidationError
from sao_lourenco_run.web.auth import require_authenticated_user, require_board_key

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
@require_board_key
def register_associate():
    """Cadastra um novo associado (ação exclusiva do perfil Diretor)."""
    payload = request.get_json(silent=True) or {}
    auth_service = current_app.config["SLR_AUTH_SERVICE"]
    member_service = current_app.config["SLR_MEMBER_SERVICE"]

    try:
        user = auth_service.register_associate_by_director(
            actor_role="diretor",
            name=str(payload.get("name", "")),
            username=str(payload.get("username", "")),
            email=str(payload.get("email", "")),
            phone=str(payload.get("phone", "")),
            password=str(payload.get("password", "")),
            pace_level=str(payload.get("pace_level", "iniciante")),
        )
    except DirectorOnlyError as exc:
        return jsonify({"error": str(exc)}), 403
    except AuthValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except DuplicateAccountError as exc:
        return jsonify({"error": str(exc)}), 409

    # Sincroniza o novo associado na tabela de corredores para receber comunicados
    try:
        member_service.register_member(
            name=str(user["name"]),
            email=str(user["email"]),
            phone=str(user["phone"]),
            pace_level=str(user["pace_level"]),
            accepts_emails=bool(payload.get("accepts_emails", True)),
        )
    except (DuplicateMemberError, MemberValidationError):
        pass

    return jsonify({"user": user}), 201


@auth_bp.post("/login")
def login():
    """Autentica exigindo perfil escolhido previamente (diretor ou associado)."""
    payload = request.get_json(silent=True) or {}
    auth_service = current_app.config["SLR_AUTH_SERVICE"]

    try:
        result = auth_service.authenticate(
            selected_profile=str(payload.get("profile", "")),
            identifier=str(payload.get("identifier", "")),
            password=str(payload.get("password", "")),
        )
    except ProfileRequiredError as exc:
        return jsonify({"error": str(exc)}), 400
    except AuthValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except ProfileMismatchError as exc:
        return jsonify({"error": str(exc)}), 403
    except InvalidCredentialsError as exc:
        return jsonify({"error": str(exc)}), 401

    return jsonify(result), 200


@auth_bp.get("/me")
@require_authenticated_user
def me():
    """Retorna os dados públicos do usuário autenticado na sessão atual."""
    return jsonify({"user": g.current_user.to_public_dict()}), 200


@auth_bp.delete("/me")
@require_authenticated_user
def remove_own_director_account():
    """Permite ao Diretor remover a própria conta ao sair da diretoria, preservando todo o histórico."""
    auth_service = current_app.config["SLR_AUTH_SERVICE"]
    try:
        removed = auth_service.remove_user_by_director(
            actor_role=g.current_user.role,
            target_user_id=g.current_user.id,
        )
    except DirectorOnlyError as exc:
        return jsonify({"error": str(exc)}), 403
    except UserNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except AuthValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    return (
        jsonify(
            {
                "removed_user": removed,
                "history_preserved": True,
                "message": (
                    "Sua conta de diretor foi removida com sucesso. "
                    "Tudo o que você publicou e cadastrou antes de sair foi mantido."
                ),
            }
        ),
        200,
    )


@auth_bp.post("/directors")
@require_board_key
def register_director():
    """Cadastra um novo diretor (ação exclusiva do perfil Diretor)."""
    payload = request.get_json(silent=True) or {}
    auth_service = current_app.config["SLR_AUTH_SERVICE"]
    try:
        user = auth_service.register_director_by_director(
            actor_role="diretor",
            name=str(payload.get("name", "")),
            username=str(payload.get("username", "")),
            email=str(payload.get("email", "")),
            phone=str(payload.get("phone", "")),
            password=str(payload.get("password", "")),
            pace_level=str(payload.get("pace_level", "intermediario")),
        )
    except DirectorOnlyError as exc:
        return jsonify({"error": str(exc)}), 403
    except AuthValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except DuplicateAccountError as exc:
        return jsonify({"error": str(exc)}), 409

    return jsonify({"user": user}), 201


@auth_bp.get("/directors")
@require_board_key
def list_directors():
    """Lista os diretores ativos (ação exclusiva do perfil Diretor)."""
    auth_service = current_app.config["SLR_AUTH_SERVICE"]
    return (
        jsonify({"directors": auth_service.list_directors_by_director(actor_role="diretor")}),
        200,
    )


@auth_bp.post("/logout")
@require_authenticated_user
def logout():
    """Encerra a sessão removendo o token ativo."""
    auth_service = current_app.config["SLR_AUTH_SERVICE"]
    auth_service.logout(g.current_token)
    return jsonify({"message": "Sessão encerrada com sucesso."}), 200


@auth_bp.delete("/users/<int:user_id>")
@require_board_key
def remove_user(user_id: int):
    """Remove um associado ou um diretor (ação exclusiva do perfil Diretor, preservando histórico)."""
    auth_service = current_app.config["SLR_AUTH_SERVICE"]
    member_service = current_app.config["SLR_MEMBER_SERVICE"]
    try:
        removed = auth_service.remove_user_by_director(
            actor_role="diretor",
            target_user_id=user_id,
        )
    except DirectorOnlyError as exc:
        return jsonify({"error": str(exc)}), 403
    except UserNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except AuthValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    if removed["role"] == "associado":
        member_service.remove_member_by_email(str(removed["email"]))
    return jsonify({"removed_user": removed, "history_preserved": True}), 200
