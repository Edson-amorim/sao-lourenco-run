# HANDOFF — São Lourenço Run

## Resumo do Projeto

O projeto **São Lourenço Run** reúne agora dois componentes integrados e testados com TDD no padrão BDD (Dado / Quando / Então):

1. **Aplicativo Android nativo** (`android/`): desenvolvido em Kotlin com Jetpack Compose, Material 3 e banco SQLite nativo (`SQLiteOpenHelper`), totalmente compatível com recursos nativos de acessibilidade do Android (TalkBack, Switch Access, Voice Access, tema claro/escuro e escalonamento de fonte do sistema).
2. **Sistema Web e API em Python** (`src/sao_lourenco_run/`): backend modular em Flask + SQLite com cadastro de corredores, mural de comunicados, disparo de e-mails e autenticação por perfil (Diretor ou Associado) permitindo nome de usuário, e-mail ou telefone + senha.

Localização do projeto: `C:\sao-lourenco-run`

## Requisitos Implementados (de `especificações do projeto.txt`)

1. **Aplicativo rodando no Android**: projeto Android nativo em `android/`, compilando APK instalável em `android/app/build/outputs/apk/debug/app-debug.apk`.
2. **Dois perfis distintos (Diretor e Associado)**:
   - **Diretor**: cadastra e remove associados (com diálogo de confirmação acessível e proteção contra remoção de conta de Diretor), publica comunicados oficiais, consulta a lista de associados e acessa o painel administrativo.
   - **Associado**: não cria nem remove contas; apenas faz login com as credenciais cadastradas pelo Diretor, consulta seus dados de corredor e lê os comunicados oficiais.
3. **Escolha obrigatória de perfil antes do login**:
   - Passo 1: o usuário escolhe Diretor ou Associado.
   - Passo 2: após escolher o perfil, informa nome de usuário, endereço de e-mail ou telefone (com normalização automática de máscara) e senha.
   - Contas pertencentes a outro perfil são recusadas com mensagem clara e opção de trocar de perfil.
4. **Acessibilidade nativa sem reinventar a roda**:
   - **Android**: usa componentes nativos do Material 3 e semântica nativa do Android (`heading()`, `selectableGroup()`, `Role.RadioButton`, `LiveRegionMode.Polite`, `PasswordVisualTransformation`, botões com altura mínima de 56dp, `KeyboardType` adequado e contraste do sistema).
   - **Web**: HTML5 semântico em `pt-BR` com `fieldset`/`legend`, `input type="radio"`, rótulos associados (`label for`), landmarks, skip link e regiões `aria-live="polite"`.
5. **Testes TDD no padrão BDD e Teste de Mesa**:
   - Testes BDD em Python: `tests/test_bdd_autenticacao_perfis.py` (18 testes BDD somados aos 29 testes existentes = 47 testes passando).
   - Testes BDD em Kotlin/Android: `android/app/src/test/java/br/com/saolourencorun/BddSelecaoPerfilELoginTest.kt` e `BddTesteDeMesaVerificacaoTest.kt` (17 testes passando).
   - Teste de Mesa acessível e linear: `TESTE_DE_MESA.md` (7 fluxos completos rastreados passo a passo e verificados por testes automatizados).

## Contas Iniciais de Demonstração

Tanto no app Android (SQLite local inicial) quanto no backend Python (configurável via `.env`):

1. **Perfil Diretor**:
   - Nome de usuário: `diretor.slr`
   - E-mail: `diretor@saolourencorun.org`
   - Telefone: `(35) 99999-0001`
   - Senha padrão: `Diretoria#2026`
2. **Perfil Associado (no app Android)**:
   - Nome de usuário: `maria.slr`
   - E-mail: `maria@saolourencorun.org`
   - Telefone: `(35) 99999-0002`
   - Senha padrão: `Associado#2026`
   - Novos associados são cadastrados exclusivamente pelo Diretor no Painel do Diretor (ou via `POST /api/auth/register` autenticado como Diretor).

## Comandos para Rodar Testes e Build

### Testes Python (43 testes)

```powershell
cd C:\sao-lourenco-run
python -m pytest
```

### Servidor Web Python

```powershell
cd C:\sao-lourenco-run
python run.py
```

Acesse `http://127.0.0.1:8000`.

### Testes BDD e Build do APK Android (13 testes)

```powershell
cd C:\sao-lourenco-run\android
.\gradlew.bat testDebugUnitTest assembleDebug --no-daemon
```

O APK gerado fica em: `C:\sao-lourenco-run\android\app\build\outputs\apk\debug\app-debug.apk`.

Para instalar em um celular Android conectado via USB com depuração ativa:

```powershell
adb install -r C:\sao-lourenco-run\android\app\build\outputs\apk\debug\app-debug.apk
```

## Próximos Passos Sugeridos

1. Instalar e testar o APK `app-debug.apk` com TalkBack no celular Android.
2. Conectar o aplicativo Android ao servidor Python publicado em nuvem (via HTTPS) para sincronização em tempo real entre dispositivos.
3. Configurar credenciais SMTP reais no arquivo `.env` para envio externo de e-mails.
