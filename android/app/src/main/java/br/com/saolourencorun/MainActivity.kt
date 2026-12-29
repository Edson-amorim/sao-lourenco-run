package br.com.saolourencorun

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import br.com.saolourencorun.data.BancoLocalSqlite
import br.com.saolourencorun.domain.GerenciadorFluxoAcesso
import br.com.saolourencorun.ui.SaoLourencoRunApp

/** Activity principal nativa do aplicativo Android São Lourenço Run. */
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val bancoLocal = BancoLocalSqlite(applicationContext)
        val gerenciador = GerenciadorFluxoAcesso(
            usuarioRepositorio = bancoLocal,
            comunicadoRepositorio = bancoLocal
        )

        setContent {
            SaoLourencoRunApp(gerenciador = gerenciador)
        }
    }
}
