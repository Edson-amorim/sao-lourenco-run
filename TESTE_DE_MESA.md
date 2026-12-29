# Teste de Mesa — São Lourenço Run (Android e Backend Python)

Este documento apresenta o **Teste de Mesa** (rastreamento manual passo a passo de variáveis, decisões e saídas) para os fluxos obrigatórios definidos nas especificações do projeto:

1. Escolha obrigatória do perfil (Diretor ou Associado) antes do login.
2. Autenticação permitindo nome de usuário, endereço de e-mail ou telefone, acompanhados de senha.
3. Cadastro de novo associado feito exclusivamente pelo perfil Diretor (associado não cria conta), com normalização de telefone e validação de dados.
4. Separação de permissões entre Diretor e Associado.
5. Troca de perfil e tratamento acessível de erros para leitores de tela (TalkBack no Android e leitores de tela na Web).

O formato deste teste de mesa foi organizado em passos numerados e listas simples para leitura linear confortável em leitores de tela. Todos os seis fluxos abaixo possuem verificação automatizada correspondente em `android/app/src/test/java/br/com/saolourencorun/BddTesteDeMesaVerificacaoTest.kt` e `tests/test_bdd_autenticacao_perfis.py`.

## Variáveis Monitoradas no Teste de Mesa

- `perfilSelecionado`: perfil escolhido antes do login (`nulo`, `DIRETOR` ou `ASSOCIADO`).
- `identificadorEntrada`: texto informado pelo usuário (nome de usuário, e-mail ou telefone).
- `tipoIdentificador`: classificação detectada pelo algoritmo (`NOME_USUARIO`, `EMAIL` ou `TELEFONE`).
- `identificadorNormalizado`: valor pronto para consulta no banco (minúsculas para usuário/e-mail ou apenas dígitos para telefone).
- `contaEncontrada`: registro localizado no repositório (`nulo` ou conta com `perfil` e `senhaHash`).
- `senhaValida`: resultado booleano da comparação criptográfica PBKDF2-HMAC-SHA256 em tempo constante.
- `sessaoAtual`: sessão autenticada (`nula` ou ativa com usuário e perfil).
- `resultado`: código de retorno (`SUCESSO` ou código de erro) e mensagem anunciada ao leitor de tela.

## Fluxo 1: Escolha do Perfil Diretor e Login por E-mail (Caminho Feliz)

Cenário BDD: Dado que o usuário escolheu o perfil Diretor antes do login, quando informa o e-mail e a senha corretos, então o sistema libera o Painel do Diretor.

1. Estado inicial da aplicação:
   - `perfilSelecionado` = `nulo`
   - `sessaoAtual` = `nula`
   - Tela exibida: Passo 1 (Escolha de perfil). Botão de avançar desabilitado.
2. Usuário escolhe a opção "Perfil Diretor":
   - `perfilSelecionado` passa a ser `DIRETOR`.
   - Saída anunciada: "Perfil Diretor selecionado. Agora informe seu nome de usuário, e-mail ou telefone e a senha para entrar."
   - Usuário avança para a tela Passo 2 (Login).
3. Usuário informa `identificadorEntrada` = `"diretor@saolourencorun.org"` e `senha` = `"Diretoria#2026"`:
   - Decisão 1 (`perfilSelecionado != nulo`): verdadeiro (`DIRETOR`).
   - Classificação: contém `@`, logo `tipoIdentificador` = `EMAIL` e `identificadorNormalizado` = `"diretor@saolourencorun.org"`.
   - Consulta no banco por e-mail: `contaEncontrada` = conta `diretor.slr` (perfil `DIRETOR`).
   - Verificação de senha: `senhaValida` = verdadeiro.
   - Decisão 2 (`contaEncontrada.perfil == perfilSelecionado`): verdadeiro (`DIRETOR == DIRETOR`).
   - `sessaoAtual` passa a ser ativa para `diretor.slr` no perfil `DIRETOR`.
   - `resultado` = `SUCESSO`. Tela aberta: Painel do Diretor.

