"""Autenticação e autorização da diretoria (Bearer token de Diretor ou X-Board-Key)."""

from __future__ import annotations

import hmac
from functools import wraps

from flask import current_app, g, jsonify, request


def extract_bearer_token() -> str:
    """Extrai o token Bearer do cabeçalho Authorization, se presente."""
    auth_header = request.headers.get("Authorization", "").strip()
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()
    return ""


def require_authenticated_user(view_func):
    """Exige sessão autenticada válida (Diretor ou Associado) via Authorization: Bearer."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        token = extract_bearer_token()
        auth_service = current_app.config["SLR_AUTH_SERVICE"]
        user = auth_service.get_user_by_token(token)
        if user is None:
            return (
                jsonify(
                    {
                        "error": (
                            "Sessão não autenticada ou expirada. Escolha seu perfil e faça login novamente."
                        )
                    }
                ),
                401,
            )
        g.current_user = user
        g.current_token = token
        return view_func(*args, **kwargs)

    return wrapped


def require_board_key(view_func):
    """Protege rotas exclusivas da diretoria aceitando token de Diretor ou X-Board-Key."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        token = extract_bearer_token()
        if token:
            auth_service = current_app.config["SLR_AUTH_SERVICE"]
            user = auth_service.get_user_by_token(token)
            if user is None:
                return (
                    jsonify(
                        {
                            "error": (
                                "Sessão inválida ou expirada. Faça login novamente no perfil Diretor."
                            )
                        }
                    ),
                    401,
                )
            if user.role != "diretor":
                return (
                    jsonify(
                        {
                            "error": (
                                "Ação permitida apenas para o perfil Diretor. "
                                "Seu acesso atual é de Associado."
                            )
                        }
                    ),
                    403,
                )
            g.current_user = user
            g.current_token = token
            return view_func(*args, **kwargs)

        expected = current_app.config["SLR_CONFIG"].board_access_key
        provided = request.headers.get("X-Board-Key", "")
        if not provided or not hmac.compare_digest(provided, expected):
            return (
                jsonify(
                    {
                        "error": (
                            "Acesso restrito à diretoria. Entre com o perfil Diretor ou "
                            "informe a chave de acesso correta."
                        )
                    }
                ),
                401,
            )
        return view_func(*args, **kwargs)

    return wrapped
