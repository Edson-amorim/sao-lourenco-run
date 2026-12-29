"""Regras de negócio de seleção de perfil e autenticação (usuário, e-mail ou telefone)."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets

from sao_lourenco_run.auth.models import VALID_PROFILES, UserAccount
from sao_lourenco_run.auth.repository import UserRepository
from sao_lourenco_run.members.models import VALID_PACE_LEVELS

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_REGEX = re.compile(r"^[a-z0-9._-]{3,40}$")
PHONE_ALLOWED_CHARS_REGEX = re.compile(r"^[\d\s()+-]+$")
PBKDF2_ITERATIONS = 120_000


class AuthValidationError(ValueError):
    """Erro de validação nos dados de cadastro ou login."""


class ProfileRequiredError(AuthValidationError):
    """Erro lançado quando o usuário tenta fazer login sem escolher um perfil antes."""


class ProfileMismatchError(PermissionError):
    """Erro lançado quando a conta existe, mas pertence a outro perfil."""


class InvalidCredentialsError(PermissionError):
    """Erro lançado quando o identificador ou a senha são inválidos."""


class DuplicateAccountError(ValueError):
    """Erro lançado quando nome de usuário, e-mail ou telefone já está em uso."""


class DirectorOnlyError(PermissionError):
    """Erro lançado quando alguém sem perfil Diretor tenta cadastrar ou remover usuários."""


class UserNotFoundError(LookupError):
    """Erro lançado quando o usuário informado para remoção não existe."""


def normalize_phone(phone: str) -> str:
    """Remove máscara, espaços e sinais, mantendo apenas dígitos do telefone."""
    return re.sub(r"\D+", "", phone or "")


def classify_identifier(identifier: str) -> str:
    """Classifica um identificador de login como email, telefone ou nome_usuario."""
    clean = (identifier or "").strip()
    if "@" in clean:
        return "email"
    digits = normalize_phone(clean)
    if digits and PHONE_ALLOWED_CHARS_REGEX.match(clean) and len(digits) >= 8:
        return "telefone"
    return "nome_usuario"


def hash_password(password: str, salt_hex: str | None = None) -> str:
    """Gera hash seguro PBKDF2-HMAC-SHA256 usando a biblioteca padrão do Python."""
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Valida a senha em tempo constante contra o hash armazenado."""
    try:
        algorithm, iterations_str, salt_hex, expected_hex = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_str)
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            iterations,
        ).hex()
        return hmac.compare_digest(derived, expected_hex)
    except (ValueError, TypeError):
        return False