## Fluxo 2: Tentativa de Login sem Escolher Perfil Antes (Bloqueio Obrigatório)

Cenário BDD: Dado que nenhum perfil foi escolhido, quando o sistema recebe uma tentativa de login mesmo com usuário e senha válidos, então o acesso é bloqueado.

1. Estado inicial:
   - `perfilSelecionado` = `nulo`
   - `sessaoAtual` = `nula`
2. Chamada de login com `identificadorEntrada` = `"diretor.slr"` e `senha` = `"Diretoria#2026"`:
   - Decisão 1 (`perfilSelecionado != nulo`): falso.
   - Execução interrompida antes de consultar o banco ou validar senha.
   - `sessaoAtual` permanece `nula`.
   - `resultado` = `ERRO (PERFIL_NAO_SELECIONADO)`.
   - Mensagem anunciada: "Antes do login, escolha o perfil Diretor ou Associado."

## Fluxo 3: Cadastro de Associado Exclusivamente pelo Diretor e Login por Telefone Formatado

Cenário BDD: Dado que o cadastro sem perfil Diretor é bloqueado, quando o Diretor autentica e cadastra um associado com telefone contendo máscara, e depois esse associado entra pelo perfil Associado usando o telefone formatado, então o sistema normaliza o telefone e conclui o login.

1. Tentativa sem autenticação de Diretor (autocadastro bloqueado):
   - `sessaoAtual` = `nula`.
   - Decisão de autorização (`sessaoAtual != nula && sessaoAtual.perfilSelecionado == DIRETOR`): falso.
   - `resultado` = `ERRO (NAO_AUTORIZADO)` (HTTP 401 na API Python).
   - Mensagem anunciada: "Apenas o perfil Diretor pode cadastrar novos associados. Faça login como Diretor."
2. Diretor autentica e cadastra o associado:
   - Diretor escolhe `perfilSelecionado` = `DIRETOR` e autentica com `diretor.slr` / `Diretoria#2026`.
   - Entradas informadas pelo Diretor: nome `"Pedro Henrique"`, usuário `"pedro.run"`, e-mail `"pedro@exemplo.com"`, telefone `"(35) 99988-7766"`, senha `"Corrida#2026"`, nível `INTERMEDIARIO`.
   - Normalização do telefone: `"(35) 99988-7766"` gera `"35999887766"` (11 dígitos, dentro da faixa válida de 10 a 13 dígitos).
   - Verificação de unicidade: usuário, e-mail e telefone livres.
   - Hash da senha gerado via PBKDF2-HMAC-SHA256 com salt aleatório.
   - Registro salvo com `perfil` = `ASSOCIADO`. `resultado` = `SUCESSO`.
3. Diretor encerra a sessão e associado escolhe perfil antes do login:
   - Diretor aciona sair (`sessaoAtual` = `nula`, `perfilSelecionado` = `nulo`).
   - Associado escolhe `perfilSelecionado` = `ASSOCIADO`.
4. Tentativa de login com `identificadorEntrada` = `"(35) 99988-7766"` e `senha` = `"Corrida#2026"`:
   - Decisão 1 (`perfilSelecionado != nulo`): verdadeiro (`ASSOCIADO`).
   - Classificação: não contém `@`, possui apenas caracteres válidos de telefone e 11 dígitos, logo `tipoIdentificador` = `TELEFONE` e `identificadorNormalizado` = `"35999887766"`.
   - Consulta por telefone: `contaEncontrada` = `pedro.run` (perfil `ASSOCIADO`).
   - Verificação de senha: `senhaValida` = verdadeiro.
   - Decisão 2 (`contaEncontrada.perfil == perfilSelecionado`): verdadeiro (`ASSOCIADO == ASSOCIADO`).
   - `sessaoAtual` ativa para `pedro.run`. `resultado` = `SUCESSO`.

## Fluxo 4: Login de Associado por Nome de Usuário e Bloqueio de Ações do Diretor

