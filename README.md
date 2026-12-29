# São Lourenço Run

Sistema acessível com aplicativo Android nativo (Kotlin + Jetpack Compose) e backend/web em Python (Flask + SQLite) para o grupo **São Lourenço Run**.

## Principais Recursos

- Escolha obrigatória de perfil (**Diretor** ou **Associado**) antes do login.
- Login aceitando **nome de usuário**, **e-mail** ou **telefone** junto com senha.
- Compatibilidade nativa com ferramentas de acessibilidade do sistema (TalkBack no Android e leitores de tela na Web).
- Testes TDD no padrão BDD em Python e Kotlin, além de Teste de Mesa documentado em `TESTE_DE_MESA.md`.

## Execução Rápida

### Backend e Interface Web (Python)

```powershell
cd C:\sao-lourenco-run
python -m pytest
python run.py
```

### Aplicativo Android (Kotlin + Compose)

```powershell
cd C:\sao-lourenco-run\android
.\gradlew.bat testDebugUnitTest assembleDebug --no-daemon
```

Para arquitetura completa, contas iniciais, SMTP e instalação do APK, consulte `HANDOFF.md` e `TESTE_DE_MESA.md`.
