"""Ponto de entrada para executar o servidor web do São Lourenço Run."""

from __future__ import annotations

import sys
from pathlib import Path

# Garante o carregamento do pacote em src/ mesmo sem instalação prévia em modo editável
SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from sao_lourenco_run.config import AppConfig  # noqa: E402
from sao_lourenco_run.web.app import create_app  # noqa: E402


def main() -> None:
    """Carrega a configuração e inicia o servidor Flask."""
    config = AppConfig.from_env()
    app = create_app(config=config)
    print(
        f"São Lourenço Run ativo em http://{config.host}:{config.port} "
        f"(modo de e-mail: {config.email_mode})"
    )
    app.run(host=config.host, port=config.port, debug=False)


if __name__ == "__main__":
    main()