Cenário BDD: Dado um associado autenticado por nome de usuário, quando tenta publicar um comunicado oficial ou cadastrar outro associado, então o sistema bloqueia ambas as operações por falta de permissão.

1. Escolha de perfil:
   - `perfilSelecionado` = `ASSOCIADO`.
2. Login com `identificadorEntrada` = `"maria.slr"` e `senha` = `"Associado#2026"`:
   - Classificação: não contém `@` e não é numérico de telefone, logo `tipoIdentificador` = `NOME_USUARIO` e `identificadorNormalizado` = `"maria.slr"`.
   - Consulta por nome de usuário: `contaEncontrada` = `maria.slr` (`ASSOCIADO`).
   - `senhaValida` = verdadeiro; `perfil` compatível.
   - `sessaoAtual` ativa no perfil `ASSOCIADO`.
3. Tentativa de publicar comunicado oficial ou cadastrar novo associado:
   - Decisão de autorização (`sessaoAtual.perfilSelecionado == DIRETOR`): falso (`ASSOCIADO != DIRETOR`).
   - Operações bloqueadas sem gravar nada no banco.
   - `resultado` = `ERRO (NAO_AUTORIZADO)` (HTTP 403 na API Python).
   - Mensagens anunciadas: "Apenas o perfil Diretor pode publicar comunicados oficiais." e "Apenas o perfil Diretor pode cadastrar novos associados. Associados não criam conta."

## Fluxo 5: Conta de Associado Tentando Entrar pelo Perfil Diretor (Perfil Incompatível)

Cenário BDD: Dado que o usuário escolheu o perfil Diretor, quando informa e-mail e senha válidos de um Associado, então o sistema recusa o acesso informando que a conta pertence a outro perfil.

1. Escolha de perfil:
   - `perfilSelecionado` = `DIRETOR`.
2. Login com `identificadorEntrada` = `"maria@saolourencorun.org"` e `senha` = `"Associado#2026"`:
   - `tipoIdentificador` = `EMAIL`, `contaEncontrada` = `maria.slr` (`ASSOCIADO`), `senhaValida` = verdadeiro.
   - Decisão de compatibilidade (`contaEncontrada.perfil == perfilSelecionado`): falso (`ASSOCIADO != DIRETOR`).
   - `sessaoAtual` permanece `nula`.
   - `resultado` = `ERRO (PERFIL_INCOMPATIVEL)` (HTTP 403 na API Python).
   - Mensagem anunciada: "Esta conta pertence ao perfil Associado, não ao perfil Diretor. Volte e escolha o perfil correto."

## Fluxo 6: Troca de Perfil Antes do Login e Senha Incorreta

Cenário BDD: Dado que o usuário escolheu Diretor, decidiu trocar para Associado e digitou a senha errada, então a troca limpa o estado anterior e a senha incorreta retorna erro sem abrir sessão.

1. Seleção inicial:
   - `perfilSelecionado` = `DIRETOR`.
2. Usuário aciona "Voltar e trocar perfil":
   - `perfilSelecionado` volta para `nulo` e `sessaoAtual` permanece `nula`.
   - Tela retorna ao Passo 1 (Escolha de perfil).
3. Usuário seleciona `ASSOCIADO` e informa `identificadorEntrada` = `"maria.slr"` com `senha` = `"SenhaIncorreta"`:
   - `tipoIdentificador` = `NOME_USUARIO`, `contaEncontrada` = `maria.slr`.
   - Verificação de senha: `senhaValida` = falso.
   - `sessaoAtual` permanece `nula`.
   - `resultado` = `ERRO (CREDENCIAIS_INVALIDAS)` (HTTP 401 na API Python).
   - Mensagem anunciada: "Credenciais inválidas. Confira o nome de usuário, e-mail ou telefone e a senha."

## Fluxo 7: Remoção de Usuário Exclusivamente pelo Diretor

