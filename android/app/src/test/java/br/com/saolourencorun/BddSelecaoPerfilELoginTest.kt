package br.com.saolourencorun

import br.com.saolourencorun.data.RepositorioComunicadosEmMemoria
import br.com.saolourencorun.data.RepositorioUsuariosEmMemoria
import br.com.saolourencorun.domain.CodigoErro
import br.com.saolourencorun.domain.GerenciadorFluxoAcesso
import br.com.saolourencorun.domain.NivelCorrida
import br.com.saolourencorun.domain.PerfilUsuario
import br.com.saolourencorun.domain.ResultadoOperacao
import br.com.saolourencorun.domain.TipoIdentificador
import br.com.saolourencorun.domain.ValidadorCredenciais
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

/**
 * Suíte TDD escrita no padrão BDD (Dado / Quando / Então)
 * para validar escolha obrigatória de perfil antes do login,
 * login via nome de usuário, e-mail ou telefone, cadastro exclusivo pelo Diretor e permissões.
 */
class BddSelecaoPerfilELoginTest {

    private lateinit var gerenciador: GerenciadorFluxoAcesso

    @Before
    fun configurarCenario() {
        gerenciador = GerenciadorFluxoAcesso(
            usuarioRepositorio = RepositorioUsuariosEmMemoria(carregarContasPadrao = true),
            comunicadoRepositorio = RepositorioComunicadosEmMemoria(carregarComunicadoInicial = true)
        )
    }

    @Test
    fun dadoNenhumPerfilSelecionado_quandoTentaFazerLogin_entaoBloqueiaEOrientaEscolherPerfil() {
        // Dado que nenhum perfil foi escolhido antes do login
        assertNull(gerenciador.perfilSelecionado)

        // Quando tenta entrar informando credenciais válidas de diretor
        val resultado = gerenciador.entrar("diretor.slr", "Diretoria#2026")

        // Então o sistema bloqueia com código PERFIL_NAO_SELECIONADO
        assertTrue(resultado is ResultadoOperacao.Erro)
        val erro = resultado as ResultadoOperacao.Erro
        assertEquals(CodigoErro.PERFIL_NAO_SELECIONADO, erro.codigo)
        assertTrue(erro.mensagemAcessivel.lowercase().contains("perfil"))
        assertNull(gerenciador.sessaoAtual)
    }

    @Test
    fun dadoVisitanteOuAssociado_quandoTentaCadastrarAssociado_entaoRecusaPorFaltaDePermissao() {
        // Dado que ninguém está autenticado (tentativa de autocadastro)
        val tentativaSemLogin = gerenciador.cadastrarAssociado(
            nomeCompleto = "Tentativa Externa",
            nomeUsuario = "externo.run",
            email = "externo@exemplo.com",
            telefone = "(35) 99111-2222",
            senha = "SenhaForte#1"
        )
        assertEquals(CodigoErro.NAO_AUTORIZADO, (tentativaSemLogin as ResultadoOperacao.Erro).codigo)

        // Dado um associado autenticado tentando cadastrar outro associado
        gerenciador.selecionarPerfil(PerfilUsuario.ASSOCIADO)
        assertTrue(gerenciador.entrar("maria.slr", "Associado#2026") is ResultadoOperacao.Sucesso)

        val tentativaAssociado = gerenciador.cadastrarAssociado(
            nomeCompleto = "Outro Corredor",
            nomeUsuario = "outro.run",
            email = "outro@exemplo.com",
            telefone = "(35) 99111-3333",
            senha = "SenhaForte#2"
        )

        // Então o sistema recusa informando que apenas o Diretor realiza cadastros
        val erro = tentativaAssociado as ResultadoOperacao.Erro
        assertEquals(CodigoErro.NAO_AUTORIZADO, erro.codigo)
        assertTrue(erro.mensagemAcessivel.lowercase().contains("diretor"))
    }

