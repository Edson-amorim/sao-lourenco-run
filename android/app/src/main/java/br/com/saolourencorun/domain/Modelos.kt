package br.com.saolourencorun.domain

/** Perfis de acesso disponíveis antes do login. */
enum class PerfilUsuario(val codigo: String, val rotulo: String, val descricao: String) {
    DIRETOR(
        codigo = "diretor",
        rotulo = "Diretor",
        descricao = "Cadastrar ou remover associados, publicar comunicados oficiais e consultar a lista do grupo."
    ),
    ASSOCIADO(
        codigo = "associado",
        rotulo = "Associado",
        descricao = "Ler comunicados oficiais da diretoria e acompanhar seus dados de corredor."
    )
}

/** Formas aceitas para identificar o usuário no login. */
enum class TipoIdentificador(val rotulo: String) {
    NOME_USUARIO("Nome de usuário"),
    EMAIL("E-mail"),
    TELEFONE("Telefone")
}

/** Nível de corrida do associado. */
enum class NivelCorrida(val codigo: String, val rotulo: String) {
    INICIANTE("iniciante", "Iniciante"),
    INTERMEDIARIO("intermediario", "Intermediário"),
    AVANCADO("avancado", "Avançado");

    companion object {
        fun porCodigo(codigo: String): NivelCorrida =
            entries.firstOrNull { it.codigo.equals(codigo.trim(), ignoreCase = true) } ?: INICIANTE
    }
}

/** Representa uma conta cadastrada no São Lourenço Run. */
data class Usuario(
    val id: Long,
    val perfil: PerfilUsuario,
    val nomeCompleto: String,
    val nomeUsuario: String,
    val email: String,
    val telefoneNormalizado: String,
    val nivelCorrida: NivelCorrida,
    val senhaHash: String
)

/** Comunicado publicado pela diretoria do grupo. */
data class Comunicado(
    val id: Long,
    val titulo: String,
    val categoria: String,
    val mensagem: String,
    val autor: String,
    val dataPublicacao: String
)

/** Sessão ativa após seleção de perfil e autenticação válida. */
data class SessaoAutenticada(
    val usuario: Usuario,
    val perfilSelecionado: PerfilUsuario,
    val tipoIdentificadorUsado: TipoIdentificador
)

/** Resultado padronizado das operações de domínio. */
sealed class ResultadoOperacao<out T> {
    data class Sucesso<T>(val dados: T, val mensagemAcessivel: String) : ResultadoOperacao<T>()
    data class Erro(val codigo: CodigoErro, val mensagemAcessivel: String) : ResultadoOperacao<Nothing>()
}

enum class CodigoErro {
    PERFIL_NAO_SELECIONADO,
    PERFIL_INCOMPATIVEL,
    CREDENCIAIS_INVALIDAS,
    VALIDACAO,
    DUPLICIDADE,
    NAO_AUTORIZADO,
    NAO_ENCONTRADO
}
