"""Logica di business e validazione per la gestione dei ruoli."""

import sqlite3
from typing import Any
from exceptions import NotFoundError, ValidationError

from repositories.role_repository import (
    create_role,
    delete_role,
    get_all_roles,
    get_role_by_id,
    get_role_by_name,
    search_roles,
    update_role,
)
from security.auth import require_admin


def _validate_role_fields(name: str, description: str) -> tuple[str, str]:
    """Valida e normalizza nome e descrizione di un ruolo."""
    cleaned_name = name.strip().lower()
    cleaned_description = description.strip()

    if len(cleaned_name) < 2 or len(cleaned_name) > 30:
        raise ValidationError("Il nome del ruolo deve avere tra 2 e 30 caratteri.")
    if not cleaned_name.replace("_", "").isalnum():
        raise ValidationError(
            "Il nome del ruolo può contenere solo lettere, numeri o underscore."
        )
    if len(cleaned_description) < 4 or len(cleaned_description) > 150:
        raise ValidationError(
            "La descrizione del ruolo deve avere tra 4 e 150 caratteri."
        )
    return cleaned_name, cleaned_description


def add_role(
    connection: sqlite3.Connection,
    actor_role: str | None,
    name: str,
    description: str,
) -> int:
    """Crea un nuovo ruolo (riservato ad admin)."""
    require_admin(actor_role)
    valid_name, valid_description = _validate_role_fields(name, description)
    return create_role(connection, valid_name, valid_description)


def list_roles(
    connection: sqlite3.Connection, actor_role: str | None
) -> list[dict[str, Any]]:
    """Restituisce tutti i ruoli (riservato ad admin)."""
    require_admin(actor_role)
    return get_all_roles(connection)


def find_role_by_id(
    connection: sqlite3.Connection, actor_role: str | None, role_id: int
) -> dict[str, Any]:
    """Recupera un ruolo per ID o solleva ValueError se assente (riservato ad admin)."""
    require_admin(actor_role)
    if role_id <= 0:
        raise ValueError("L'ID del ruolo deve essere un numero intero positivo.")
    role = get_role_by_id(connection, role_id)
    if role is None:
        raise ValueError(f"Nessun ruolo trovato con ID {role_id}.")
    return role


def find_role_by_id(
    connection: sqlite3.Connection, actor_role: str | None, role_id: int
) -> dict[str, Any]:
    """Recupera un ruolo per ID o solleva NotFoundError se assente (riservato ad admin)."""
    require_admin(actor_role)
    if role_id <= 0:
        raise ValidationError("L'ID del ruolo deve essere un numero intero positivo.")
    role = get_role_by_id(connection, role_id)
    if role is None:
        raise NotFoundError(f"Nessun ruolo trovato con ID {role_id}.")
    return role


def edit_role(
    connection: sqlite3.Connection,
    actor_role: str | None,
    role_id: int,
    name: str,
    description: str,
) -> bool:
    """Aggiorna un ruolo esistente (riservato ad admin)."""
    require_admin(actor_role)
    existing = find_role_by_id(connection, actor_role, role_id)
    valid_name, valid_description = _validate_role_fields(name, description)
    if existing["name"] in ("admin", "user") and valid_name != existing["name"]:
        raise ValueError(
            f"Non è consentito rinominare il ruolo di sistema '{existing['name']}'."
        )
    updated = update_role(connection, role_id, valid_name, valid_description)
    if not updated:
        raise ValueError(f"Aggiornamento non riuscito per il ruolo con ID {role_id}.")
    return True


def remove_role(
    connection: sqlite3.Connection, actor_role: str | None, role_id: int
) -> bool:
    """Elimina un ruolo non di sistema e non referenziato (riservato ad admin)."""
    require_admin(actor_role)
    existing = find_role_by_id(connection, actor_role, role_id)
    if existing["name"] in ("admin", "user"):
        raise ValueError(
            f"Impossibile eliminare il ruolo predefinito '{existing['name']}'."
        )
    deleted = delete_role(connection, role_id)
    if not deleted:
        raise ValueError(f"Nessun ruolo eliminato per l'ID {role_id}.")
    return True


def resolve_default_user_role_id(connection: sqlite3.Connection) -> int:
    """Restituisce l'ID del ruolo 'user' per le nuove registrazioni."""
    role = get_role_by_name(connection, "user")
    if role is None:
        raise RuntimeError(
            "Ruolo predefinito 'user' non trovato nel database."
        )
    return int(role["id"])