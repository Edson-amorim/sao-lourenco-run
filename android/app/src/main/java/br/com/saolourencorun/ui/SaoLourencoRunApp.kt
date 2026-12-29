package br.com.saolourencorun.ui

import android.net.Uri
import android.widget.MediaController
import android.widget.VideoView
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import br.com.saolourencorun.R
import br.com.saolourencorun.domain.Comunicado
import br.com.saolourencorun.domain.GerenciadorFluxoAcesso
import br.com.saolourencorun.domain.GuiaAjuda
import br.com.saolourencorun.domain.NivelCorrida
import br.com.saolourencorun.domain.PerfilUsuario
import br.com.saolourencorun.domain.ResultadoOperacao
import br.com.saolourencorun.domain.SessaoAutenticada
import br.com.saolourencorun.domain.Usuario

private enum class TelaAtual {
    ESCOLHA_PERFIL,
    LOGIN,
    CADASTRO_ASSOCIADO,
    CADASTRO_DIRETOR,
    PAINEL_DIRETOR,
    PAINEL_ASSOCIADO,
    AJUDA
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SaoLourencoRunApp(gerenciador: GerenciadorFluxoAcesso) {
    val esquemaCores = if (isSystemInDarkTheme()) darkColorScheme() else lightColorScheme()

    var telaAtual by remember { mutableStateOf(TelaAtual.ESCOLHA_PERFIL) }
    var telaAnteriorAjuda by remember { mutableStateOf(TelaAtual.ESCOLHA_PERFIL) }
    var perfilEscolhido by remember { mutableStateOf<PerfilUsuario?>(null) }
    var sessaoAtiva by remember { mutableStateOf<SessaoAutenticada?>(null) }
    var mensagemStatus by remember { mutableStateOf("") }
    var statusEhErro by remember { mutableStateOf(false) }

    MaterialTheme(colorScheme = esquemaCores) {
        Scaffold(
            topBar = {
                TopAppBar(
                    title = {
                        Text(
                            text = "São Lourenço Run",
                            modifier = Modifier.semantics { heading() }
                        )
                    },
                    actions = {
                        if (telaAtual == TelaAtual.AJUDA) {
                            TextButton(
                                onClick = { telaAtual = telaAnteriorAjuda },
                                modifier = Modifier.semantics {
                                    contentDescription = "Fechar ajuda e voltar para a tela anterior"
                                }
                            ) {
                                Text("Voltar")
                            }
                        } else {
                            TextButton(
                                onClick = {
                                    telaAnteriorAjuda = telaAtual
                                    telaAtual = TelaAtual.AJUDA
                                },
                                modifier = Modifier.semantics {
                                    contentDescription = "Abrir seção Ajuda com vídeo tutorial e guia de uso"
                                }
                            ) {
                                Text("Ajuda")
                            }
                        }
                    }
                )
            }
        ) { paddingInterno ->
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(paddingInterno)
                    .padding(horizontal = 16.dp, vertical = 12.dp)
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                if (mensagemStatus.isNotBlank()) {
                    CartaoMensagemAcessivel(
                        mensagem = mensagemStatus,
                        ehErro = statusEhErro
                    )
                }

                when (telaAtual) {
                    TelaAtual.ESCOLHA_PERFIL -> TelaEscolhaPerfil(
                        perfilSelecionado = perfilEscolhido,
                        onSelecionarPerfil = { perfil ->
                            perfilEscolhido = perfil
                            mensagemStatus = gerenciador.selecionarPerfil(perfil)
                            statusEhErro = false
                        },
                        onContinuar = {
                            if (perfilEscolhido == null) {
                                mensagemStatus = "Escolha o perfil Diretor ou Associado antes de avançar para o login."
                                statusEhErro = true
                            } else {
                                telaAtual = TelaAtual.LOGIN
                            }
                        }
                    )

                    TelaAtual.LOGIN -> TelaLogin(
                        perfil = perfilEscolhido ?: PerfilUsuario.ASSOCIADO,
                        onTrocarPerfil = {
                            mensagemStatus = gerenciador.trocarPerfil()
                            statusEhErro = false
                            perfilEscolhido = null
                            telaAtual = TelaAtual.ESCOLHA_PERFIL
                        },
                        onEntrar = { identificador, senha ->
                            when (val resultado = gerenciador.entrar(identificador, senha)) {
                                is ResultadoOperacao.Sucesso -> {
                                    sessaoAtiva = resultado.dados
                                    mensagemStatus = resultado.mensagemAcessivel
                                    statusEhErro = false
                                    telaAtual = if (resultado.dados.perfilSelecionado == PerfilUsuario.DIRETOR) {
                                        TelaAtual.PAINEL_DIRETOR
                                    } else {
                                        TelaAtual.PAINEL_ASSOCIADO
                                    }
                                }
                                is ResultadoOperacao.Erro -> {
                                    mensagemStatus = resultado.mensagemAcessivel
                                    statusEhErro = true
                                }
                            }
                        }
                    )

                    TelaAtual.CADASTRO_ASSOCIADO, TelaAtual.CADASTRO_DIRETOR -> {
                        val sessao = sessaoAtiva
                        val perfilDestino = if (telaAtual == TelaAtual.CADASTRO_DIRETOR) {
                            PerfilUsuario.DIRETOR
                        } else {
                            PerfilUsuario.ASSOCIADO
                        }
                        if (sessao == null || sessao.perfilSelecionado != PerfilUsuario.DIRETOR) {
                            mensagemStatus = "Apenas o perfil Diretor pode cadastrar novos usuários."
                            statusEhErro = true
                            telaAtual = TelaAtual.ESCOLHA_PERFIL
                        } else {
                            TelaCadastroUsuarioPeloDiretor(
                                perfilDestino = perfilDestino,
                                onVoltar = {
                                    mensagemStatus = ""
                                    statusEhErro = false
                                    telaAtual = TelaAtual.PAINEL_DIRETOR
                                },
                                onCadastrar = { nome, usuario, email, telefone, senha, nivel ->
                                    val resultado = if (perfilDestino == PerfilUsuario.DIRETOR) {
                                        gerenciador.cadastrarDiretor(
                                            nomeCompleto = nome,
                                            nomeUsuario = usuario,
                                            email = email,
                                            telefone = telefone,
                                            senha = senha,
                                            nivelCorrida = nivel
                                        )
                                    } else {
                                        gerenciador.cadastrarAssociado(
                                            nomeCompleto = nome,
                                            nomeUsuario = usuario,
                                            email = email,
                                            telefone = telefone,
                                            senha = senha,
                                            nivelCorrida = nivel
                                        )
                                    }
                                    when (resultado) {
                                        is ResultadoOperacao.Sucesso -> {
                                            mensagemStatus = resultado.mensagemAcessivel
                                            statusEhErro = false
                                            telaAtual = TelaAtual.PAINEL_DIRETOR
                                        }
                                        is ResultadoOperacao.Erro -> {
                                            mensagemStatus = resultado.mensagemAcessivel
                                            statusEhErro = true
                                        }
                                    }
                                }
                            )
                        }
                    }

                    TelaAtual.PAINEL_DIRETOR -> {
                        val sessao = sessaoAtiva
                        if (sessao == null) {
                            telaAtual = TelaAtual.ESCOLHA_PERFIL
                        } else {
                            TelaPainelDiretor(
                                sessao = sessao,
                                gerenciador = gerenciador,
                                onAbrirCadastroAssociado = {
                                    mensagemStatus = ""
                                    statusEhErro = false
                                    telaAtual = TelaAtual.CADASTRO_ASSOCIADO
                                },
                                onAbrirCadastroDiretor = {
                                    mensagemStatus = ""
                                    statusEhErro = false
                                    telaAtual = TelaAtual.CADASTRO_DIRETOR
                                },
                                onPropriaContaRemovida = { msg ->
                                    mensagemStatus = msg
                                    statusEhErro = false
                                    sessaoAtiva = null
                                    perfilEscolhido = null
                                    telaAtual = TelaAtual.ESCOLHA_PERFIL
                                },
                                onFeedback = { msg, erro ->
                                    mensagemStatus = msg
                                    statusEhErro = erro
                                },
                                onSair = {
                                    mensagemStatus = gerenciador.sair()
                                    statusEhErro = false
                                    sessaoAtiva = null
                                    perfilEscolhido = null
                                    telaAtual = TelaAtual.ESCOLHA_PERFIL
                                }
                            )
                        }
                    }

                    TelaAtual.PAINEL_ASSOCIADO -> {
                        val sessao = sessaoAtiva
                        if (sessao == null) {
                            telaAtual = TelaAtual.ESCOLHA_PERFIL
                        } else {
                            TelaPainelAssociado(
                                sessao = sessao,
                                comunicados = gerenciador.listarComunicados(),
                                onSair = {
                                    mensagemStatus = gerenciador.sair()
                                    statusEhErro = false
                                    sessaoAtiva = null
                                    perfilEscolhido = null
                                    telaAtual = TelaAtual.ESCOLHA_PERFIL
                                }
                            )
                        }
                    }

                    TelaAtual.AJUDA -> TelaAjuda(
                        onVoltar = { telaAtual = telaAnteriorAjuda }
                    )
                }
            }
        }
    }
}