    @Test
    fun dadoPerfilDiretorSelecionado_quandoEntraComUsuarioEmailOuTelefone_entaoAutenticaComoDiretor() {
        // Dado o perfil Diretor escolhido antes do login
        gerenciador.selecionarPerfil(PerfilUsuario.DIRETOR)

        // Quando entra com nome de usuário
        val viaUsuario = gerenciador.entrar("diretor.slr", "Diretoria#2026")
        assertTrue(viaUsuario is ResultadoOperacao.Sucesso)
        assertEquals(
            TipoIdentificador.NOME_USUARIO,
            (viaUsuario as ResultadoOperacao.Sucesso).dados.tipoIdentificadorUsado
        )

        // Quando entra com e-mail
        val viaEmail = gerenciador.entrar("DIRETOR@saolourencorun.org", "Diretoria#2026")
        assertTrue(viaEmail is ResultadoOperacao.Sucesso)
        assertEquals(
            TipoIdentificador.EMAIL,
            (viaEmail as ResultadoOperacao.Sucesso).dados.tipoIdentificadorUsado
        )

        // Quando entra com telefone formatado
        val viaTelefone = gerenciador.entrar("(35) 99999-0001", "Diretoria#2026")
        assertTrue(viaTelefone is ResultadoOperacao.Sucesso)
        val sessao = (viaTelefone as ResultadoOperacao.Sucesso).dados
        assertEquals(TipoIdentificador.TELEFONE, sessao.tipoIdentificadorUsado)
        assertEquals(PerfilUsuario.DIRETOR, sessao.perfilSelecionado)
    }

    @Test
    fun dadoDiretorCadastraAssociado_quandoAssociadoEntraPorUsuarioEmailETelefone_entaoAcessaAreaAssociado() {
        // Dado que o Diretor entra na conta e cadastra o associado Lucas
        gerenciador.selecionarPerfil(PerfilUsuario.DIRETOR)
        assertTrue(gerenciador.entrar("diretor.slr", "Diretoria#2026") is ResultadoOperacao.Sucesso)

        val cadastro = gerenciador.cadastrarAssociado(
            nomeCompleto = "Lucas Pereira",
            nomeUsuario = "lucas.run",
            email = "lucas@exemplo.com",
            telefone = "(35) 99876-5432",
            senha = "SenhaLucas#1",
            nivelCorrida = NivelCorrida.AVANCADO
        )
        assertTrue(cadastro is ResultadoOperacao.Sucesso)

        // Diretor encerra a sessão
        gerenciador.sair()

        // Quando o associado escolhe o perfil Associado antes do login
        gerenciador.selecionarPerfil(PerfilUsuario.ASSOCIADO)

        // E entra por nome de usuário, e-mail e telefone
        val resUsuario = gerenciador.entrar("lucas.run", "SenhaLucas#1")
        val resEmail = gerenciador.entrar("lucas@exemplo.com", "SenhaLucas#1")
        val resTelefone = gerenciador.entrar("35 99876-5432", "SenhaLucas#1")

        // Então todas as formas de entrada funcionam no perfil Associado
        assertTrue(resUsuario is ResultadoOperacao.Sucesso)
        assertTrue(resEmail is ResultadoOperacao.Sucesso)
        assertTrue(resTelefone is ResultadoOperacao.Sucesso)
        assertEquals(
            PerfilUsuario.ASSOCIADO,
            (resTelefone as ResultadoOperacao.Sucesso).dados.perfilSelecionado
        )
    }

    @Test
    fun dadoContaAssociado_quandoEscolhePerfilDiretor_entaoRecusaPorPerfilIncompativel() {
        // Dado que o usuário escolheu o perfil Diretor
        gerenciador.selecionarPerfil(PerfilUsuario.DIRETOR)

        // Quando informa as credenciais corretas de uma conta Associado
        val resultado = gerenciador.entrar("maria.slr", "Associado#2026")

        // Então o acesso é recusado informando incompatibilidade de perfil
        assertTrue(resultado is ResultadoOperacao.Erro)
        val erro = resultado as ResultadoOperacao.Erro
        assertEquals(CodigoErro.PERFIL_INCOMPATIVEL, erro.codigo)
        assertTrue(erro.mensagemAcessivel.contains("Associado"))
        assertTrue(erro.mensagemAcessivel.contains("Diretor"))
    }

    @Test
    fun dadoAssociadoAutenticado_quandoTentaPublicarComunicadoOuListarAssociados_entaoRecusa() {
        // Dado um associado autenticado
        gerenciador.selecionarPerfil(PerfilUsuario.ASSOCIADO)
        val login = gerenciador.entrar("maria@saolourencorun.org", "Associado#2026")
        assertTrue(login is ResultadoOperacao.Sucesso)

        // Quando tenta executar ações exclusivas da diretoria
        val pub = gerenciador.publicarComunicado("Aviso", "Geral", "Mensagem de teste.")
        val lista = gerenciador.listarAssociados()

        // Então recebe NAO_AUTORIZADO, mas consegue ler comunicados oficiais
        assertEquals(CodigoErro.NAO_AUTORIZADO, (pub as ResultadoOperacao.Erro).codigo)
        assertEquals(CodigoErro.NAO_AUTORIZADO, (lista as ResultadoOperacao.Erro).codigo)
        assertTrue(gerenciador.listarComunicados().isNotEmpty())
    }

