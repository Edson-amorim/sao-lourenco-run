package br.com.saolourencorun.data

import br.com.saolourencorun.domain.Comunicado
import br.com.saolourencorun.domain.ComunicadoRepositorio
import br.com.saolourencorun.domain.NivelCorrida
import br.com.saolourencorun.domain.PerfilUsuario
import br.com.saolourencorun.domain.Usuario
import br.com.saolourencorun.domain.UsuarioRepositorio
import br.com.saolourencorun.domain.ValidadorCredenciais

/** Repositórios em memória usados nos testes TDD/BDD e na carga inicial de demonstração. */
class RepositorioUsuariosEmMemoria(
    carregarContasPadrao: Boolean = true
) : UsuarioRepositorio {
    private val usuarios = mutableListOf<Usuario>()
    private var proximoId = 1L

    init {
        if (carregarContasPadrao) {
            salvar(
                Usuario(
                    id = 0L,
                    perfil = PerfilUsuario.DIRETOR,
                    nomeCompleto = "Coordenação São Lourenço Run",
                    nomeUsuario = "diretor.slr",
                    email = "diretor@saolourencorun.org",
                    telefoneNormalizado = "35999990001",
                    nivelCorrida = NivelCorrida.INTERMEDIARIO,
                    senhaHash = ValidadorCredenciais.gerarHashSenha("Diretoria#2026")
                )
            )
            salvar(
                Usuario(
                    id = 0L,
                    perfil = PerfilUsuario.ASSOCIADO,
                    nomeCompleto = "Maria Aparecida Corredora",
                    nomeUsuario = "maria.slr",
                    email = "maria@saolourencorun.org",
                    telefoneNormalizado = "35999990002",
                    nivelCorrida = NivelCorrida.INICIANTE,
                    senhaHash = ValidadorCredenciais.gerarHashSenha("Associado#2026")
                )
            )
        }
    }

    override fun salvar(usuario: Usuario): Usuario {
        val salvo = usuario.copy(id = proximoId++)
        usuarios.add(salvo)
        return salvo
    }

    override fun buscarPorId(id: Long): Usuario? =
        usuarios.firstOrNull { it.id == id }

    override fun buscarPorNomeUsuario(nomeUsuario: String): Usuario? =
        usuarios.firstOrNull { it.nomeUsuario.equals(nomeUsuario, ignoreCase = true) }

    override fun buscarPorEmail(email: String): Usuario? =
        usuarios.firstOrNull { it.email.equals(email, ignoreCase = true) }

    override fun buscarPorTelefone(telefoneNormalizado: String): Usuario? =
        usuarios.firstOrNull { it.telefoneNormalizado == telefoneNormalizado }

    override fun listarPorPerfil(perfil: PerfilUsuario): List<Usuario> =
        usuarios.filter { it.perfil == perfil }

    override fun removerPorId(id: Long): Boolean =
        usuarios.removeAll { it.id == id }
}

class RepositorioComunicadosEmMemoria(
    carregarComunicadoInicial: Boolean = true
) : ComunicadoRepositorio {
    private val comunicados = mutableListOf<Comunicado>()
    private var proximoId = 1L

    init {
        if (carregarComunicadoInicial) {
            salvar(
                Comunicado(
                    id = 0L,
                    titulo = "Treino coletivo de domingo no Parque das Águas",
                    categoria = "Treino",
                    mensagem = "Concentração às 7h na entrada principal com alongamento guiado para todos os níveis.",
                    autor = "Coordenação São Lourenço Run",
                    dataPublicacao = "29/12/2026 07:00"
                )
            )
        }
    }

    override fun salvar(comunicado: Comunicado): Comunicado {
        val salvo = comunicado.copy(id = proximoId++)
        comunicados.add(0, salvo)
        return salvo
    }

    override fun listarTodos(): List<Comunicado> = comunicados.toList()
}
