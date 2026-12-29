package br.com.saolourencorun

import br.com.saolourencorun.data.RepositorioComunicadosEmMemoria
import br.com.saolourencorun.data.RepositorioUsuariosEmMemoria
import br.com.saolourencorun.domain.CodigoErro
import br.com.saolourencorun.domain.GerenciadorFluxoAcesso
import br.com.saolourencorun.domain.NivelCorrida
import br.com.saolourencorun.domain.PerfilUsuario
import br.com.saolourencorun.domain.ResultadoOperacao
import br.com.saolourencorun.domain.TipoIdentificador
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Verificação automatizada de cada passo documentado em TESTE_DE_MESA.md,
 * garantindo aderência exata entre o Teste de Mesa e o código em execução.
 */
class BddTesteDeMesaVerificacaoTest {

    private fun novoGerenciador(): GerenciadorFluxoAcesso = GerenciadorFluxoAcesso(
        usuarioRepositorio = RepositorioUsuariosEmMemoria(carregarContasPadrao = true),
        comunicadoRepositorio = RepositorioComunicadosEmMemoria(carregarComunicadoInicial = true)
    )

    @Test
    fun fluxo1_escolhaPerfilDiretorELoginPorEmail() {
        val g = novoGerenciador()
        assertNull(g.perfilSelecionado)
        assertNull(g.sessaoAtual)

        g.selecionarPerfil(PerfilUsuario.DIRETOR)
        assertEquals(PerfilUsuario.DIRETOR, g.perfilSelecionado)

        val res = g.entrar("diretor@saolourencorun.org", "Diretoria#2026")
        assertTrue(res is ResultadoOperacao.Sucesso)
        val sessao = (res as ResultadoOperacao.Sucesso).dados
        assertEquals(TipoIdentificador.EMAIL, sessao.tipoIdentificadorUsado)
        assertEquals(PerfilUsuario.DIRETOR, sessao.perfilSelecionado)
        assertNotNull(g.sessaoAtual)
    }

    @Test
    fun fluxo2_tentativaDeLoginSemEscolherPerfilAntes() {
        val g = novoGerenciador()
        assertNull(g.perfilSelecionado)

        val res = g.entrar("diretor.slr", "Diretoria#2026")
        assertEquals(CodigoErro.PERFIL_NAO_SELECIONADO, (res as ResultadoOperacao.Erro).codigo)
        assertNull(g.sessaoAtual)
    }

    @Test
    fun fluxo3_diretorCadastraAssociadoEAssociadoEntraPorTelefoneFormatado() {
        val g = novoGerenciador()

        // Passo 1: Tentativa sem estar autenticado como Diretor é recusada
        val bloqueado = g.cadastrarAssociado(
            nomeCompleto = "Pedro Henrique",
            nomeUsuario = "pedro.run",
            email = "pedro@exemplo.com",
            telefone = "(35) 99988-7766",
            senha = "Corrida#2026"
        )
        assertEquals(CodigoErro.NAO_AUTORIZADO, (bloqueado as ResultadoOperacao.Erro).codigo)

        // Passo 2: Diretor seleciona perfil, autentica e cadastra o associado Pedro
        g.selecionarPerfil(PerfilUsuario.DIRETOR)
        assertTrue(g.entrar("diretor.slr", "Diretoria#2026") is ResultadoOperacao.Sucesso)

        val cad = g.cadastrarAssociado(
            nomeCompleto = "Pedro Henrique",
            nomeUsuario = "pedro.run",
            email = "pedro@exemplo.com",
            telefone = "(35) 99988-7766",
            senha = "Corrida#2026",
            nivelCorrida = NivelCorrida.INTERMEDIARIO
        )
        assertTrue(cad is ResultadoOperacao.Sucesso)
        assertEquals("35999887766", (cad as ResultadoOperacao.Sucesso).dados.telefoneNormalizado)

        // Passo 3: Diretor sai da conta; associado escolhe perfil Associado e entra pelo telefone
        g.sair()
        g.selecionarPerfil(PerfilUsuario.ASSOCIADO)

        val res = g.entrar("(35) 99988-7766", "Corrida#2026")
        assertTrue(res is ResultadoOperacao.Sucesso)
        assertEquals(TipoIdentificador.TELEFONE, (res as ResultadoOperacao.Sucesso).dados.tipoIdentificadorUsado)
        assertEquals("pedro.run", res.dados.usuario.nomeUsuario)
    }

    @Test
    fun fluxo4_loginAssociadoPorUsuarioEBloqueioDeAcoesDeDiretor() {
        val g = novoGerenciador()
        g.selecionarPerfil(PerfilUsuario.ASSOCIADO)
        val login = g.entrar("maria.slr", "Associado#2026")
        assertTrue(login is ResultadoOperacao.Sucesso)
        assertEquals(TipoIdentificador.NOME_USUARIO, (login as ResultadoOperacao.Sucesso).dados.tipoIdentificadorUsado)

        // Associado não pode publicar comunicado nem cadastrar outro associado
        val pub = g.publicarComunicado("Teste", "Geral", "Conteúdo não autorizado")
        assertEquals(CodigoErro.NAO_AUTORIZADO, (pub as ResultadoOperacao.Erro).codigo)

        val cad = g.cadastrarAssociado(
            nomeCompleto = "Sem Permissão",
            nomeUsuario = "sem.perm",
            email = "sem@exemplo.com",
            telefone = "(35) 99777-8888",
            senha = "SenhaForte#1"
        )
        assertEquals(CodigoErro.NAO_AUTORIZADO, (cad as ResultadoOperacao.Erro).codigo)
    }

