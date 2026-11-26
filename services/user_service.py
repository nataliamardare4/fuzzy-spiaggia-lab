"""Logica di business, validazione e autenticazione per la tabella users."""

import re
import sqlite3
from typing import Any
from exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)

from repositories.role_repository import get_role_by_id
from repositories.user_repository import (
    create_user,
    delete_user,
    get_all_users,
    get_user_by_email,
    get_user_by_id,
    search_users,
    update_user,
)
from security.auth import (
    hash_password,
    is_admin_role,
    normalize_email,
    require_admin,
    verify_password,
)
from services.role_service import resolve_default_user_role_id

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")


def _validate_username(username: str) -> str:
    """Valida e ripulisce lo username."""
    cleaned = username.strip()
    if not _USERNAME_PATTERN.match(cleaned):
        raise ValidationError(
            "Username non valido: usa 3-30 caratteri (lettere, numeri, '_', '.', '-')."
        )
    return cleaned


def _validate_and_normalize_email(email: str) -> str:
    """Valida il formato dell'email e la normalizza interamente in minuscolo."""
    normalized = normalize_email(email)
    if not normalized or not _EMAIL_PATTERN.match(normalized):
        raise ValidationError("Indirizzo email non valido.")
    return normalized


def _validate_plain_password(password: str) -> str:
    """Valida i requisiti minimi della password in chiaro prima dell'hashing."""
    if len(password) < 6:
        raise ValidationError("La password deve contenere almeno 6 caratteri.")
    return password


def register_user(
    connection: sqlite3.Connection,
    username: str,
    email: str,
    plain_password: str,
    role_id: int | None = None,
    actor_role: str | None = None,
) -> dict[str, Any]:
    """Registra un nuovo utente con email normalizzata e password hashata con Werkzeug."""
    valid_username = _validate_username(username)
    valid_email = _validate_and_normalize_email(email)
    valid_password = _validate_plain_password(plain_password)

    if role_id is not None:
        if not is_admin_role(actor_role):
            raise AuthorizationError(
                "Solo un amministratore può assegnare un ruolo specifico alla creazione."
            )
        role_row = get_role_by_id(connection, role_id)
        if role_row is None:
            raise NotFoundError(f"Il ruolo con ID {role_id} non esiste.")
        target_role_id = role_id
    else:
        target_role_id = resolve_default_user_role_id(connection)

    password_hash = hash_password(valid_password)
    new_user_id = create_user(
        connection=connection,
        username=valid_username,
        email=valid_email,
        password_hash=password_hash,
        role_id=target_role_id,
    )
    created_user = get_user_by_id(connection, new_user_id)
    if created_user is None:
        raise NotFoundError("Utente creato ma non recuperabile dal database.")
    created_user.pop("password_hash", None)
    return created_user


def authenticate_user(
    connection: sqlite3.Connection, email: str, plain_password: str
) -> dict[str, Any]:
    """Autentica un utente tramite email normalizzata e check_password_hash."""
    normalized_email = _validate_and_normalize_email(email)
    if not plain_password:
        raise ValidationError("Inserisci la password per effettuare l'accesso.")

    user = get_user_by_email(connection, normalized_email)
    if user is None or not verify_password(user["password_hash"], plain_password):
        raise AuthenticationError("Credenziali non valide: email o password errate.")

    safe_user = dict(user)
    safe_user.pop("password_hash", None)
    return safe_user


def list_all_users(
    connection: sqlite3.Connection, actor_role: str | None
) -> list[dict[str, Any]]:
    """Restituisce l'elenco completo degli utenti (riservato ad admin)."""
    require_admin(actor_role)
    return get_all_users(connection)


