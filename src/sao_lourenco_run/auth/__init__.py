"""Módulo de autenticação e perfis de acesso do São Lourenço Run."""

from sao_lourenco_run.auth.models import VALID_PROFILES, UserAccount
from sao_lourenco_run.auth.repository import UserRepository
from sao_lourenco_run.auth.service import (
    AuthService,
    AuthValidationError,
    DirectorOnlyError,
    DuplicateAccountError,
    InvalidCredentialsError,
    ProfileMismatchError,
    ProfileRequiredError,
    UserNotFoundError,
    classify_identifier,
    normalize_phone,
)

__all__ = [
    "VALID_PROFILES",
    "UserAccount",
    "UserRepository",
    "AuthService",
    "AuthValidationError",
    "DirectorOnlyError",
    "DuplicateAccountError",
    "InvalidCredentialsError",
    "ProfileMismatchError",
    "ProfileRequiredError",
    "UserNotFoundError",
    "classify_identifier",
    "normalize_phone",
]
