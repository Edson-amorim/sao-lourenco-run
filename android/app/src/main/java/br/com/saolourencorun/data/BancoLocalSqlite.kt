package br.com.saolourencorun.data

import android.content.ContentValues
import android.content.Context
import android.database.Cursor
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import br.com.saolourencorun.domain.Comunicado
import br.com.saolourencorun.domain.ComunicadoRepositorio
import br.com.saolourencorun.domain.NivelCorrida
import br.com.saolourencorun.domain.PerfilUsuario
import br.com.saolourencorun.domain.Usuario
import br.com.saolourencorun.domain.UsuarioRepositorio
import br.com.saolourencorun.domain.ValidadorCredenciais

/**
 * Persistência local nativa do Android via SQLiteOpenHelper.
 * Mantém compatibilidade direta com o sistema sem bibliotecas externas pesadas.
 */
class BancoLocalSqlite(context: Context) :
    SQLiteOpenHelper(context, "sao_lourenco_run.db", null, 1),
    UsuarioRepositorio,
    ComunicadoRepositorio {

    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL(
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                perfil TEXT NOT NULL,
                nome_completo TEXT NOT NULL,
                nome_usuario TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                telefone_normalizado TEXT NOT NULL,
                nivel_corrida TEXT NOT NULL,
                senha_hash TEXT NOT NULL
            )
            """.trimIndent()
        )
        db.execSQL(
            """
            CREATE TABLE IF NOT EXISTS comunicados (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo TEXT NOT NULL,
                categoria TEXT NOT NULL,
                mensagem TEXT NOT NULL,
                autor TEXT NOT NULL,
                data_publicacao TEXT NOT NULL
            )
            """.trimIndent()
        )
        inserirDadosIniciais(db)
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
        // Sem migrações destrutivas na versão 1
    }

    private fun inserirDadosIniciais(db: SQLiteDatabase) {
        val diretor = ContentValues().apply {
            put("perfil", PerfilUsuario.DIRETOR.codigo)
            put("nome_completo", "Coordenação São Lourenço Run")
            put("nome_usuario", "diretor.slr")
            put("email", "diretor@saolourencorun.org")
            put("telefone_normalizado", "35999990001")
            put("nivel_corrida", NivelCorrida.INTERMEDIARIO.codigo)
            put("senha_hash", ValidadorCredenciais.gerarHashSenha("Diretoria#2026"))
        }
        db.insertWithOnConflict("usuarios", null, diretor, SQLiteDatabase.CONFLICT_IGNORE)

        val associado = ContentValues().apply {
            put("perfil", PerfilUsuario.ASSOCIADO.codigo)
            put("nome_completo", "Maria Aparecida Corredora")
            put("nome_usuario", "maria.slr")
            put("email", "maria@saolourencorun.org")
            put("telefone_normalizado", "35999990002")
            put("nivel_corrida", NivelCorrida.INICIANTE.codigo)
            put("senha_hash", ValidadorCredenciais.gerarHashSenha("Associado#2026"))
        }
        db.insertWithOnConflict("usuarios", null, associado, SQLiteDatabase.CONFLICT_IGNORE)

        val comunicado = ContentValues().apply {
            put("titulo", "Bem-vindo ao app São Lourenço Run")
            put("categoria", "Geral")
            put(
                "mensagem",
                "Treinos coletivos aos domingos às 7h no Parque das Águas. Todos os níveis são bem-vindos."
            )
            put("autor", "Coordenação São Lourenço Run")
            put("data_publicacao", "29/12/2026 07:00")
        }
        db.insert("comunicados", null, comunicado)
    }

    override fun salvar(usuario: Usuario): Usuario {
        val valores = ContentValues().apply {
            put("perfil", usuario.perfil.codigo)
            put("nome_completo", usuario.nomeCompleto)
            put("nome_usuario", usuario.nomeUsuario)
            put("email", usuario.email)
            put("telefone_normalizado", usuario.telefoneNormalizado)
            put("nivel_corrida", usuario.nivelCorrida.codigo)
            put("senha_hash", usuario.senhaHash)
        }
        val id = writableDatabase.insertOrThrow("usuarios", null, valores)
        return usuario.copy(id = id)
    }

    override fun buscarPorId(id: Long): Usuario? =
        buscarUsuario("id = ?", arrayOf(id.toString()))

    override fun buscarPorNomeUsuario(nomeUsuario: String): Usuario? =
        buscarUsuario("nome_usuario = ?", arrayOf(nomeUsuario.lowercase()))

    override fun buscarPorEmail(email: String): Usuario? =
        buscarUsuario("email = ?", arrayOf(email.lowercase()))

    override fun buscarPorTelefone(telefoneNormalizado: String): Usuario? =
        buscarUsuario("telefone_normalizado = ?", arrayOf(telefoneNormalizado))

    override fun removerPorId(id: Long): Boolean =
        writableDatabase.delete("usuarios", "id = ?", arrayOf(id.toString())) > 0

    override fun listarPorPerfil(perfil: PerfilUsuario): List<Usuario> {
        val lista = mutableListOf<Usuario>()
        readableDatabase.query(
            "usuarios",
            null,
            "perfil = ?",
            arrayOf(perfil.codigo),
            null,
            null,
            "nome_completo ASC"
        ).use { cursor ->
            while (cursor.moveToNext()) {
                lista.add(cursorParaUsuario(cursor))
            }
        }
        return lista
    }

    private fun buscarUsuario(where: String, args: Array<String>): Usuario? {
        readableDatabase.query("usuarios", null, where, args, null, null, null).use { cursor ->
            if (cursor.moveToFirst()) {
                return cursorParaUsuario(cursor)
            }
        }
        return null
    }

    private fun cursorParaUsuario(cursor: Cursor): Usuario {
        val codigoPerfil = cursor.getString(cursor.getColumnIndexOrThrow("perfil"))
        val perfil = if (codigoPerfil == PerfilUsuario.DIRETOR.codigo) {
            PerfilUsuario.DIRETOR
        } else {
            PerfilUsuario.ASSOCIADO
        }
        return Usuario(
            id = cursor.getLong(cursor.getColumnIndexOrThrow("id")),
            perfil = perfil,
            nomeCompleto = cursor.getString(cursor.getColumnIndexOrThrow("nome_completo")),
            nomeUsuario = cursor.getString(cursor.getColumnIndexOrThrow("nome_usuario")),
            email = cursor.getString(cursor.getColumnIndexOrThrow("email")),
            telefoneNormalizado = cursor.getString(cursor.getColumnIndexOrThrow("telefone_normalizado")),
            nivelCorrida = NivelCorrida.porCodigo(
                cursor.getString(cursor.getColumnIndexOrThrow("nivel_corrida"))
            ),
            senhaHash = cursor.getString(cursor.getColumnIndexOrThrow("senha_hash"))
        )
    }

    override fun salvar(comunicado: Comunicado): Comunicado {
        val valores = ContentValues().apply {
            put("titulo", comunicado.titulo)
            put("categoria", comunicado.categoria)
            put("mensagem", comunicado.mensagem)
            put("autor", comunicado.autor)
            put("data_publicacao", comunicado.dataPublicacao)
        }
        val id = writableDatabase.insertOrThrow("comunicados", null, valores)
        return comunicado.copy(id = id)
    }

    override fun listarTodos(): List<Comunicado> {
        val lista = mutableListOf<Comunicado>()
        readableDatabase.query(
            "comunicados",
            null,
            null,
            null,
            null,
            null,
            "id DESC"
        ).use { cursor ->
            while (cursor.moveToNext()) {
                lista.add(
                    Comunicado(
                        id = cursor.getLong(cursor.getColumnIndexOrThrow("id")),
                        titulo = cursor.getString(cursor.getColumnIndexOrThrow("titulo")),
                        categoria = cursor.getString(cursor.getColumnIndexOrThrow("categoria")),
                        mensagem = cursor.getString(cursor.getColumnIndexOrThrow("mensagem")),
                        autor = cursor.getString(cursor.getColumnIndexOrThrow("autor")),
                        dataPublicacao = cursor.getString(cursor.getColumnIndexOrThrow("data_publicacao"))
                    )
                )
            }
        }
        return lista
    }
}
