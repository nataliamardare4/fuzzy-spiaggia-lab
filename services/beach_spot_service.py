"""Logica di business e validazione per le postazioni del beach club (beach_spots)."""

import re
import sqlite3
from typing import Any
from exceptions import (
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)

from repositories.beach_spot_repository import (
    create_beach_spot,
    delete_beach_spot,
    get_all_beach_spots,
    get_beach_spot_by_id,
    search_beach_spots,
    update_beach_spot,
)
from security.auth import is_admin_role, require_admin

_SPOT_CODE_PATTERN = re.compile(r"^[A-Z0-9_-]{2,15}$")


def _validate_spot_fields(
    code: str,
    zone: str,
    daily_price: float,
    is_active: int,
) -> tuple[str, str, float, int]:
    """Valida e normalizza codice, zona, prezzo giornaliero e stato attivo."""
    cleaned_code = code.strip().upper()
    cleaned_zone = zone.strip()

    if not _SPOT_CODE_PATTERN.match(cleaned_code):
        raise ValidationError(
            "Codice postazione non valido: usa 2-15 caratteri (lettere maiuscole, numeri, '-', '_')."
        )
    if len(cleaned_zone) < 2 or len(cleaned_zone) > 60:
        raise ValidationError("La zona deve avere tra 2 e 60 caratteri.")
    if isinstance(daily_price, bool) or not isinstance(daily_price, (int, float)):
        raise ValidationError("Il prezzo giornaliero deve essere un valore numerico.")

    price_value = round(float(daily_price), 2)
    if price_value <= 0:
        raise ValidationError("Il prezzo giornaliero deve essere maggiore di zero.")

    if is_active not in (0, 1):
        raise ValidationError("Lo stato attivo deve essere 1 (attiva) o 0 (non attiva).")

    return cleaned_code, cleaned_zone, price_value, int(is_active)


def add_beach_spot(
    connection: sqlite3.Connection,
    actor_role: str | None,
    code: str,
    zone: str,
    daily_price: float,
    is_active: int = 1,
) -> dict[str, Any]:
    """Crea una nuova postazione spiaggia (riservato ad admin)."""
    require_admin(actor_role)
    valid_code, valid_zone, valid_price, valid_active = _validate_spot_fields(
        code, zone, daily_price, is_active
    )
    new_id = create_beach_spot(
        connection=connection,
        code=valid_code,
        zone=valid_zone,
        daily_price=valid_price,
        is_active=valid_active,
    )
    created = get_beach_spot_by_id(connection, new_id)
    if created is None:
        raise NotFoundError("Postazione creata ma non recuperabile dal database.")
    return created


def list_beach_spots(
    connection: sqlite3.Connection, actor_role: str | None
) -> list[dict[str, Any]]:
    """Restituisce le postazioni (l'admin vede tutte, l'utente solo quelle attive)."""
    only_active = not is_admin_role(actor_role)
    return get_all_beach_spots(connection, only_active=only_active)


def find_beach_spot_by_id(
    connection: sqlite3.Connection, actor_role: str | None, spot_id: int
) -> dict[str, Any]:
    """Recupera una postazione per ID o solleva NotFoundError se assente."""
    if spot_id <= 0:
        raise ValidationError("L'ID della postazione deve essere un numero intero positivo.")
    spot = get_beach_spot_by_id(connection, spot_id)
    if spot is None:
        raise NotFoundError(f"Nessuna postazione trovata con ID {spot_id}.")
    if not is_admin_role(actor_role) and spot["is_active"] != 1:
        raise AuthorizationError(
            "Accesso negato: la postazione richiesta non è attualmente attiva."
        )
    return spot


def find_beach_spots_by_keyword(
    connection: sqlite3.Connection,
    actor_role: str | None,
    keyword: str,
    booking_date: str | None = None,
    only_available: bool = False,
) -> list[dict[str, Any]]:
    """Cerca postazioni per parola chiave ed eventuale disponibilità su una data."""
    cleaned_keyword = keyword.strip()
    if not cleaned_keyword:
        raise ValidationError("Inserisci una parola chiave (es. codice o zona) per la ricerca.")

    normalized_date: str | None = None
    if booking_date is not None and booking_date.strip() != "":
        normalized_date = booking_date.strip()

    effective_only_available = only_available or not is_admin_role(actor_role)
    return search_beach_spots(
        connection=connection,
        keyword=cleaned_keyword,
        booking_date=normalized_date,
        only_available=effective_only_available,
    )


def edit_beach_spot(
    connection: sqlite3.Connection,
    actor_role: str | None,
    spot_id: int,
    code: str,
    zone: str,
    daily_price: float,
    is_active: int,
) -> dict[str, Any]:
    """Aggiorna i dati di una postazione esistente (riservato ad admin)."""
    require_admin(actor_role)
    find_beach_spot_by_id(connection, actor_role, spot_id)
    valid_code, valid_zone, valid_price, valid_active = _validate_spot_fields(
        code, zone, daily_price, is_active
    )
    updated = update_beach_spot(
        connection=connection,
        spot_id=spot_id,
        code=valid_code,
        zone=valid_zone,
        daily_price=valid_price,
        is_active=valid_active,
    )
    if not updated:
        raise ConflictError(f"Aggiornamento non riuscito per la postazione con ID {spot_id}.")
    refreshed = get_beach_spot_by_id(connection, spot_id)
    if refreshed is None:
        raise NotFoundError("Postazione aggiornata ma non recuperabile dal database.")
    return refreshed


def remove_beach_spot(
    connection: sqlite3.Connection, actor_role: str | None, spot_id: int
) -> bool:
    """Elimina una postazione se priva di prenotazioni collegate (riservato ad admin)."""
    require_admin(actor_role)
    find_beach_spot_by_id(connection, actor_role, spot_id)
    deleted = delete_beach_spot(connection, spot_id)
    if not deleted:
        raise ConflictError(f"Nessuna postazione eliminata per l'ID {spot_id}.")
    return True