package br.com.saolourencorun.domain

import java.security.MessageDigest
import java.security.SecureRandom
import javax.crypto.SecretKeyFactory
import javax.crypto.spec.PBEKeySpec

/** Utilitários puros de normalização, classificação e proteção de credenciais. */
object ValidadorCredenciais {
    private val regexEmail = Regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$")
    private val regexUsuario = Regex("^[a-z0-9._-]{3,40}$")
    private val regexCaracteresTelefone = Regex("^[\\d\\s()+-]+$")
    private const val ITERACOES_PBKDF2 = 65_536
    private const val TAMANHO_CHAVE_BITS = 256

    fun normalizarTelefone(telefone: String): String =
        telefone.filter { it.isDigit() }

    fun classificarIdentificador(identificador: String): TipoIdentificador {
        val limpo = identificador.trim()
        if (limpo.contains("@")) {
            return TipoIdentificador.EMAIL
        }
        val digitos = normalizarTelefone(limpo)
        if (digitos.length >= 8 && regexCaracteresTelefone.matches(limpo)) {
            return TipoIdentificador.TELEFONE
        }
        return TipoIdentificador.NOME_USUARIO
    }

    fun emailValido(email: String): Boolean =
        regexEmail.matches(email.trim().lowercase())

    fun nomeUsuarioValido(nomeUsuario: String): Boolean =
        regexUsuario.matches(nomeUsuario.trim().lowercase())

    fun telefoneValido(telefone: String): Boolean {
        val digitos = normalizarTelefone(telefone)
        return digitos.length in 10..13
    }

    fun gerarHashSenha(senha: String, saltHexOpcional: String? = null): String {
        val salt = if (saltHexOpcional != null) {
            hexParaBytes(saltHexOpcional)
        } else {
            ByteArray(16).also { SecureRandom().nextBytes(it) }
        }
        val spec = PBEKeySpec(senha.toCharArray(), salt, ITERACOES_PBKDF2, TAMANHO_CHAVE_BITS)
        val factory = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
        val derived = factory.generateSecret(spec).encoded
        return "pbkdf2_sha256\$$ITERACOES_PBKDF2\$${bytesParaHex(salt)}\$${bytesParaHex(derived)}"
    }

    fun verificarSenha(senha: String, hashArmazenado: String): Boolean {
        val partes = hashArmazenado.split("$")
        if (partes.size != 4 || partes[0] != "pbkdf2_sha256") {
            return false
        }
        val iteracoes = partes[1].toIntOrNull() ?: return false
        val salt = try {
            hexParaBytes(partes[2])
        } catch (_: IllegalArgumentException) {
            return false
        }
        val esperado = try {
            hexParaBytes(partes[3])
        } catch (_: IllegalArgumentException) {
            return false
        }
        val spec = PBEKeySpec(senha.toCharArray(), salt, iteracoes, esperado.size * 8)
        val factory = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
        val derivado = factory.generateSecret(spec).encoded
        return MessageDigest.isEqual(derivado, esperado)
    }

    private fun bytesParaHex(bytes: ByteArray): String =
        bytes.joinToString("") { "%02x".format(it) }

    private fun hexParaBytes(hex: String): ByteArray {
        require(hex.length % 2 == 0) { "Hex inválido" }
        return ByteArray(hex.length / 2) { indice ->
            hex.substring(indice * 2, indice * 2 + 2).toInt(16).toByte()
        }
    }
}
