# HANDOFF — São Lourenço Run

## Resumo do Projeto

O projeto **São Lourenço Run** é um sistema web modular desenvolvido em Python com desenvolvimento orientado a testes (TDD) para gerenciar:

1. O cadastro de corredores do grupo São Lourenço Run.
2. O mural público de comunicados da diretoria.
3. O espaço exclusivo da diretoria para redigir, publicar e disparar comunicados para todos os e-mails cadastrados.
4. O envio de informações por e-mail em todo o fluxo: e-mail de boas-vindas ao novo corredor, aviso automático de novo cadastro para a diretoria, disparo em lote de comunicados (com filtro opcional por nível de corrida e e-mails extras) e envio da lista completa de cadastrados para um e-mail da diretoria.

Localização do projeto: `C:\sao-lourenco-run`

## Arquitetura por Módulos

Todo o código-fonte está organizado em `src/sao_lourenco_run/` dividido por responsabilidade:

1. `config.py`: carrega variáveis de ambiente e arquivo `.env` (porta, banco SQLite, chave da diretoria, modo de envio de e-mail e credenciais SMTP).
2. `storage/database.py`: inicializa e gerencia o banco SQLite com as tabelas `members`, `announcements` e `email_logs`.
3. `mailer/templates.py` e `mailer/service.py`: gera templates em texto simples e HTML em português, oferece provedor `SandboxEmailProvider` (simulação com histórico salvo em banco) e `SmtpEmailProvider` (envio real via SMTP com TLS ou SSL), além de disparo individual e em lote resistente a falhas parciais.
4. `members/models.py`, `members/repository.py` e `members/service.py`: valida dados de cadastro, impede e-mails duplicados, persiste corredores, dispara boas-vindas e aviso à diretoria e exporta a lista completa de cadastrados por e-mail.
5. `announcements/models.py`, `announcements/repository.py` e `announcements/service.py`: valida e salva comunicados da diretoria, dispara imediatamente ou sob demanda para todos os corredores que aceitaram receber e-mails (com filtro opcional por nível e e-mails extras) e registra a quantidade de destinatários alcançados.
6. `web/app.py`, `web/auth.py`, `web/routes_members.py`, `web/routes_announcements.py`, `web/templates/index.html`, `web/static/styles.css` e `web/static/app.js`: fornece a API REST em Flask, proteção da área da diretoria pelo cabeçalho `X-Board-Key` e interface web acessível para leitores de tela.

## Estado dos Testes (TDD)

Cada módulo foi construído seguindo o ciclo TDD (teste primeiro, falha verificada, implementação e validação).

Suíte atual em `tests/`:

- `tests/test_storage.py`: 4 testes de configuração e criação idempotente das tabelas SQLite.
- `tests/test_mailer.py`: 4 testes de templates, modo sandbox, envio em lote com falha parcial e provedor SMTP.
- `tests/test_members.py`: 8 testes de cadastro, duplicidade, validação, filtro de opt-in e exportação por e-mail.
- `tests/test_announcements.py`: 7 testes de publicação, disparo imediato, disparo posterior com filtros e validação.
- `tests/test_web_api.py`: 3 testes de integração ponta a ponta das rotas HTTP e controle de acesso da diretoria.
- `tests/test_accessibility_html.py`: 3 testes estruturais de acessibilidade (idioma `pt-BR`, skip link, landmarks, único `h1`, associação de `label` em todos os campos e regiões `aria-live`).

Total: 29 testes passando.

Comando para rodar todos os testes:

```powershell
cd C:\sao-lourenco-run
python -m pytest
```

## Como Executar o Sistema

1. Abra o terminal na pasta `C:\sao-lourenco-run`.
2. Execute:

```powershell
python run.py
```

3. Acesse no navegador o endereço `http://127.0.0.1:8000`.

## Acesso ao Espaço da Diretoria

- Por padrão, a chave de acesso da diretoria é `diretoria-slr-2026`.
- Para alterar a chave ou configurar envio real de e-mails, copie `.env.example` para `.env` na raiz do projeto e edite os valores desejados.

## Como Ativar o Envio Real de E-mails (SMTP)

Por padrão, o projeto inicia com `SLR_EMAIL_MODE=sandbox`, o que simula os envios e grava todo o histórico na tabela `email_logs` (visível no painel da diretoria) sem exigir senha de e-mail para testes locais.

Para disparar e-mails reais para as caixas de entrada:

1. Crie o arquivo `.env` a partir de `.env.example`.
2. Altere `SLR_EMAIL_MODE=smtp`.
3. Preencha `SLR_EMAIL_FROM`, `SLR_SMTP_HOST`, `SLR_SMTP_PORT`, `SLR_SMTP_USER` e `SLR_SMTP_PASSWORD` (no Gmail, utilize uma Senha de App).
4. Reinicie o servidor com `python run.py`.

## Recursos de Acessibilidade Implementados

- HTML semântico em `pt-BR` com link para pular ao conteúdo principal (`Pular para o conteúdo principal`).
- Landmarks claros (`header`, `nav`, `main`, `section`, `footer`) e hierarquia linear de títulos.
- Todos os campos de formulário possuem rótulo (`label`) explicitamente associado.
- Regiões dinâmicas com `role="status"` e `aria-live="polite"` para leitura automática de confirmações e mensagens de erro.
- Foco visível destacado para navegação por teclado e alto contraste visual.

## Próximos Passos Sugeridos

1. Configurar as credenciais SMTP reais no arquivo `.env` da diretoria para disparos externos.
2. Adicionar link de descadastro (opt-out) direto no rodapé dos e-mails enviados aos corredores.
3. Adicionar edição e exclusão de corredores ou comunicados pela diretoria.
4. Publicar a aplicação em um servidor web (como Render, Railway ou VPS com HTTPS) para acesso pelo celular dos corredores.
