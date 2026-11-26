"""Funzioni di sicurezza per hashing password, verifica credenziali e ruoli."""

from werkzeug.security import check_password_hash, generate_password_hash
from exceptions import AuthorizationError, ValidationError

def normalize_email(raw_email: str) -> str:
    """Normalizza l'indirizzo email rimuovendo spazi esterni e convertendo in minuscolo."""
    return raw_email.strip().lower()


def hash_password(plain_password: str) -> str:
    """Genera un hash sicuro della password tramite Werkzeug."""
    if not plain_password or not plain_password.strip():
        raise ValidationError("La password non può essere vuota.")
    return generate_password_hash(plain_password)


def verify_password(password_hash: str, plain_password: str) -> bool:
    """Verifica una password in chiaro contro l'hash salvato nel database."""
    if not password_hash or not plain_password:
        return False
    return check_password_hash(password_hash, plain_password)


def is_admin_role(role_name: str | None) -> bool:
    """Verifica se il ruolo corrisponde ad amministratore ('admin')."""
    if not role_name:
        return False
    return role_name.strip().lower() == "admin"


def require_admin(role_name: str | None) -> None:
    """Solleva un errore di autorizzazione se l'utente non ha ruolo admin."""
    if not is_admin_role(role_name):
        raise AuthorizationError(
            "Accesso negato: questa sezione è riservata agli utenti con ruolo 'admin'."
        )