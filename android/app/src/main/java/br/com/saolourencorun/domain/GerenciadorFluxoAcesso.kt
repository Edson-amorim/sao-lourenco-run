package br.com.saolourencorun.domain

import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Gerencia o fluxo completo exigido nas especificações:
 * 1) Escolha obrigatória de perfil (Diretor ou Associado) antes do login.
 * 2) Login aceitando nome de usuário, e-mail ou telefone + senha.
 * 3) Cadastro de associados com validação e verificação de unicidade.
 * 4) Permissões distintas entre Diretor e Associado.
 */
class GerenciadorFluxoAcesso(
    private val usuarioRepositorio: UsuarioRepositorio,
    private val comunicadoRepositorio: ComunicadoRepositorio
) {
    var perfilSelecionado: PerfilUsuario? = null
        private set

    var sessaoAtual: SessaoAutenticada? = null
        private set

    fun selecionarPerfil(perfil: PerfilUsuario): String {
        perfilSelecionado = perfil
        return "Perfil ${perfil.rotulo} selecionado. Agora informe seu nome de usuário, e-mail ou telefone e a senha para entrar."
    }

    fun trocarPerfil(): String {
        perfilSelecionado = null
        sessaoAtual = null
        return "Seleção de perfil limpa. Escolha Diretor ou Associado para continuar."
    }

    fun sair(): String {
        val nomeAnterior = sessaoAtual?.usuario?.nomeCompleto
        sessaoAtual = null
        perfilSelecionado = null
        return if (nomeAnterior != null) {
            "Sessão de $nomeAnterior encerrada com sucesso."
        } else {
            "Sessão encerrada."
        }
    }

    fun entrar(identificador: String, senha: String): ResultadoOperacao<SessaoAutenticada> {
        val perfil = perfilSelecionado
            ?: return ResultadoOperacao.Erro(
                codigo = CodigoErro.PERFIL_NAO_SELECIONADO,
                mensagemAcessivel = "Antes do login, escolha o perfil Diretor ou Associado."
            )

        val idLimpo = identificador.trim()
        if (idLimpo.isEmpty()) {
            return ResultadoOperacao.Erro(
                codigo = CodigoErro.VALIDACAO,
                mensagemAcessivel = "Informe seu nome de usuário, e-mail ou telefone."
            )
        }

        if (senha.isEmpty()) {
            return ResultadoOperacao.Erro(
                codigo = CodigoErro.VALIDACAO,
                mensagemAcessivel = "Informe sua senha para entrar."
            )
        }

        val tipoIdentificador = ValidadorCredenciais.classificarIdentificador(idLimpo)
        val conta = when (tipoIdentificador) {
            TipoIdentificador.EMAIL -> usuarioRepositorio.buscarPorEmail(idLimpo.lowercase())
            TipoIdentificador.TELEFONE -> usuarioRepositorio.buscarPorTelefone(
                ValidadorCredenciais.normalizarTelefone(idLimpo)
            )
            TipoIdentificador.NOME_USUARIO -> usuarioRepositorio.buscarPorNomeUsuario(idLimpo.lowercase())
        }

        if (conta == null || !ValidadorCredenciais.verificarSenha(senha, conta.senhaHash)) {
            return ResultadoOperacao.Erro(
                codigo = CodigoErro.CREDENCIAIS_INVALIDAS,
                mensagemAcessivel = "Credenciais inválidas. Confira o nome de usuário, e-mail ou telefone e a senha."
            )
        }

        if (conta.perfil != perfil) {
            return ResultadoOperacao.Erro(
                codigo = CodigoErro.PERFIL_INCOMPATIVEL,
                mensagemAcessivel = "Esta conta pertence ao perfil ${conta.perfil.rotulo}, não ao perfil ${perfil.rotulo}. Volte e escolha o perfil correto."
            )
        }

        val sessao = SessaoAutenticada(
            usuario = conta,
            perfilSelecionado = perfil,
            tipoIdentificadorUsado = tipoIdentificador
        )
        sessaoAtual = sessao
        return ResultadoOperacao.Sucesso(
            dados = sessao,
            mensagemAcessivel = "Bem-vindo, ${conta.nomeCompleto}. Acesso liberado no perfil ${perfil.rotulo} usando ${tipoIdentificador.rotulo}."
        )
    }

    fun cadastrarAssociado(
        nomeCompleto: String,
        nomeUsuario: String,
        email: String,
        telefone: String,
        senha: String,
        nivelCorrida: NivelCorrida = NivelCorrida.INICIANTE
    ): ResultadoOperacao<Usuario> = cadastrarUsuarioPeloDiretor(
        perfilDestino = PerfilUsuario.ASSOCIADO,
        nomeCompleto = nomeCompleto,
        nomeUsuario = nomeUsuario,
        email = email,
        telefone = telefone,
        senha = senha,
        nivelCorrida = nivelCorrida
    )

    fun cadastrarDiretor(
        nomeCompleto: String,
        nomeUsuario: String,
        email: String,
        telefone: String,
        senha: String,
        nivelCorrida: NivelCorrida = NivelCorrida.INTERMEDIARIO
    ): ResultadoOperacao<Usuario> = cadastrarUsuarioPeloDiretor(
        perfilDestino = PerfilUsuario.DIRETOR,
        nomeCompleto = nomeCompleto,
        nomeUsuario = nomeUsuario,
        email = email,
        telefone = telefone,
        senha = senha,
        nivelCorrida = nivelCorrida
    )

    private fun cadastrarUsuarioPeloDiretor(
        perfilDestino: PerfilUsuario,
        nomeCompleto: String,
        nomeUsuario: String,
        email: String,
        telefone: String,
        senha: String,
        nivelCorrida: NivelCorrida
    ): ResultadoOperacao<Usuario> {
        val sessao = sessaoAtual
            ?: return ResultadoOperacao.Erro(
                CodigoErro.NAO_AUTORIZADO,
                "Apenas o perfil Diretor pode cadastrar novos usuários. Faça login como Diretor."
            )

        if (sessao.perfilSelecionado != PerfilUsuario.DIRETOR) {
            return ResultadoOperacao.Erro(
                CodigoErro.NAO_AUTORIZADO,
                "Apenas o perfil Diretor pode cadastrar novos usuários. Associados não criam conta."
            )
        }

        val nomeLimpo = nomeCompleto.trim()
        if (nomeLimpo.length < 2) {
            return ResultadoOperacao.Erro(
                CodigoErro.VALIDACAO,
                "Informe o nome completo com pelo menos 2 caracteres."
            )
        }

        val usuarioLimpo = nomeUsuario.trim().lowercase()
        if (!ValidadorCredenciais.nomeUsuarioValido(usuarioLimpo)) {
            return ResultadoOperacao.Erro(
                CodigoErro.VALIDACAO,
                "O nome de usuário deve ter de 3 a 40 caracteres usando letras, números, ponto, traço ou sublinhado."
            )
        }

        val emailLimpo = email.trim().lowercase()
        if (!ValidadorCredenciais.emailValido(emailLimpo)) {
            return ResultadoOperacao.Erro(
                CodigoErro.VALIDACAO,
                "Informe um endereço de e-mail válido."
            )
        }

        val telefoneNormalizado = ValidadorCredenciais.normalizarTelefone(telefone)
        if (telefoneNormalizado.isEmpty() || !ValidadorCredenciais.telefoneValido(telefone)) {
            return ResultadoOperacao.Erro(
                CodigoErro.VALIDACAO,
                "Informe um telefone válido com DDD (10 a 13 dígitos)."
            )
        }

        if (senha.length < 6) {
            return ResultadoOperacao.Erro(
                CodigoErro.VALIDACAO,
                "A senha deve ter pelo menos 6 caracteres."
            )
        }

        if (usuarioRepositorio.buscarPorNomeUsuario(usuarioLimpo) != null) {
            return ResultadoOperacao.Erro(
                CodigoErro.DUPLICIDADE,
                "Este nome de usuário já está cadastrado."
            )
        }
        if (usuarioRepositorio.buscarPorEmail(emailLimpo) != null) {
            return ResultadoOperacao.Erro(
                CodigoErro.DUPLICIDADE,
                "Este e-mail já está cadastrado."
            )
        }
        if (usuarioRepositorio.buscarPorTelefone(telefoneNormalizado) != null) {
            return ResultadoOperacao.Erro(
                CodigoErro.DUPLICIDADE,
                "Este telefone já está cadastrado."
            )
        }

        val salvo = usuarioRepositorio.salvar(
            Usuario(
                id = 0L,
                perfil = perfilDestino,
                nomeCompleto = nomeLimpo,
                nomeUsuario = usuarioLimpo,
                email = emailLimpo,
                telefoneNormalizado = telefoneNormalizado,
                nivelCorrida = nivelCorrida,
                senhaHash = ValidadorCredenciais.gerarHashSenha(senha)
            )
        )
        val rotuloPerfil = perfilDestino.rotulo
        return ResultadoOperacao.Sucesso(
            dados = salvo,
            mensagemAcessivel = "$rotuloPerfil ${salvo.nomeCompleto} cadastrado com sucesso. Já pode entrar usando nome de usuário, e-mail ou telefone."
        )
    }

    fun publicarComunicado(
        titulo: String,
        categoria: String,
        mensagem: String
    ): ResultadoOperacao<Comunicado> {
        val sessao = sessaoAtual
            ?: return ResultadoOperacao.Erro(
                CodigoErro.NAO_AUTORIZADO,
                "Faça login no perfil Diretor para publicar comunicados."
            )

        if (sessao.perfilSelecionado != PerfilUsuario.DIRETOR) {
            return ResultadoOperacao.Erro(
                CodigoErro.NAO_AUTORIZADO,
                "Apenas o perfil Diretor pode publicar comunicados oficiais."
            )
        }

        val tituloLimpo = titulo.trim()
        val mensagemLimpa = mensagem.trim()
        val categoriaLimpa = categoria.trim().ifEmpty { "Geral" }

        if (tituloLimpo.length < 3) {
            return ResultadoOperacao.Erro(
                CodigoErro.VALIDACAO,
                "Informe um título com pelo menos 3 caracteres."
            )
        }
        if (mensagemLimpa.length < 5) {
            return ResultadoOperacao.Erro(
                CodigoErro.VALIDACAO,
                "Escreva a mensagem do comunicado com pelo menos 5 caracteres."
            )
        }

        val dataAtual = SimpleDateFormat("dd/MM/yyyy HH:mm", Locale("pt", "BR")).format(Date())
        val salvo = comunicadoRepositorio.salvar(
            Comunicado(
                id = 0L,
                titulo = tituloLimpo,
                categoria = categoriaLimpa,
                mensagem = mensagemLimpa,
                autor = sessao.usuario.nomeCompleto,
                dataPublicacao = dataAtual
            )
        )
        return ResultadoOperacao.Sucesso(
            dados = salvo,
            mensagemAcessivel = "Comunicado ${salvo.titulo} publicado com sucesso."
        )
    }

    fun listarAssociados(): ResultadoOperacao<List<Usuario>> {
        val sessao = sessaoAtual
            ?: return ResultadoOperacao.Erro(
                CodigoErro.NAO_AUTORIZADO,
                "Faça login no perfil Diretor para consultar associados."
            )

        if (sessao.perfilSelecionado != PerfilUsuario.DIRETOR) {
            return ResultadoOperacao.Erro(
                CodigoErro.NAO_AUTORIZADO,
                "A consulta da lista de associados é exclusiva do perfil Diretor."
            )
        }

        val associados = usuarioRepositorio.listarPorPerfil(PerfilUsuario.ASSOCIADO)
        return ResultadoOperacao.Sucesso(
            dados = associados,
            mensagemAcessivel = "Encontrados ${associados.size} associado(s) cadastrado(s)."
        )
    }

    fun listarDiretores(): ResultadoOperacao<List<Usuario>> {
        val sessao = sessaoAtual
            ?: return ResultadoOperacao.Erro(
                CodigoErro.NAO_AUTORIZADO,
                "Faça login no perfil Diretor para consultar diretores."
            )

        if (sessao.perfilSelecionado != PerfilUsuario.DIRETOR) {
            return ResultadoOperacao.Erro(
                CodigoErro.NAO_AUTORIZADO,
                "A consulta da lista de diretores é exclusiva do perfil Diretor."
            )
        }

        val diretores = usuarioRepositorio.listarPorPerfil(PerfilUsuario.DIRETOR)
        return ResultadoOperacao.Sucesso(
            dados = diretores,
            mensagemAcessivel = "Encontrados ${diretores.size} diretor(es) ativo(s)."
        )
    }

    fun removerPropriaContaDiretor(): ResultadoOperacao<Usuario> {
        val sessao = sessaoAtual
            ?: return ResultadoOperacao.Erro(
                CodigoErro.NAO_AUTORIZADO,
                "Apenas o perfil Diretor pode remover a própria conta ao sair da diretoria."
            )

        if (sessao.perfilSelecionado != PerfilUsuario.DIRETOR) {
            return ResultadoOperacao.Erro(
                CodigoErro.NAO_AUTORIZADO,
                "Associados não podem remover a própria conta. Solicite ao Diretor."
            )
        }

        return removerUsuario(sessao.usuario.id)
    }

    fun removerUsuario(idUsuario: Long): ResultadoOperacao<Usuario> {
        val sessao = sessaoAtual
            ?: return ResultadoOperacao.Erro(
                CodigoErro.NAO_AUTORIZADO,
                "Apenas o perfil Diretor pode remover usuários. Faça login como Diretor."
            )

        if (sessao.perfilSelecionado != PerfilUsuario.DIRETOR) {
            return ResultadoOperacao.Erro(
                CodigoErro.NAO_AUTORIZADO,
                "Apenas o perfil Diretor pode remover usuários."
            )
        }

        val alvo = usuarioRepositorio.buscarPorId(idUsuario)
            ?: return ResultadoOperacao.Erro(
                CodigoErro.NAO_ENCONTRADO,
                "Usuário não encontrado para remoção."
            )

        if (alvo.perfil == PerfilUsuario.DIRETOR) {
            val diretoresAtivos = usuarioRepositorio.listarPorPerfil(PerfilUsuario.DIRETOR)
            if (diretoresAtivos.size <= 1) {
                return ResultadoOperacao.Erro(
                    CodigoErro.VALIDACAO,
                    "Não é possível remover o único diretor ativo. Cadastre outro diretor antes de sair da diretoria."
                )
            }
            usuarioRepositorio.removerPorId(alvo.id)
            if (alvo.id == sessao.usuario.id) {
                sessaoAtual = null
                perfilSelecionado = null
                return ResultadoOperacao.Sucesso(
                    dados = alvo,
                    mensagemAcessivel = "Sua conta de diretor foi removida com sucesso. Tudo o que você publicou e cadastrou antes de sair foi mantido."
                )
            }
            return ResultadoOperacao.Sucesso(
                dados = alvo,
                mensagemAcessivel = "Diretor ${alvo.nomeCompleto} removido com sucesso. Tudo o que ele fez antes de sair foi mantido."
            )
        }

        usuarioRepositorio.removerPorId(alvo.id)
        return ResultadoOperacao.Sucesso(
            dados = alvo,
            mensagemAcessivel = "Associado ${alvo.nomeCompleto} removido com sucesso."
        )
    }

    fun listarComunicados(): List<Comunicado> = comunicadoRepositorio.listarTodos()
}