@Composable
private fun CartaoMensagemAcessivel(mensagem: String, ehErro: Boolean) {
    val cores = if (ehErro) {
        CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.errorContainer,
            contentColor = MaterialTheme.colorScheme.onErrorContainer
        )
    } else {
        CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.secondaryContainer,
            contentColor = MaterialTheme.colorScheme.onSecondaryContainer
        )
    }

    Card(
        modifier = Modifier
            .fillMaxWidth()
            .semantics { liveRegion = LiveRegionMode.Polite },
        colors = cores
    ) {
        Text(
            text = mensagem,
            style = MaterialTheme.typography.bodyLarge,
            modifier = Modifier.padding(16.dp)
        )
    }
}

@Composable
private fun TelaEscolhaPerfil(
    perfilSelecionado: PerfilUsuario?,
    onSelecionarPerfil: (PerfilUsuario) -> Unit,
    onContinuar: () -> Unit
) {
    Text(
        text = "Passo 1: Escolha seu perfil antes do login",
        style = MaterialTheme.typography.headlineSmall,
        modifier = Modifier.semantics { heading() }
    )
    Text(
        text = "Selecione se deseja entrar como Diretor ou como Associado do grupo São Lourenço Run.",
        style = MaterialTheme.typography.bodyLarge
    )

    Column(
        modifier = Modifier
            .fillMaxWidth()
            .selectableGroup(),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        PerfilUsuario.entries.forEach { perfil ->
            val selecionado = perfilSelecionado == perfil
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .heightIn(min = 72.dp)
                    .selectable(
                        selected = selecionado,
                        onClick = { onSelecionarPerfil(perfil) },
                        role = Role.RadioButton
                    )
            ) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(16.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    RadioButton(
                        selected = selecionado,
                        onClick = null
                    )
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(
                            text = "Perfil ${perfil.rotulo}",
                            style = MaterialTheme.typography.titleMedium
                        )
                        Text(
                            text = perfil.descricao,
                            style = MaterialTheme.typography.bodyMedium
                        )
                    }
                }
            }
        }
    }

    Button(
        onClick = onContinuar,
        enabled = perfilSelecionado != null,
        modifier = Modifier
            .fillMaxWidth()
            .heightIn(min = 56.dp)
    ) {
        Text(
            text = if (perfilSelecionado != null) {
                "Continuar para login como ${perfilSelecionado.rotulo}"
            } else {
                "Selecione um perfil para continuar"
            }
        )
    }
}

