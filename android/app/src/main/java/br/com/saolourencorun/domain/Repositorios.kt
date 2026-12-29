package br.com.saolourencorun.domain

/** Contratos de persistência desacoplados para facilitar testes TDD/BDD e SQLite nativo. */
interface UsuarioRepositorio {
    fun salvar(usuario: Usuario): Usuario
    fun buscarPorNomeUsuario(nomeUsuario: String): Usuario?
    fun buscarPorEmail(email: String): Usuario?
    fun buscarPorTelefone(telefoneNormalizado: String): Usuario?
    fun listarPorPerfil(perfil: PerfilUsuario): List<Usuario>
}

interface ComunicadoRepositorio {
    fun salvar(comunicado: Comunicado): Comunicado
    fun listarTodos(): List<Comunicado>
}