def find_user_by_id(
    connection: sqlite3.Connection,
    actor_id: int,
    actor_role: str | None,
    target_user_id: int,
) -> dict[str, Any]:
    """Recupera i dati di un utente (l'admin può vedere chiunque, l'utente solo se stesso)."""
    if target_user_id <= 0:
        raise ValidationError("L'ID utente deve essere un numero intero positivo.")
    if not is_admin_role(actor_role) and actor_id != target_user_id:
        raise AuthorizationError(
            "Accesso negato: puoi visualizzare solo il tuo profilo utente."
        )
    user = get_user_by_id(connection, target_user_id)
    if user is None:
        raise NotFoundError(f"Nessun utente trovato con ID {target_user_id}.")
    safe_user = dict(user)
    safe_user.pop("password_hash", None)
    return safe_user


def search_users_by_keyword(
    connection: sqlite3.Connection, actor_role: str | None, keyword: str
) -> list[dict[str, Any]]:
    """Cerca utenti per username, email o ruolo (riservato ad admin)."""
    require_admin(actor_role)
    cleaned = keyword.strip()
    if not cleaned:
        raise ValidationError("Inserisci un termine di ricerca per gli utenti.")
    return search_users(connection, cleaned)


def edit_user(
    connection: sqlite3.Connection,
    actor_id: int,
    actor_role: str | None,
    target_user_id: int,
    username: str,
    email: str,
    role_id: int | None = None,
    new_plain_password: str | None = None,
) -> dict[str, Any]:
    """Aggiorna i dati di un utente (solo admin può cambiare ruolo o modificare altri utenti)."""
    if target_user_id <= 0:
        raise ValidationError("L'ID utente deve essere un numero intero positivo.")

    current_user = get_user_by_id(connection, target_user_id)
    if current_user is None:
        raise NotFoundError(f"Nessun utente trovato con ID {target_user_id}.")

    admin = is_admin_role(actor_role)
    if not admin and actor_id != target_user_id:
        raise AuthorizationError(
            "Accesso negato: puoi modificare solo il tuo account."
        )

    valid_username = _validate_username(username)
    valid_email = _validate_and_normalize_email(email)

    if role_id is not None and role_id != current_user["role_id"]:
        if not admin:
            raise AuthorizationError(
                "Solo un amministratore può modificare il ruolo di un utente."
            )
        role_row = get_role_by_id(connection, role_id)
        if role_row is None:
            raise NotFoundError(f"Il ruolo con ID {role_id} non esiste.")
        target_role_id = role_id
    else:
        target_role_id = int(current_user["role_id"])

    password_hash: str | None = None
    if new_plain_password is not None and new_plain_password != "":
        valid_password = _validate_plain_password(new_plain_password)
        password_hash = hash_password(valid_password)

    updated = update_user(
        connection=connection,
        user_id=target_user_id,
        username=valid_username,
        email=valid_email,
        role_id=target_role_id,
        password_hash=password_hash,
    )
    if not updated:
        raise ConflictError(f"Aggiornamento non riuscito per l'utente con ID {target_user_id}.")

    refreshed = get_user_by_id(connection, target_user_id)
    if refreshed is None:
        raise NotFoundError("Utente aggiornato ma non recuperabile dal database.")
    safe_user = dict(refreshed)
    safe_user.pop("password_hash", None)
    return safe_user


def remove_user(
    connection: sqlite3.Connection,
    actor_id: int,
    actor_role: str | None,
    target_user_id: int,
) -> bool:
    """Elimina un utente (l'admin può eliminare altri account, l'utente può eliminare il proprio)."""
    if target_user_id <= 0:
        raise ValidationError("L'ID utente deve essere un numero intero positivo.")

    target = get_user_by_id(connection, target_user_id)
    if target is None:
        raise NotFoundError(f"Nessun utente trovato con ID {target_user_id}.")

    admin = is_admin_role(actor_role)
    if not admin and actor_id != target_user_id:
        raise AuthorizationError(
            "Accesso negato: non puoi eliminare l'account di un altro utente."
        )
    if admin and actor_id == target_user_id:
        raise ConflictError(
            "Per sicurezza non puoi eliminare il tuo stesso account admin mentre sei connesso."
        )

    deleted = delete_user(connection, target_user_id)
    if not deleted:
        raise ConflictError(f"Eliminazione non riuscita per l'utente con ID {target_user_id}.")
    return True