    @Test
    fun dadoDiretorAutenticado_quandoPublicaComunicadoEListaAssociados_entaoConcluiComSucesso() {
        // Dado o diretor autenticado via telefone
        gerenciador.selecionarPerfil(PerfilUsuario.DIRETOR)
        val login = gerenciador.entrar("35999990001", "Diretoria#2026")
        assertTrue(login is ResultadoOperacao.Sucesso)

        // Quando publica um comunicado e lista associados
        val pub = gerenciador.publicarComunicado(
            titulo = "Corrida de aniversário",
            categoria = "Evento",
            mensagem = "Largada às 7h30 no Parque das Águas com hidratação."
        )
        val associados = gerenciador.listarAssociados()

        // Então o comunicado aparece no topo do mural e os associados são retornados
        assertTrue(pub is ResultadoOperacao.Sucesso)
        assertTrue(associados is ResultadoOperacao.Sucesso)
        assertEquals("Corrida de aniversário", gerenciador.listarComunicados().first().titulo)
        assertTrue((associados as ResultadoOperacao.Sucesso).dados.isNotEmpty())
    }

    @Test
    fun dadoTelefoneFormatado_quandoNormalizadoEClassificado_entaoReconheceComoTelefone() {
        // Dado um telefone com parênteses, espaço e hífen
        val telefone = "(35) 99988-7766"

        // Quando normaliza e classifica
        val digitos = ValidadorCredenciais.normalizarTelefone(telefone)
        val tipo = ValidadorCredenciais.classificarIdentificador(telefone)

        // Então mantém apenas dígitos e classifica como TELEFONE
        assertEquals("35999887766", digitos)
        assertEquals(TipoIdentificador.TELEFONE, tipo)
    }

    @Test
    fun dadoVisitanteOuAssociado_quandoTentaRemoverUsuario_entaoRecusaPorFaltaDePermissao() {
        // Dado que não há usuário autenticado
        val semLogin = gerenciador.removerUsuario(2L)
        assertEquals(CodigoErro.NAO_AUTORIZADO, (semLogin as ResultadoOperacao.Erro).codigo)

        // Dado um associado autenticado tentando remover usuário
        gerenciador.selecionarPerfil(PerfilUsuario.ASSOCIADO)
        assertTrue(gerenciador.entrar("maria.slr", "Associado#2026") is ResultadoOperacao.Sucesso)

        val comoAssociado = gerenciador.removerUsuario(2L)
        val erro = comoAssociado as ResultadoOperacao.Erro
        assertEquals(CodigoErro.NAO_AUTORIZADO, erro.codigo)
        assertTrue(erro.mensagemAcessivel.lowercase().contains("diretor"))
    }

    @Test
    fun dadoDiretorAutenticado_quandoRemoveAssociado_entaoExcluiERevogaLoginMasProtegeDiretor() {
        // Dado o Diretor autenticado
        gerenciador.selecionarPerfil(PerfilUsuario.DIRETOR)
        val sessaoDiretor = (gerenciador.entrar("diretor.slr", "Diretoria#2026") as ResultadoOperacao.Sucesso).dados

        // Quando tenta remover a própria conta de Diretor
        val tentativaRemoverDiretor = gerenciador.removerUsuario(sessaoDiretor.usuario.id)
        // Então o sistema protege a conta de Diretor
        assertEquals(CodigoErro.VALIDACAO, (tentativaRemoverDiretor as ResultadoOperacao.Erro).codigo)

        // Quando remove a associada Maria
        val associadosAntes = (gerenciador.listarAssociados() as ResultadoOperacao.Sucesso).dados
        val maria = associadosAntes.first { it.nomeUsuario == "maria.slr" }
        val remocao = gerenciador.removerUsuario(maria.id)
        assertTrue(remocao is ResultadoOperacao.Sucesso)

        // Então Maria some da lista e não consegue mais entrar
        val associadosDepois = (gerenciador.listarAssociados() as ResultadoOperacao.Sucesso).dados
        assertTrue(associadosDepois.none { it.id == maria.id })

        gerenciador.sair()
        gerenciador.selecionarPerfil(PerfilUsuario.ASSOCIADO)
        val loginRemovido = gerenciador.entrar("maria.slr", "Associado#2026")
        assertEquals(CodigoErro.CREDENCIAIS_INVALIDAS, (loginRemovido as ResultadoOperacao.Erro).codigo)
    }