@Composable
private fun TelaLogin(
    perfil: PerfilUsuario,
    onTrocarPerfil: () -> Unit,
    onEntrar: (identificador: String, senha: String) -> Unit
) {
    var identificador by remember { mutableStateOf("") }
    var senha by remember { mutableStateOf("") }
    var senhaVisivel by remember { mutableStateOf(false) }

    Text(
        text = "Passo 2: Entrar como ${perfil.rotulo}",
        style = MaterialTheme.typography.headlineSmall,
        modifier = Modifier.semantics { heading() }
    )
    Text(
        text = "Informe seu nome de usuário, endereço de e-mail ou telefone e depois digite sua senha.",
        style = MaterialTheme.typography.bodyLarge
    )
    if (perfil == PerfilUsuario.ASSOCIADO) {
        Text(
            text = "O cadastro de novos associados é feito exclusivamente pelo Diretor do grupo.",
            style = MaterialTheme.typography.bodyMedium
        )
    }

    OutlinedTextField(
        value = identificador,
        onValueChange = { identificador = it },
        label = { Text("Nome de usuário, e-mail ou telefone") },
        supportingText = { Text("Exemplo: diretor.slr, nome@exemplo.com ou (35) 99999-0001") },
        singleLine = true,
        keyboardOptions = KeyboardOptions(
            keyboardType = KeyboardType.Email,
            imeAction = ImeAction.Next
        ),
        modifier = Modifier.fillMaxWidth()
    )

    OutlinedTextField(
        value = senha,
        onValueChange = { senha = it },
        label = { Text("Senha") },
        singleLine = true,
        visualTransformation = if (senhaVisivel) {
            VisualTransformation.None
        } else {
            PasswordVisualTransformation()
        },
        keyboardOptions = KeyboardOptions(
            keyboardType = KeyboardType.Password,
            imeAction = ImeAction.Done
        ),
        trailingIcon = {
            TextButton(
                onClick = { senhaVisivel = !senhaVisivel },
                modifier = Modifier.semantics {
                    contentDescription = if (senhaVisivel) {
                        "Ocultar senha digitada"
                    } else {
                        "Mostrar senha digitada"
                    }
                }
            ) {
                Text(if (senhaVisivel) "Ocultar" else "Mostrar")
            }
        },
        modifier = Modifier.fillMaxWidth()
    )

    Button(
        onClick = { onEntrar(identificador, senha) },
        modifier = Modifier
            .fillMaxWidth()
            .heightIn(min = 56.dp)
    ) {
        Text("Entrar como ${perfil.rotulo}")
    }

    OutlinedButton(
        onClick = onTrocarPerfil,
        modifier = Modifier
            .fillMaxWidth()
            .heightIn(min = 56.dp)
    ) {
        Text("Voltar e trocar perfil")
    }
}

