"use strict";

const PACE_LABELS = {
  iniciante: "Iniciante",
  intermediario: "Intermediário",
  avancado: "Avançado",
};

const CATEGORY_LABELS = {
  geral: "Comunicado geral",
  treino: "Treino",
  evento: "Evento",
  aviso: "Aviso importante",
};

function formatDate(isoString) {
  if (!isoString) {
    return "Ainda não enviado por e-mail";
  }
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return isoString;
  }
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(date);
}

function setFeedback(elementId, message, isError = false) {
  const box = document.getElementById(elementId);
  if (!box) return;
  box.textContent = message;
  box.className = `feedback ${isError ? "error" : "success"}`;
}

function getBoardKey() {
  const input = document.getElementById("diretoria-chave");
  return input ? input.value.trim() : "";
}

async function apiRequest(url, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  const response = await fetch(url, { ...options, headers });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || "Não foi possível concluir a operação.");
  }
  return data;
}

async function loadSummary() {
  try {
    const data = await apiRequest("/api/health", { method: "GET" });
    document.getElementById("resumo-corredores").textContent = String(
      data.members_count ?? 0
    );
    document.getElementById("resumo-comunicados").textContent = String(
      data.announcements_count ?? 0
    );
  } catch (err) {
    console.error("Erro ao carregar resumo:", err);
  }
}

async function loadAnnouncements() {
  const container = document.getElementById("lista-comunicados");
  try {
    const data = await apiRequest("/api/announcements", { method: "GET" });
    const items = data.announcements || [];
    container.innerHTML = "";

    if (items.length === 0) {
      const empty = document.createElement("p");
      empty.textContent = "Nenhum comunicado publicado pela diretoria até o momento.";
      container.appendChild(empty);
      return;
    }

    const list = document.createElement("ul");
    list.className = "announcement-list";

    for (const item of items) {
      const li = document.createElement("li");
      li.className = "announcement-item";

      const article = document.createElement("article");

      const title = document.createElement("h4");
      title.textContent = item.title;
      article.appendChild(title);

      const meta = document.createElement("p");
      meta.className = "meta-text";
      const category = CATEGORY_LABELS[item.category] || item.category;
      const sentInfo = item.sent_at
        ? `Enviado por e-mail em ${formatDate(item.sent_at)} para ${item.recipient_count} destinatário(s).`
        : "Publicado no mural (ainda não disparado por e-mail).";
      meta.textContent = `Categoria: ${category} | Responsável: ${item.author} | Publicado em: ${formatDate(item.created_at)}. ${sentInfo}`;
      article.appendChild(meta);

      const body = document.createElement("p");
      body.textContent = item.body;
      article.appendChild(body);

      const resendBtn = document.createElement("button");
      resendBtn.type = "button";
      resendBtn.className = "btn-secondary";
      resendBtn.textContent = `Reenviar "${item.title}" para os e-mails cadastrados`;
      resendBtn.addEventListener("click", () => handleResendAnnouncement(item.id, item.title));
      article.appendChild(resendBtn);

      li.appendChild(article);
      list.appendChild(li);
    }

    container.appendChild(list);
  } catch (err) {
    container.textContent = `Erro ao carregar comunicados: ${err.message}`;
  }
}

async function handleResendAnnouncement(announcementId, title) {
  const key = getBoardKey();
  if (!key) {
    setFeedback(
      "feedback-diretoria",
      "Informe a chave de acesso da diretoria antes de reenviar um comunicado por e-mail.",
      true
    );
    document.getElementById("diretoria-chave").focus();
    return;
  }

  try {
    const data = await apiRequest(`/api/announcements/${announcementId}/send`, {
      method: "POST",
      headers: { "X-Board-Key": key },
      body: JSON.stringify({}),
    });
    const dispatch = data.dispatch || {};
    setFeedback(
      "feedback-diretoria",
      `Comunicado "${title}" disparado para ${dispatch.sent || 0} de ${dispatch.total || 0} e-mail(s).`
    );
    await Promise.all([loadAnnouncements(), loadBoardDashboard(true)]);
  } catch (err) {
    setFeedback("feedback-diretoria", err.message, true);
  }
}