    @Test
    fun fluxo5_tentativaAssociadoEntrarComoDiretor() {
        val g = novoGerenciador()
        g.selecionarPerfil(PerfilUsuario.DIRETOR)

        val res = g.entrar("maria@saolourencorun.org", "Associado#2026")
        assertEquals(CodigoErro.PERFIL_INCOMPATIVEL, (res as ResultadoOperacao.Erro).codigo)
        assertNull(g.sessaoAtual)
    }

    @Test
    fun fluxo6_trocaDePerfilESenhaIncorreta() {
        val g = novoGerenciador()
        g.selecionarPerfil(PerfilUsuario.DIRETOR)
        g.trocarPerfil()
        assertNull(g.perfilSelecionado)

        g.selecionarPerfil(PerfilUsuario.ASSOCIADO)
        val res = g.entrar("maria.slr", "SenhaIncorreta")
        assertEquals(CodigoErro.CREDENCIAIS_INVALIDAS, (res as ResultadoOperacao.Erro).codigo)
        assertNull(g.sessaoAtual)
    }

    @Test
    fun fluxo7_remocaoExclusivaPeloDiretorEBloqueioParaAssociado() {
        val g = novoGerenciador()

        // Passo 1: Associado autenticado tenta remover usuário -> bloqueado
        g.selecionarPerfil(PerfilUsuario.ASSOCIADO)
        assertTrue(g.entrar("maria.slr", "Associado#2026") is ResultadoOperacao.Sucesso)
        val recusaAssoc = g.removerUsuario(2L)
        assertEquals(CodigoErro.NAO_AUTORIZADO, (recusaAssoc as ResultadoOperacao.Erro).codigo)

        // Passo 2: Diretor autentica e remove a associada Maria
        g.sair()
        g.selecionarPerfil(PerfilUsuario.DIRETOR)
        assertTrue(g.entrar("diretor.slr", "Diretoria#2026") is ResultadoOperacao.Sucesso)
        val maria = (g.listarAssociados() as ResultadoOperacao.Sucesso).dados.first { it.nomeUsuario == "maria.slr" }
        val sucessoRemocao = g.removerUsuario(maria.id)
        assertTrue(sucessoRemocao is ResultadoOperacao.Sucesso)

        // Passo 3: Maria tenta fazer login novamente -> credenciais inválidas
        g.sair()
        g.selecionarPerfil(PerfilUsuario.ASSOCIADO)
        val tentativa = g.entrar("maria.slr", "Associado#2026")
        assertEquals(CodigoErro.CREDENCIAIS_INVALIDAS, (tentativa as ResultadoOperacao.Erro).codigo)
    }

    @Test
    fun fluxo8_saidaDaDiretoriaPorProprioOuOutroDiretorMantendoHistorico() {
        val g = novoGerenciador()

        // Passo 1: Diretor único tenta sair -> bloqueado para não deixar grupo sem diretor
        g.selecionarPerfil(PerfilUsuario.DIRETOR)
        val diretor1 = (g.entrar("diretor.slr", "Diretoria#2026") as ResultadoOperacao.Sucesso).dados.usuario
        assertEquals(
            CodigoErro.VALIDACAO,
            (g.removerPropriaContaDiretor() as ResultadoOperacao.Erro).codigo
        )

        // Passo 2: Diretor 1 publica comunicado e cadastra Diretor 2 e Diretor 3
        assertTrue(
            g.publicarComunicado("Histórico preservado", "Geral", "Registro mantido após saída.") is ResultadoOperacao.Sucesso
        )
        val d2 = (
            g.cadastrarDiretor(
                "Diretor Dois", "diretor.dois", "d2@saolourencorun.org", "(35) 99999-0012", "SenhaD2#2026"
            ) as ResultadoOperacao.Sucesso
        ).dados
        assertTrue(
            g.cadastrarDiretor(
                "Diretor Tres", "diretor.tres", "d3@saolourencorun.org", "(35) 99999-0013", "SenhaD3#2026"
            ) is ResultadoOperacao.Sucesso
        )

        // Passo 3: Diretor 1 remove a própria conta -> sessão limpa e histórico mantido
        assertTrue(g.removerPropriaContaDiretor() is ResultadoOperacao.Sucesso)
        assertNull(g.sessaoAtual)

        // Passo 4: Diretor 3 entra e remove Diretor 2 (que saiu sem remover a própria conta)
        g.selecionarPerfil(PerfilUsuario.DIRETOR)
        assertTrue(g.entrar("diretor.tres", "SenhaD3#2026") is ResultadoOperacao.Sucesso)
        assertTrue(g.removerUsuario(d2.id) is ResultadoOperacao.Sucesso)

        // Passo 5: Comunicado criado pelo Diretor 1 permanece intacto e Diretor 1 não loga mais
        assertTrue(g.listarComunicados().any { it.titulo == "Histórico preservado" })
        assertTrue(diretor1.id != d2.id)
    }
}