@Composable
private fun TelaCadastroUsuarioPeloDiretor(
    perfilDestino: PerfilUsuario,
    onVoltar: () -> Unit,
    onCadastrar: (
        nome: String,
        usuario: String,
        email: String,
        telefone: String,
        senha: String,
        nivel: NivelCorrida
    ) -> Unit
) {
    var nome by remember { mutableStateOf("") }
    var usuario by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var telefone by remember { mutableStateOf("") }
    var senha by remember { mutableStateOf("") }
    var nivel by remember { mutableStateOf(NivelCorrida.INICIANTE) }

    Text(
        text = "Cadastro de Novo ${perfilDestino.rotulo} pelo Diretor",
        style = MaterialTheme.typography.headlineSmall,
        modifier = Modifier.semantics { heading() }
    )
    Text(
        text = "Preencha os dados. Após o cadastro, o ${perfilDestino.rotulo.lowercase()} poderá entrar usando nome de usuário, e-mail ou telefone.",
        style = MaterialTheme.typography.bodyLarge
    )

    OutlinedTextField(
        value = nome,
        onValueChange = { nome = it },
        label = { Text("Nome completo") },
        singleLine = true,
        keyboardOptions = KeyboardOptions(imeAction = ImeAction.Next),
        modifier = Modifier.fillMaxWidth()
    )

    OutlinedTextField(
        value = usuario,
        onValueChange = { usuario = it },
        label = { Text("Nome de usuário") },
        supportingText = { Text("Letras, números, ponto, traço ou sublinhado") },
        singleLine = true,
        keyboardOptions = KeyboardOptions(imeAction = ImeAction.Next),
        modifier = Modifier.fillMaxWidth()
    )

    OutlinedTextField(
        value = email,
        onValueChange = { email = it },
        label = { Text("Endereço de e-mail") },
        singleLine = true,
        keyboardOptions = KeyboardOptions(
            keyboardType = KeyboardType.Email,
            imeAction = ImeAction.Next
        ),
        modifier = Modifier.fillMaxWidth()
    )

    OutlinedTextField(
        value = telefone,
        onValueChange = { telefone = it },
        label = { Text("Telefone com DDD") },
        supportingText = { Text("Exemplo: (35) 99988-7766") },
        singleLine = true,
        keyboardOptions = KeyboardOptions(
            keyboardType = KeyboardType.Phone,
            imeAction = ImeAction.Next
        ),
        modifier = Modifier.fillMaxWidth()
    )

    Text(
        text = "Nível de corrida",
        style = MaterialTheme.typography.titleMedium,
        modifier = Modifier.semantics { heading() }
    )
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .selectableGroup(),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        NivelCorrida.entries.forEach { opcao ->
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .heightIn(min = 48.dp)
                    .selectable(
                        selected = nivel == opcao,
                        onClick = { nivel = opcao },
                        role = Role.RadioButton
                    )
                    .padding(horizontal = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                RadioButton(selected = nivel == opcao, onClick = null)
                Text(text = opcao.rotulo, style = MaterialTheme.typography.bodyLarge)
            }
        }
    }

    OutlinedTextField(
        value = senha,
        onValueChange = { senha = it },
        label = { Text("Senha (mínimo 6 caracteres)") },
        singleLine = true,
        visualTransformation = PasswordVisualTransformation(),
        keyboardOptions = KeyboardOptions(
            keyboardType = KeyboardType.Password,
            imeAction = ImeAction.Done
        ),
        modifier = Modifier.fillMaxWidth()
    )

    Button(
        onClick = { onCadastrar(nome, usuario, email, telefone, senha, nivel) },
        modifier = Modifier
            .fillMaxWidth()
            .heightIn(min = 56.dp)
    ) {
        Text("Concluir cadastro de ${perfilDestino.rotulo.lowercase()}")
    }

    OutlinedButton(
        onClick = onVoltar,
        modifier = Modifier
            .fillMaxWidth()
            .heightIn(min = 56.dp)
    ) {
        Text("Voltar para o painel do diretor")
    }
}