Cenário BDD: Dado que apenas o perfil Diretor pode remover usuários, quando um Associado tenta remover uma conta o sistema bloqueia, e quando o Diretor remove um associado (após confirmação) o acesso daquele associado é revogado imediatamente.

1. Associado autenticado tenta remover usuário:
   - `sessaoAtual` = ativa no perfil `ASSOCIADO` (`maria.slr`).
   - Decisão de autorização (`sessaoAtual.perfilSelecionado == DIRETOR`): falso.
   - `resultado` = `ERRO (NAO_AUTORIZADO)` (HTTP 403 na API Python).
   - Mensagem anunciada: "Apenas o perfil Diretor pode remover usuários."
2. Diretor autentica e confirma remoção da associada `maria.slr`:
   - `sessaoAtual` = ativa no perfil `DIRETOR` (`diretor.slr`).
   - Decisão 1 (`sessaoAtual.perfilSelecionado == DIRETOR`): verdadeiro.
   - Decisão 2 (`contaAlvo != nula && contaAlvo.perfil != DIRETOR`): verdadeiro (`ASSOCIADO != DIRETOR`).
   - Registro removido do banco (e sessões ativas do associado encerradas).
   - `resultado` = `SUCESSO`.
   - Mensagem anunciada: "Associado Maria Aparecida Corredora removido com sucesso."
3. Associada removida tenta fazer login novamente:
   - Escolhe `perfilSelecionado` = `ASSOCIADO` e informa `maria.slr` com a senha antiga.
   - Consulta no banco retorna `contaEncontrada` = `nula`.
   - `sessaoAtual` permanece `nula`.
   - `resultado` = `ERRO (CREDENCIAIS_INVALIDAS)` (HTTP 401 na API Python).

## Fluxo 8: Saída da Diretoria (Próprio Diretor ou Outro Diretor) com Histórico Mantido

Cenário BDD: Dado que um diretor pode sair da diretoria removendo a própria conta ou sendo removido por outro diretor, quando houver outro diretor ativo no sistema, então a conta do ex-diretor é removida e tudo o que ele publicou e cadastrou antes de sair permanece mantido.

1. Tentativa de remover o único diretor ativo:
   - `diretoresAtivos.size` = `1`.
   - Diretor 1 aciona "Sair da diretoria e remover minha conta".
   - Decisão (`diretoresAtivos.size <= 1`): verdadeiro.
   - `resultado` = `ERRO (VALIDACAO)` (HTTP 400 na API Python).
   - Mensagem anunciada: "Não é possível remover o único diretor ativo. Cadastre outro diretor antes de sair da diretoria."
2. Diretor 1 registra histórico e cadastra novos diretores:
   - Diretor 1 publica o comunicado `"Histórico preservado"` e cadastra `diretor.dois` e `diretor.tres`.
   - `diretoresAtivos.size` passa a ser `3`.
3. Diretor 1 sai da diretoria removendo a própria conta:
   - Decisão (`diretoresAtivos.size <= 1`): falso (`3 > 1`).
   - Conta `diretor.slr` é removida da tabela de usuários (sem tocar em comunicados nem associados).
   - `sessaoAtual` passa a ser `nula`, `perfilSelecionado` volta para `nulo`.
   - `resultado` = `SUCESSO`. Tela retorna ao Passo 1 (Escolha de perfil).
   - Mensagem anunciada: "Sua conta de diretor foi removida com sucesso. Tudo o que você publicou e cadastrou antes de sair foi mantido."
4. Outro diretor remove ex-diretor que não removeu a própria conta:
   - `diretor.tres` escolhe perfil `DIRETOR`, autentica e remove `diretor.dois` (`diretoresAtivos.size` era `2`, passa a ser `1`).
   - `resultado` = `SUCESSO`. Sessão do `diretor.tres` continua ativa.
5. Verificação de preservação do histórico:
   - O comunicado `"Histórico preservado"` publicado pelo Diretor 1 continua disponível no mural para diretores e associados, assim como todos os associados cadastrados durante a gestão dele.
