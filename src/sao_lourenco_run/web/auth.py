"""Autenticação simples da área da diretoria via cabeçalho X-Board-Key."""

from __future__ import annotations

import hmac
from functools import wraps

from flask import current_app, jsonify, request


def require_board_key(view_func):
    """Protege rotas exclusivas da diretoria validando X-Board-Key."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        expected = current_app.config["SLR_CONFIG"].board_access_key
        provided = request.headers.get("X-Board-Key", "")
        if not provided or not hmac.compare_digest(provided, expected):
            return (
                jsonify(
                    {
                        "error": (
                            "Acesso restrito à diretoria. Informe a chave de acesso "
                            "correta no espaço da diretoria."
                        )
                    }
                ),
                401,
            )
        return view_func(*args, **kwargs)

    return wrapped