@Composable
private fun TelaPainelDiretor(
    sessao: SessaoAutenticada,
    gerenciador: GerenciadorFluxoAcesso,
    onAbrirCadastroAssociado: () -> Unit,
    onAbrirCadastroDiretor: () -> Unit,
    onPropriaContaRemovida: (String) -> Unit,
    onFeedback: (String, Boolean) -> Unit,
    onSair: () -> Unit
) {
    var titulo by remember { mutableStateOf("") }
    var categoria by remember { mutableStateOf("Treino") }
    var mensagem by remember { mutableStateOf("") }
    var comunicados by remember { mutableStateOf(gerenciador.listarComunicados()) }
    var usuarioParaRemover by remember { mutableStateOf<Usuario?>(null) }

    fun carregarAssociados(): List<Usuario> = when (val res = gerenciador.listarAssociados()) {
        is ResultadoOperacao.Sucesso -> res.dados
        is ResultadoOperacao.Erro -> emptyList()
    }

    fun carregarDiretores(): List<Usuario> = when (val res = gerenciador.listarDiretores()) {
        is ResultadoOperacao.Sucesso -> res.dados
        is ResultadoOperacao.Erro -> emptyList()
    }

    var associados by remember { mutableStateOf(carregarAssociados()) }
    var diretores by remember { mutableStateOf(carregarDiretores()) }

    usuarioParaRemover?.let { alvo ->
        val removendoPropriaConta = alvo.id == sessao.usuario.id
        val tituloDialogo = when {
            removendoPropriaConta -> "Sair da diretoria e remover minha conta"
            alvo.perfil == PerfilUsuario.DIRETOR -> "Confirmar remoção de diretor"
            else -> "Confirmar remoção de associado"
        }
        val textoDialogo = when {
            removendoPropriaConta ->
                "Deseja realmente remover sua própria conta de diretor (${alvo.nomeUsuario})? " +
                    "Todos os comunicados e cadastros feitos por você antes de sair serão mantidos."
            alvo.perfil == PerfilUsuario.DIRETOR ->
                "Deseja realmente remover o diretor ${alvo.nomeCompleto} (${alvo.nomeUsuario})? " +
                    "Tudo o que ele fez antes de sair será mantido."
            else ->
                "Deseja realmente remover ${alvo.nomeCompleto} (usuário ${alvo.nomeUsuario})? " +
                    "Esta ação revoga o acesso deste associado ao aplicativo."
        }

        AlertDialog(
            onDismissRequest = { usuarioParaRemover = null },
            title = { Text(tituloDialogo) },
            text = { Text(textoDialogo) },
            confirmButton = {
                Button(
                    onClick = {
                        when (val res = gerenciador.removerUsuario(alvo.id)) {
                            is ResultadoOperacao.Sucesso -> {
                                usuarioParaRemover = null
                                if (removendoPropriaConta) {
                                    onPropriaContaRemovida(res.mensagemAcessivel)
                                } else {
                                    associados = carregarAssociados()
                                    diretores = carregarDiretores()
                                    onFeedback(res.mensagemAcessivel, false)
                                }
                            }
                            is ResultadoOperacao.Erro -> {
                                usuarioParaRemover = null
                                onFeedback(res.mensagemAcessivel, true)
                            }
                        }
                    }
                ) {
                    Text("Confirmar remoção")
                }
            },
            dismissButton = {
                OutlinedButton(onClick = { usuarioParaRemover = null }) {
                    Text("Cancelar")
                }
            }
        )
    }

    Text(
        text = "Painel do Diretor",
        style = MaterialTheme.typography.headlineSmall,
        modifier = Modifier.semantics { heading() }
    )
    Text(
        text = "Conectado como ${sessao.usuario.nomeCompleto}. Entrada realizada via ${sessao.tipoIdentificadorUsado.rotulo}.",
        style = MaterialTheme.typography.bodyLarge
    )
    Text(
        text = "Diretores ativos: ${diretores.size}. Associados cadastrados: ${associados.size}. Comunicados publicados: ${comunicados.size}.",
        style = MaterialTheme.typography.bodyMedium
    )

    Button(
        onClick = onAbrirCadastroAssociado,
        modifier = Modifier
            .fillMaxWidth()
            .heightIn(min = 56.dp)
    ) {
        Text("Cadastrar novo associado")
    }

    OutlinedButton(
        onClick = onAbrirCadastroDiretor,
        modifier = Modifier
            .fillMaxWidth()
            .heightIn(min = 56.dp)
    ) {
        Text("Cadastrar novo diretor")
    }

    HorizontalDivider()

    Text(
        text = "Publicar novo comunicado",
        style = MaterialTheme.typography.titleLarge,
        modifier = Modifier.semantics { heading() }
    )

    OutlinedTextField(
        value = titulo,
        onValueChange = { titulo = it },
        label = { Text("Título do comunicado") },
        singleLine = true,
        modifier = Modifier.fillMaxWidth()
    )

    OutlinedTextField(
        value = categoria,
        onValueChange = { categoria = it },
        label = { Text("Categoria do comunicado") },
        singleLine = true,
        modifier = Modifier.fillMaxWidth()
    )

    OutlinedTextField(
        value = mensagem,
        onValueChange = { mensagem = it },
        label = { Text("Mensagem do comunicado") },
        minLines = 3,
        modifier = Modifier.fillMaxWidth()
    )

    Button(
        onClick = {
            when (val res = gerenciador.publicarComunicado(titulo, categoria, mensagem)) {
                is ResultadoOperacao.Sucesso -> {
                    titulo = ""
                    mensagem = ""
                    comunicados = gerenciador.listarComunicados()
                    onFeedback(res.mensagemAcessivel, false)
                }
                is ResultadoOperacao.Erro -> onFeedback(res.mensagemAcessivel, true)
            }
        },
        modifier = Modifier
            .fillMaxWidth()
            .heightIn(min = 56.dp)
    ) {
        Text("Publicar comunicado oficial")
    }

    HorizontalDivider()

    Text(
        text = "Associados cadastrados",
        style = MaterialTheme.typography.titleLarge,
        modifier = Modifier.semantics { heading() }
    )
    if (associados.isEmpty()) {
        Text("Nenhum associado cadastrado no momento.")
    } else {
        associados.forEach { associado ->
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(
                    modifier = Modifier.padding(12.dp),
                    verticalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    Text(associado.nomeCompleto, style = MaterialTheme.typography.titleMedium)
                    Text("Usuário: ${associado.nomeUsuario}")
                    Text("E-mail: ${associado.email}")
                    Text("Telefone: ${associado.telefoneNormalizado}")
                    Text("Nível: ${associado.nivelCorrida.rotulo}")
                    OutlinedButton(
                        onClick = { usuarioParaRemover = associado },
                        modifier = Modifier
                            .fillMaxWidth()
                            .heightIn(min = 48.dp)
                    ) {
                        Text("Remover associado ${associado.nomeCompleto}")
                    }
                }
            }
        }
    }

    HorizontalDivider()

    Text(
        text = "Diretores ativos",
        style = MaterialTheme.typography.titleLarge,
        modifier = Modifier.semantics { heading() }
    )
    Text(
        text = "Caso saia da diretoria, você pode remover sua própria conta ou outro diretor pode removê-la. Tudo o que foi feito antes da saída é mantido.",
        style = MaterialTheme.typography.bodyMedium
    )
    diretores.forEach { diretor ->
        val ehProprio = diretor.id == sessao.usuario.id
        Card(modifier = Modifier.fillMaxWidth()) {
            Column(
                modifier = Modifier.padding(12.dp),
                verticalArrangement = Arrangement.spacedBy(4.dp)
            ) {
                Text(
                    text = if (ehProprio) "${diretor.nomeCompleto} (Sua conta)" else diretor.nomeCompleto,
                    style = MaterialTheme.typography.titleMedium
                )
                Text("Usuário: ${diretor.nomeUsuario}")
                Text("E-mail: ${diretor.email}")
                Text("Telefone: ${diretor.telefoneNormalizado}")
                OutlinedButton(
                    onClick = { usuarioParaRemover = diretor },
                    modifier = Modifier
                        .fillMaxWidth()
                        .heightIn(min = 48.dp)
                ) {
                    Text(
                        if (ehProprio) {
                            "Sair da diretoria e remover minha conta"
                        } else {
                            "Remover diretor ${diretor.nomeCompleto}"
                        }
                    )
                }
            }
        }
    }

    HorizontalDivider()

    ListaComunicadosAcessivel(comunicados = comunicados)

    Spacer(modifier = Modifier.height(8.dp))
    OutlinedButton(
        onClick = onSair,
        modifier = Modifier
            .fillMaxWidth()
            .heightIn(min = 56.dp)
    ) {
        Text("Sair da conta de diretor")
    }
}