class AuthService:
    """Orquestra escolha obrigatória de perfil, cadastro e login multi-identificador."""

    def __init__(self, repository: UserRepository) -> None:
        self.repository = repository

    @staticmethod
    def validate_profile(selected_profile: str) -> str:
        clean_profile = (selected_profile or "").strip().lower()
        if not clean_profile:
            raise ProfileRequiredError(
                "Antes do login, escolha o perfil de acesso: Diretor ou Associado."
            )
        if clean_profile not in VALID_PROFILES:
            raise ProfileRequiredError(
                "Perfil inválido. Escolha Diretor ou Associado antes de fazer login."
            )
        return clean_profile

    def ensure_default_director(
        self,
        *,
        name: str,
        username: str,
        email: str,
        phone: str,
        password: str,
    ) -> UserAccount:
        """Garante de forma idempotente que existe uma conta inicial de Diretor."""
        clean_username = username.strip().lower()
        existing = self.repository.find_by_username(clean_username)
        if existing is not None:
            return existing
        return self._create_validated_user(
            role="diretor",
            name=name,
            username=clean_username,
            email=email,
            phone=phone,
            password=password,
            pace_level="intermediario",
        )

    def _create_validated_user(
        self,
        *,
        role: str,
        name: str,
        username: str,
        email: str,
        phone: str,
        password: str,
        pace_level: str = "iniciante",
    ) -> UserAccount:
        clean_role = self.validate_profile(role)
        clean_name = (name or "").strip()
        if len(clean_name) < 2:
            raise AuthValidationError("Informe o nome completo com pelo menos 2 caracteres.")

        clean_username = (username or "").strip().lower()
        if not USERNAME_REGEX.match(clean_username):
            raise AuthValidationError(
                "O nome de usuário deve ter entre 3 e 40 caracteres usando letras, números, ponto, traço ou sublinhado."
            )

        clean_email = (email or "").strip().lower()
        if not EMAIL_REGEX.match(clean_email):
            raise AuthValidationError("Informe um endereço de e-mail válido.")

        clean_phone = normalize_phone(phone)
        if clean_phone and not (10 <= len(clean_phone) <= 13):
            raise AuthValidationError("Informe um telefone válido com DDD (10 a 13 dígitos).")

        clean_pace = (pace_level or "iniciante").strip().lower()
        if clean_pace not in VALID_PACE_LEVELS:
            raise AuthValidationError(
                "Nível de corrida inválido. Escolha iniciante, intermediário ou avançado."
            )

        if len(password or "") < 6:
            raise AuthValidationError("A senha deve ter pelo menos 6 caracteres.")

        if self.repository.find_by_username(clean_username) is not None:
            raise DuplicateAccountError("Este nome de usuário já está cadastrado.")
        if self.repository.find_by_email(clean_email) is not None:
            raise DuplicateAccountError("Este e-mail já está cadastrado.")
        if clean_phone and self.repository.find_by_phone(clean_phone) is not None:
            raise DuplicateAccountError("Este telefone já está cadastrado.")

        return self.repository.create_user(
            role=clean_role,
            name=clean_name,
            username=clean_username,
            email=clean_email,
            phone=clean_phone,
            password_hash=hash_password(password),
            pace_level=clean_pace,
        )

    def register_associate_by_director(
        self,
        *,
        actor_role: str,
        name: str,
        username: str,
        email: str,
        phone: str = "",
        password: str,
        pace_level: str = "iniciante",
    ) -> dict[str, object]:
        """Cadastra um novo associado exigindo que o solicitante tenha perfil Diretor."""
        if (actor_role or "").strip().lower() != "diretor":
            raise DirectorOnlyError(
                "Apenas o perfil Diretor pode cadastrar novos associados."
            )
        account = self._create_validated_user(
            role="associado",
            name=name,
            username=username,
            email=email,
            phone=phone,
            password=password,
            pace_level=pace_level,
        )
        return account.to_public_dict()

    def register_director_by_director(
        self,
        *,
        actor_role: str,
        name: str,
        username: str,
        email: str,
        phone: str = "",
        password: str,
        pace_level: str = "intermediario",
    ) -> dict[str, object]:
        """Cadastra um novo diretor exigindo que o solicitante tenha perfil Diretor."""
        if (actor_role or "").strip().lower() != "diretor":
            raise DirectorOnlyError(
                "Apenas o perfil Diretor pode cadastrar novos diretores."
            )
        account = self._create_validated_user(
            role="diretor",
            name=name,
            username=username,
            email=email,
            phone=phone,
            password=password,
            pace_level=pace_level,
        )
        return account.to_public_dict()

    def list_directors_by_director(self, *, actor_role: str) -> list[dict[str, object]]:
        """Lista os diretores ativos (ação exclusiva do perfil Diretor)."""
        if (actor_role or "").strip().lower() != "diretor":
            raise DirectorOnlyError(
                "Apenas o perfil Diretor pode consultar a lista de diretores."
            )
        return [u.to_public_dict() for u in self.repository.list_by_role("diretor")]

    def register_user(
        self,
        *,
        role: str = "associado",
        name: str,
        username: str,
        email: str,
        phone: str = "",
        password: str,
        pace_level: str = "iniciante",
    ) -> dict[str, object]:
        """Cadastra uma conta validada e retorna seus dados públicos."""
        account = self._create_validated_user(
            role=role,
            name=name,
            username=username,
            email=email,
            phone=phone,
            password=password,
            pace_level=pace_level,
        )
        return account.to_public_dict()

    def _find_account_by_identifier(self, identifier: str) -> tuple[UserAccount | None, str]:
        clean = (identifier or "").strip()
        if not clean:
            raise AuthValidationError(
                "Informe seu nome de usuário, e-mail ou telefone para entrar."
            )

        kind = classify_identifier(clean)
        if kind == "email":
            return self.repository.find_by_email(clean.lower()), kind
        if kind == "telefone":
            return self.repository.find_by_phone(normalize_phone(clean)), kind
        return self.repository.find_by_username(clean.lower()), kind

    def authenticate(
        self,
        selected_profile: str,
        identifier: str,
        password: str,
    ) -> dict[str, object]:
        """Autentica exigindo perfil pré-selecionado, identificador (usuário/e-mail/telefone) e senha."""
        profile = self.validate_profile(selected_profile)
        if not (password or ""):
            raise AuthValidationError("Informe sua senha para entrar.")

        account, identifier_type = self._find_account_by_identifier(identifier)
        if account is None or not verify_password(password, account.password_hash):
            raise InvalidCredentialsError(
                "Credenciais inválidas. Confira o nome de usuário, e-mail ou telefone e a senha."
            )

        if account.role != profile:
            perfil_correto = "Diretor" if account.role == "diretor" else "Associado"
            perfil_tentado = "Diretor" if profile == "diretor" else "Associado"
            raise ProfileMismatchError(
                f"Esta conta pertence ao perfil {perfil_correto}, não ao perfil {perfil_tentado}. "
                "Volte e selecione o perfil correto antes de entrar."
            )

        token = secrets.token_urlsafe(32)
        self.repository.create_session(token=token, user_id=account.id)
        return {
            "token": token,
            "identifier_type": identifier_type,
            "selected_profile": profile,
            "user": account.to_public_dict(),
        }

    def get_user_by_token(self, token: str) -> UserAccount | None:
        return self.repository.find_user_by_token(token)

    def logout(self, token: str) -> None:
        if token:
            self.repository.delete_session(token)

    def remove_user_by_director(
        self,
        *,
        actor_role: str,
        target_user_id: int,
    ) -> dict[str, object]:
        """
        Remove uma conta de associado ou de diretor (própria conta ao sair da diretoria
        ou removida por outro diretor), exigindo perfil Diretor, garantindo pelo menos
        um diretor ativo e preservando todo o histórico criado antes da saída.
        """
        if (actor_role or "").strip().lower() != "diretor":
            raise DirectorOnlyError(
                "Apenas o perfil Diretor pode remover usuários."
            )

        target = self.repository.find_by_id(target_user_id)
        if target is None:
            raise UserNotFoundError("Usuário não encontrado para remoção.")

        if target.role == "diretor" and self.repository.count_by_role("diretor") <= 1:
            raise AuthValidationError(
                "Não é possível remover o único diretor ativo. "
                "Cadastre outro diretor antes de sair da diretoria."
            )

        self.repository.delete_user(target.id)
        return target.to_public_dict()
