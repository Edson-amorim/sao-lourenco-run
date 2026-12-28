"""Templates de e-mail em texto simples e HTML acessível para o São Lourenço Run."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from typing import Iterable, Mapping


PACE_LABELS = {
    "iniciante": "Iniciante",
    "intermediario": "Intermediário",
    "avancado": "Avançado",
}

CATEGORY_LABELS = {
    "treino": "Treino",
    "evento": "Evento",
    "aviso": "Aviso Importante",
    "geral": "Comunicado Geral",
}


@dataclass(frozen=True)
class RenderedEmail:
    """Conteúdo pronto de um e-mail (assunto, texto simples e HTML)."""

    subject: str
    text_body: str
    html_body: str


def _wrap_html(title: str, content_html: str) -> str:
    """Envolve o corpo HTML em um layout simples, acessível e limpo."""
    safe_title = escape(title)
    return (
        "<!DOCTYPE html>"
        '<html lang="pt-BR">'
        "<head><meta charset=\"utf-8\"><title>"
        f"{safe_title}</title></head>"
        '<body style="font-family: Arial, sans-serif; color: #111827; line-height: 1.6;">'
        "<main>"
        f"<h1>{safe_title}</h1>"
        f"{content_html}"
        "<hr>"
        "<p>Grupo de Corrida São Lourenço Run</p>"
        "</main>"
        "</body></html>"
    )


def render_welcome_email(name: str, pace_level: str) -> RenderedEmail:
    """Gera o e-mail de confirmação e boas-vindas ao corredor recém-cadastrado."""
    pace_label = PACE_LABELS.get(pace_level, pace_level)
    subject = "Bem-vindo(a) ao grupo São Lourenço Run"
    text_body = (
        f"Olá, {name}!\n\n"
        "Seu cadastro no grupo São Lourenço Run foi confirmado com sucesso.\n"
        f"Nível informado: {pace_label}.\n\n"
        "Você passará a receber os comunicados oficiais da diretoria sobre treinos, "
        "eventos e avisos do grupo neste endereço de e-mail.\n\n"
        "Bons treinos!\n"
        "Diretoria São Lourenço Run"
    )
    html_body = _wrap_html(
        subject,
        f"<p>Olá, <strong>{escape(name)}</strong>!</p>"
        "<p>Seu cadastro no grupo <strong>São Lourenço Run</strong> foi confirmado com sucesso.</p>"
        f"<p>Nível informado: {escape(pace_label)}.</p>"
        "<p>Você passará a receber os comunicados oficiais da diretoria sobre treinos, "
        "eventos e avisos do grupo neste endereço de e-mail.</p>"
        "<p>Bons treinos!<br>Diretoria São Lourenço Run</p>",
    )
    return RenderedEmail(subject=subject, text_body=text_body, html_body=html_body)


def render_board_new_member_email(
    name: str,
    email: str,
    phone: str,
    pace_level: str,
    accepts_emails: bool,
) -> RenderedEmail:
    """Gera o aviso de novo cadastro enviado para o e-mail da diretoria."""
    pace_label = PACE_LABELS.get(pace_level, pace_level)
    phone_text = phone or "Não informado"
    consent_text = "Sim" if accepts_emails else "Não"
    subject = f"Novo cadastro no São Lourenço Run: {name}"
    text_body = (
        "Um novo corredor realizou cadastro na página do São Lourenço Run.\n\n"
        f"Nome: {name}\n"
        f"E-mail: {email}\n"
        f"Telefone: {phone_text}\n"
        f"Nível: {pace_label}\n"
        f"Aceita comunicados por e-mail: {consent_text}\n"
    )
    html_body = _wrap_html(
        subject,
        "<p>Um novo corredor realizou cadastro na página do São Lourenço Run.</p>"
        "<ul>"
        f"<li><strong>Nome:</strong> {escape(name)}</li>"
        f"<li><strong>E-mail:</strong> {escape(email)}</li>"
        f"<li><strong>Telefone:</strong> {escape(phone_text)}</li>"
        f"<li><strong>Nível:</strong> {escape(pace_label)}</li>"
        f"<li><strong>Aceita comunicados por e-mail:</strong> {consent_text}</li>"
        "</ul>",
    )
    return RenderedEmail(subject=subject, text_body=text_body, html_body=html_body)


def render_announcement_email(
    title: str,
    body: str,
    author: str,
    category: str,
) -> RenderedEmail:
    """Gera o e-mail oficial de um comunicado da diretoria."""
    category_label = CATEGORY_LABELS.get(category, category)
    subject = f"[São Lourenço Run - {category_label}] {title}"
    text_body = (
        f"Comunicado da Diretoria ({category_label})\n"
        f"Título: {title}\n"
        f"Responsável: {author}\n\n"
        f"{body}\n\n"
        "Atenciosamente,\n"
        "Diretoria São Lourenço Run"
    )
    paragraphs = "".join(
        f"<p>{escape(line)}</p>" for line in body.splitlines() if line.strip()
    )
    html_body = _wrap_html(
        title,
        f"<p><strong>Categoria:</strong> {escape(category_label)}<br>"
        f"<strong>Responsável:</strong> {escape(author)}</p>"
        f"{paragraphs}"
        "<p>Atenciosamente,<br>Diretoria São Lourenço Run</p>",
    )
    return RenderedEmail(subject=subject, text_body=text_body, html_body=html_body)


def render_members_report_email(members: Iterable[Mapping[str, object]]) -> RenderedEmail:
    """Gera um e-mail com a listagem de corredores cadastrados para a diretoria."""
    member_list = list(members)
    subject = f"Lista de cadastrados - São Lourenço Run ({len(member_list)} corredores)"

    if not member_list:
        text_body = "Ainda não há corredores cadastrados no São Lourenço Run."
        html_body = _wrap_html(subject, f"<p>{text_body}</p>")
        return RenderedEmail(subject=subject, text_body=text_body, html_body=html_body)

    lines = [
        f"Total de corredores cadastrados: {len(member_list)}",
        "",
    ]
    items_html = []
    for index, member in enumerate(member_list, start=1):
        name = str(member.get("name", ""))
        email = str(member.get("email", ""))
        phone = str(member.get("phone", "") or "Não informado")
        pace_raw = str(member.get("pace_level", "iniciante"))
        pace = PACE_LABELS.get(pace_raw, pace_raw)
        accepts = "Sim" if member.get("accepts_emails") else "Não"
        lines.append(
            f"{index}. {name} | E-mail: {email} | Telefone: {phone} | "
            f"Nível: {pace} | Recebe e-mails: {accepts}"
        )
        items_html.append(
            "<li>"
            f"<strong>{escape(name)}</strong> — {escape(email)} "
            f"(Telefone: {escape(phone)}, Nível: {escape(pace)}, "
            f"Recebe e-mails: {accepts})"
            "</li>"
        )

    text_body = "\n".join(lines)
    html_body = _wrap_html(
        subject,
        f"<p>Total de corredores cadastrados: <strong>{len(member_list)}</strong></p>"
        f"<ol>{''.join(items_html)}</ol>",
    )
    return RenderedEmail(subject=subject, text_body=text_body, html_body=html_body)