@Composable
private fun TelaPainelAssociado(
    sessao: SessaoAutenticada,
    comunicados: List<Comunicado>,
    onSair: () -> Unit
) {
    Text(
        text = "Área do Associado",
        style = MaterialTheme.typography.headlineSmall,
        modifier = Modifier.semantics { heading() }
    )

    Card(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Text(
                text = "Seus dados de corredor",
                style = MaterialTheme.typography.titleMedium,
                modifier = Modifier.semantics { heading() }
            )
            Text("Nome: ${sessao.usuario.nomeCompleto}")
            Text("Nome de usuário: ${sessao.usuario.nomeUsuario}")
            Text("E-mail: ${sessao.usuario.email}")
            Text("Telefone: ${sessao.usuario.telefoneNormalizado}")
            Text("Nível de corrida: ${sessao.usuario.nivelCorrida.rotulo}")
        }
    }

    ListaComunicadosAcessivel(comunicados = comunicados)

    Spacer(modifier = Modifier.height(8.dp))
    OutlinedButton(
        onClick = onSair,
        modifier = Modifier
            .fillMaxWidth()
            .heightIn(min = 56.dp)
    ) {
        Text("Sair da conta de associado")
    }
}

@Composable
private fun ListaComunicadosAcessivel(comunicados: List<Comunicado>) {
    Text(
        text = "Comunicados oficiais da diretoria",
        style = MaterialTheme.typography.titleLarge,
        modifier = Modifier.semantics { heading() }
    )
    if (comunicados.isEmpty()) {
        Text("Nenhum comunicado publicado até o momento.")
        return
    }
    comunicados.forEach { comunicado ->
        Card(modifier = Modifier.fillMaxWidth()) {
            Column(
                modifier = Modifier.padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(4.dp)
            ) {
                Text(comunicado.titulo, style = MaterialTheme.typography.titleMedium)
                Text(
                    text = "Categoria: ${comunicado.categoria}. Publicado por ${comunicado.autor} em ${comunicado.dataPublicacao}.",
                    style = MaterialTheme.typography.bodySmall
                )
                Text(comunicado.mensagem, style = MaterialTheme.typography.bodyLarge)
            }
        }
    }
}

