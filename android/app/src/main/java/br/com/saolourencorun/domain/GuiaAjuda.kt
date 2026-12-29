package br.com.saolourencorun.domain

/** Tópico da transcrição acessível exibida junto ao vídeo tutorial na seção Ajuda. */
data class TopicoAjuda(
    val numero: Int,
    val titulo: String,
    val descricao: String
)

/** Conteúdo estruturado da seção Ajuda (alinhado com a narração do vídeo tutorial). */
object GuiaAjuda {
    const val TITULO_SECAO = "Ajuda — Como usar o São Lourenço Run"
    const val NOME_RECURSO_VIDEO = "tutorial_sao_lourenco_run"

    val topicos: List<TopicoAjuda> = listOf(
        TopicoAjuda(
            numero = 1,
            titulo = "Apresentação e acessibilidade",
            descricao = "O aplicativo São Lourenço Run foi feito para o grupo de corrida com compatibilidade nativa com o TalkBack, Switch Access, Voice Access, modo escuro e tamanho de fonte do Android."
        ),
        TopicoAjuda(
            numero = 2,
            titulo = "Passo 1: Escolha obrigatória do perfil",
            descricao = "Antes do login, selecione o perfil Diretor ou Associado e acione o botão Continuar para login."
        ),
        TopicoAjuda(
            numero = 3,
            titulo = "Passo 2: Login com usuário, e-mail ou telefone",
            descricao = "Informe seu nome de usuário, endereço de e-mail ou telefone com DDD, digite sua senha e acione Entrar. Use o botão Mostrar se quiser conferir a senha, ou Voltar e trocar perfil quando desejar."
        ),
        TopicoAjuda(
            numero = 4,
            titulo = "Área do Associado",
            descricao = "No perfil Associado você acompanha seus dados de corredor e lê os comunicados oficiais da diretoria. Associados não criam nem removem contas; o cadastro é feito exclusivamente pela diretoria."
        ),
        TopicoAjuda(
            numero = 5,
            titulo = "Painel do Diretor e comunicados",
            descricao = "No perfil Diretor você consulta o resumo do grupo e publica comunicados oficiais informando título, categoria e mensagem."
        ),
        TopicoAjuda(
            numero = 6,
            titulo = "Cadastro e remoção de associados",
            descricao = "Somente o Diretor pode cadastrar novos associados pelo botão Cadastrar novo associado ou remover um associado pelo botão Remover associado, sempre com diálogo de confirmação."
        ),
        TopicoAjuda(
            numero = 7,
            titulo = "Gestão de diretores e saída da diretoria",
            descricao = "Um Diretor pode cadastrar outros diretores. Ao sair da diretoria, pode remover a própria conta ou outro diretor pode removê-la, desde que reste ao menos um diretor ativo. Tudo o que foi publicado ou cadastrado antes da saída é mantido."
        ),
        TopicoAjuda(
            numero = 8,
            titulo = "Navegação com TalkBack",
            descricao = "Deslize para a direita ou para a esquerda para navegar item por item e dê dois toques para confirmar. O botão Ajuda no topo da tela fica disponível em qualquer momento."
        )
    )
}