async function handleMemberRegistration(event) {
  event.preventDefault();
  const form = event.currentTarget;

  const payload = {
    name: form.elements.name.value,
    email: form.elements.email.value,
    phone: form.elements.phone.value,
    pace_level: form.elements.pace_level.value,
    accepts_emails: form.elements.accepts_emails.checked,
  };

  try {
    const data = await apiRequest("/api/members", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    const member = data.member;
    const statusEmail = data.welcome_email ? data.welcome_email.status : "registrado";
    setFeedback(
      "feedback-cadastro",
      `Cadastro concluído para ${member.name} (${member.email}). E-mail de boas-vindas com status: ${statusEmail}.`
    );
    form.reset();
    form.elements.accepts_emails.checked = true;
    await loadSummary();
    if (getBoardKey()) {
      await loadBoardDashboard(true);
    }
  } catch (err) {
    setFeedback("feedback-cadastro", err.message, true);
  }
}

async function handleAnnouncementSubmit(event) {
  event.preventDefault();
  const key = getBoardKey();
  if (!key) {
    setFeedback(
      "feedback-diretoria",
      "Informe a chave de acesso da diretoria para publicar ou enviar comunicados.",
      true
    );
    document.getElementById("diretoria-chave").focus();
    return;
  }

  const form = event.currentTarget;
  const payload = {
    title: form.elements.title.value,
    category: form.elements.category.value,
    author: form.elements.author.value,
    target_pace_level: form.elements.target_pace_level.value,
    extra_recipients: form.elements.extra_recipients.value,
    body: form.elements.body.value,
    send_immediately: form.elements.send_immediately.checked,
  };

  try {
    const data = await apiRequest("/api/announcements", {
      method: "POST",
      headers: { "X-Board-Key": key },
      body: JSON.stringify(payload),
    });

    if (data.dispatch) {
      setFeedback(
        "feedback-diretoria",
        `Comunicado "${data.announcement.title}" publicado e disparado para ${data.dispatch.sent} de ${data.dispatch.total} e-mail(s).`
      );
    } else {
      setFeedback(
        "feedback-diretoria",
        `Comunicado "${data.announcement.title}" publicado no mural sem envio imediato.`
      );
    }

    form.reset();
    form.elements.send_immediately.checked = true;
    await Promise.all([loadSummary(), loadAnnouncements(), loadBoardDashboard(true)]);
  } catch (err) {
    setFeedback("feedback-diretoria", err.message, true);
  }
}

async function handleExportMembersEmail(event) {
  event.preventDefault();
  const key = getBoardKey();
  if (!key) {
    setFeedback(
      "feedback-diretoria",
      "Informe a chave de acesso da diretoria para enviar a lista de cadastrados por e-mail.",
      true
    );
    document.getElementById("diretoria-chave").focus();
    return;
  }

  const form = event.currentTarget;
  const targetEmail = form.elements.target_email.value.trim();

  try {
    const data = await apiRequest("/api/members/export-email", {
      method: "POST",
      headers: { "X-Board-Key": key },
      body: JSON.stringify({ target_email: targetEmail }),
    });
    const delivery = data.delivery;
    setFeedback(
      "feedback-diretoria",
      `Lista de cadastrados encaminhada para ${delivery.recipient_email} (status: ${delivery.status}).`
    );
    await loadBoardDashboard(true);
  } catch (err) {
    setFeedback("feedback-diretoria", err.message, true);
  }
}

async function loadBoardDashboard(silentSuccess = false) {
  const key = getBoardKey();
  if (!key) {
    setFeedback(
      "feedback-diretoria",
      "Digite a chave de acesso da diretoria para carregar os dados.",
      true
    );
    return;
  }

  const headers = { "X-Board-Key": key };
  const membersContainer = document.getElementById("lista-membros-diretoria");
  const emailsContainer = document.getElementById("lista-historico-emails");

  try {
    const [membersData, emailsData] = await Promise.all([
      apiRequest("/api/members", { method: "GET", headers }),
      apiRequest("/api/emails", { method: "GET", headers }),
    ]);

    renderMembersList(membersContainer, membersData.members || []);
    renderEmailLogs(emailsContainer, emailsData.emails || []);

    if (!silentSuccess) {
      setFeedback(
        "feedback-diretoria",
        `Painel da diretoria carregado: ${(membersData.members || []).length} corredor(es) cadastrado(s) e ${(emailsData.emails || []).length} registro(s) de e-mail.`
      );
    }
  } catch (err) {
    setFeedback("feedback-diretoria", err.message, true);
  }
}

function renderMembersList(container, members) {
  container.innerHTML = "";
  if (members.length === 0) {
    const empty = document.createElement("p");
    empty.textContent = "Ainda não há corredores cadastrados.";
    container.appendChild(empty);
    return;
  }

  const list = document.createElement("ul");
  list.className = "records-list";
  for (const member of members) {
    const li = document.createElement("li");
    li.className = "record-item";
    const pace = PACE_LABELS[member.pace_level] || member.pace_level;
    const consent = member.accepts_emails ? "Aceita e-mails" : "Não recebe comunicados";
    const phone = member.phone || "Não informado";
    li.textContent = `${member.name} — E-mail: ${member.email} — Telefone: ${phone} — Nível: ${pace} — ${consent}`;
    list.appendChild(li);
  }
  container.appendChild(list);
}

function renderEmailLogs(container, emails) {
  container.innerHTML = "";
  if (emails.length === 0) {
    const empty = document.createElement("p");
    empty.textContent = "Nenhum e-mail enviado ou simulado até o momento.";
    container.appendChild(empty);
    return;
  }

  const list = document.createElement("ul");
  list.className = "records-list";
  for (const log of emails) {
    const li = document.createElement("li");
    li.className = "record-item";
    const errorSuffix = log.error_message ? ` — Detalhe do erro: ${log.error_message}` : "";
    li.textContent = `${formatDate(log.created_at)} — Para: ${log.recipient_email} — Assunto: ${log.subject} — Tipo: ${log.kind} — Status: ${log.status}${errorSuffix}`;
    list.appendChild(li);
  }
  container.appendChild(list);
}

document.addEventListener("DOMContentLoaded", () => {
  document
    .getElementById("form-cadastro")
    .addEventListener("submit", handleMemberRegistration);
  document
    .getElementById("form-comunicado")
    .addEventListener("submit", handleAnnouncementSubmit);
  document
    .getElementById("form-exportar-email")
    .addEventListener("submit", handleExportMembersEmail);
  document
    .getElementById("btn-carregar-diretoria")
    .addEventListener("click", () => loadBoardDashboard(false));
  document
    .getElementById("btn-atualizar-mural")
    .addEventListener("click", () => {
      loadAnnouncements();
      loadSummary();
    });

  loadSummary();
  loadAnnouncements();
});