    @Test
    fun dadoDoisDiretores_quandoDiretorSaiERemovePropriaConta_entaoPreservaTudoQueEleFez() {
        // Dado que o Diretor 1 entra, publica comunicado, cadastra associado e cadastra o Diretor 2
        gerenciador.selecionarPerfil(PerfilUsuario.DIRETOR)
        assertTrue(gerenciador.entrar("diretor.slr", "Diretoria#2026") is ResultadoOperacao.Sucesso)

        assertTrue(
            gerenciador.publicarComunicado(
                titulo = "Plano de treinos de verão",
                categoria = "Treino",
                mensagem = "Hidratação reforçada a cada 3 km no Parque das Águas."
            ) is ResultadoOperacao.Sucesso
        )
        assertTrue(
            gerenciador.cadastrarAssociado(
                nomeCompleto = "Helena Martins",
                nomeUsuario = "helena.run",
                email = "helena@exemplo.com",
                telefone = "(35) 99222-8899",
                senha = "SenhaHelena#1"
            ) is ResultadoOperacao.Sucesso
        )
        assertTrue(
            gerenciador.cadastrarDiretor(
                nomeCompleto = "Paulo Diretor",
                nomeUsuario = "paulo.dir",
                email = "paulo@saolourencorun.org",
                telefone = "(35) 99999-0010",
                senha = "SenhaPaulo#2026"
            ) is ResultadoOperacao.Sucesso
        )

        // Quando o Diretor 1 sai da diretoria removendo a própria conta
        val saida = gerenciador.removerPropriaContaDiretor()
        assertTrue(saida is ResultadoOperacao.Sucesso)

        // Então a sessão do Diretor 1 é encerrada e ele não consegue mais entrar
        assertNull(gerenciador.sessaoAtual)
        gerenciador.selecionarPerfil(PerfilUsuario.DIRETOR)
        assertEquals(
            CodigoErro.CREDENCIAIS_INVALIDAS,
            (gerenciador.entrar("diretor.slr", "Diretoria#2026") as ResultadoOperacao.Erro).codigo
        )

        // Mas o Diretor 2 entra e tudo que o Diretor 1 publicou e cadastrou permanece intacto
        assertTrue(gerenciador.entrar("paulo.dir", "SenhaPaulo#2026") is ResultadoOperacao.Sucesso)
        assertTrue(gerenciador.listarComunicados().any { it.titulo == "Plano de treinos de verão" })
        val associados = (gerenciador.listarAssociados() as ResultadoOperacao.Sucesso).dados
        assertTrue(associados.any { it.nomeUsuario == "helena.run" })
    }

    @Test
    fun dadoExDiretorNaoRemoveuConta_quandoOutroDiretorRemove_entaoExcluiEMantemHistorico() {
        // Dado que o Diretor 1 publica um comunicado, cadastra a Diretora 2 e sai sem remover a própria conta
        gerenciador.selecionarPerfil(PerfilUsuario.DIRETOR)
        val diretor1 = (gerenciador.entrar("diretor.slr", "Diretoria#2026") as ResultadoOperacao.Sucesso).dados.usuario

        assertTrue(
            gerenciador.publicarComunicado(
                titulo = "Aviso de percurso",
                categoria = "Aviso",
                mensagem = "Largada oficial mantida na entrada principal."
            ) is ResultadoOperacao.Sucesso
        )
        assertTrue(
            gerenciador.cadastrarDiretor(
                nomeCompleto = "Clara Diretora",
                nomeUsuario = "clara.dir",
                email = "clara@saolourencorun.org",
                telefone = "(35) 99999-0020",
                senha = "SenhaClara#2026"
            ) is ResultadoOperacao.Sucesso
        )
        gerenciador.sair()

        // Quando a Diretora 2 entra e remove a conta do Diretor 1
        gerenciador.selecionarPerfil(PerfilUsuario.DIRETOR)
        assertTrue(gerenciador.entrar("clara.dir", "SenhaClara#2026") is ResultadoOperacao.Sucesso)
        val remocao = gerenciador.removerUsuario(diretor1.id)
        assertTrue(remocao is ResultadoOperacao.Sucesso)

        // Então o comunicado do Diretor 1 continua mantido e ele não entra mais
        assertTrue(gerenciador.listarComunicados().any { it.titulo == "Aviso de percurso" })
        gerenciador.sair()
        gerenciador.selecionarPerfil(PerfilUsuario.DIRETOR)
        assertEquals(
            CodigoErro.CREDENCIAIS_INVALIDAS,
            (gerenciador.entrar("diretor.slr", "Diretoria#2026") as ResultadoOperacao.Erro).codigo
        )
    }
}
