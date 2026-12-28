"""Testes TDD de acessibilidade estrutural da página web do São Lourenço Run."""

from bs4 import BeautifulSoup

from sao_lourenco_run.config import AppConfig
from sao_lourenco_run.web.app import create_app


def _get_soup(tmp_path):
    app = create_app(config=AppConfig(db_path=tmp_path / "a11y.db"))
    app.config["TESTING"] = True
    html = app.test_client().get("/").get_data(as_text=True)
    return BeautifulSoup(html, "html.parser")


def test_pagina_possui_idioma_landmarks_e_skip_link(tmp_path):
    """A página deve declarar pt-BR, ter skip link, landmarks principais e um único h1."""
    soup = _get_soup(tmp_path)

    html_tag = soup.find("html")
    assert html_tag is not None
    assert html_tag.get("lang") == "pt-BR"

    skip_link = soup.find("a", attrs={"href": "#conteudo-principal"})
    assert skip_link is not None
    assert "conteúdo principal" in skip_link.get_text(strip=True).lower()

    assert soup.find("header") is not None
    assert soup.find("nav") is not None
    main = soup.find("main", id="conteudo-principal")
    assert main is not None
    assert soup.find("footer") is not None

    h1_tags = soup.find_all("h1")
    assert len(h1_tags) == 1
    assert "São Lourenço Run" in h1_tags[0].get_text(strip=True)


def test_todos_os_campos_de_formulario_possuem_label_associado(tmp_path):
    """Cada input, select e textarea visível deve ter um label associado por atributo for."""
    soup = _get_soup(tmp_path)
    labels_for = {label.get("for") for label in soup.find_all("label") if label.get("for")}

    fields = soup.find_all(["input", "select", "textarea"])
    assert len(fields) >= 10

    for field in fields:
        if field.get("type") in {"hidden", "submit", "button"}:
            continue
        field_id = field.get("id")
        assert field_id, f"Campo sem id: {field}"
        assert field_id in labels_for, f"Campo '{field_id}' sem <label for='{field_id}'>"


def test_pagina_possui_regioes_live_para_leitor_de_tela(tmp_path):
    """A página deve anunciar resultados de cadastro e comunicados via aria-live."""
    soup = _get_soup(tmp_path)
    live_regions = soup.find_all(attrs={"aria-live": True})
    assert len(live_regions) >= 2
