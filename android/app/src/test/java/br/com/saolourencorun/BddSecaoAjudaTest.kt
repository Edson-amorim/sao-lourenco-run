package br.com.saolourencorun

import br.com.saolourencorun.domain.GuiaAjuda
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Testes TDD no padrão BDD para a seção Ajuda (vídeo tutorial + transcrição acessível).
 */
class BddSecaoAjudaTest {

    @Test
    fun dadoSecaoAjuda_quandoConsultada_entaoOfereceVideoTutorialETranscricaoCompleta() {
        // Dado os dados oficiais da seção Ajuda
        val topicos = GuiaAjuda.topicos

        // Quando verificamos o recurso de vídeo e os tópicos da transcrição
        val textoCompleto = topicos.joinToString(" ") { "${it.titulo} ${it.descricao}" }.lowercase()

        // Então o nome do recurso MP4 está definido e todos os fluxos obrigatórios estão cobertos
        assertEquals("tutorial_sao_lourenco_run", GuiaAjuda.NOME_RECURSO_VIDEO)
        assertEquals(8, topicos.size)
        assertTrue(textoCompleto.contains("diretor"))
        assertTrue(textoCompleto.contains("associado"))
        assertTrue(textoCompleto.contains("telefone"))
        assertTrue(textoCompleto.contains("e-mail"))
        assertTrue(textoCompleto.contains("talkback"))
        assertTrue(textoCompleto.contains("sair da diretoria"))
        assertTrue(textoCompleto.contains("mantido"))
    }
}