@Composable
private fun TelaAjuda(onVoltar: () -> Unit) {
    val context = LocalContext.current
    var videoViewRef by remember { mutableStateOf<VideoView?>(null) }
    var statusReproducao by remember {
        mutableStateOf("Vídeo tutorial pronto. Acione Reproduzir vídeo tutorial para ouvir e assistir.")
    }

    DisposableEffect(Unit) {
        onDispose {
            videoViewRef?.stopPlayback()
        }
    }

    Text(
        text = GuiaAjuda.TITULO_SECAO,
        style = MaterialTheme.typography.headlineSmall,
        modifier = Modifier.semantics { heading() }
    )
    Text(
        text = "Assista e ouça o vídeo tutorial narrado em português abaixo, ou leia a transcrição completa passo a passo logo em seguida.",
        style = MaterialTheme.typography.bodyLarge
    )

    Card(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(12.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Text(
                text = "Vídeo tutorial narrado",
                style = MaterialTheme.typography.titleMedium,
                modifier = Modifier.semantics { heading() }
            )

            AndroidView(
                factory = { ctx ->
                    VideoView(ctx).apply {
                        val uri = Uri.parse("android.resource://${ctx.packageName}/${R.raw.tutorial_sao_lourenco_run}")
                        setVideoURI(uri)
                        val controlador = MediaController(ctx)
                        controlador.setAnchorView(this)
                        setMediaController(controlador)
                        contentDescription = "Player de vídeo tutorial narrado do São Lourenço Run"
                        setOnPreparedListener { mp ->
                            mp.isLooping = false
                        }
                        setOnCompletionListener {
                            statusReproducao = "Vídeo tutorial concluído. Você pode reiniciar ou ler a transcrição abaixo."
                        }
                        videoViewRef = this
                    }
                },
                modifier = Modifier
                    .fillMaxWidth()
                    .aspectRatio(16f / 9f)
            )

            Text(
                text = statusReproducao,
                style = MaterialTheme.typography.bodyMedium,
                modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite }
            )

            Button(
                onClick = {
                    videoViewRef?.let { vv ->
                        vv.start()
                        statusReproducao = "Reproduzindo vídeo tutorial narrado em português."
                    }
                },
                modifier = Modifier
                    .fillMaxWidth()
                    .heightIn(min = 56.dp)
            ) {
                Text("Reproduzir vídeo tutorial")
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                OutlinedButton(
                    onClick = {
                        videoViewRef?.let { vv ->
                            if (vv.isPlaying) {
                                vv.pause()
                                statusReproducao = "Vídeo tutorial pausado."
                            }
                        }
                    },
                    modifier = Modifier
                        .weight(1f)
                        .heightIn(min = 52.dp)
                ) {
                    Text("Pausar")
                }

                OutlinedButton(
                    onClick = {
                        videoViewRef?.let { vv ->
                            vv.seekTo(0)
                            vv.start()
                            statusReproducao = "Vídeo tutorial reiniciado do começo."
                        }
                    },
                    modifier = Modifier
                        .weight(1f)
                        .heightIn(min = 52.dp)
                ) {
                    Text("Reiniciar")
                }
            }
        }
    }

    HorizontalDivider()

    Text(
        text = "Transcrição completa do tutorial em texto",
        style = MaterialTheme.typography.titleLarge,
        modifier = Modifier.semantics { heading() }
    )

    GuiaAjuda.topicos.forEach { topico ->
        Card(modifier = Modifier.fillMaxWidth()) {
            Column(
                modifier = Modifier.padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(4.dp)
            ) {
                Text(
                    text = "${topico.numero}. ${topico.titulo}",
                    style = MaterialTheme.typography.titleMedium,
                    modifier = Modifier.semantics { heading() }
                )
                Text(
                    text = topico.descricao,
                    style = MaterialTheme.typography.bodyLarge
                )
            }
        }
    }

    Spacer(modifier = Modifier.height(8.dp))
    OutlinedButton(
        onClick = onVoltar,
        modifier = Modifier
            .fillMaxWidth()
            .heightIn(min = 56.dp)
    ) {
        Text("Voltar para a tela anterior")
    }
}
