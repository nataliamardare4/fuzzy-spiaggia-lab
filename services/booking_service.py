"""Logica di business e validazione per le prenotazioni online (bookings)."""

from datetime import datetime
import sqlite3
from typing import Any
from exceptions import (
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)

from repositories.beach_spot_repository import get_beach_spot_by_id
from repositories.booking_repository import (
    create_booking,
    delete_booking,
    get_all_bookings,
    get_booking_by_id,
    get_bookings_by_user,
    is_spot_booked_on_date,
    search_bookings,
    update_booking,
)
from security.auth import is_admin_role, require_admin

_ALLOWED_STATUSES = ("confirmed", "cancelled")
_MAX_GUESTS_PER_SPOT = 6


def _validate_booking_date(raw_date: str) -> str:
    """Valida una data nel formato ISO YYYY-MM-DD."""
    cleaned = raw_date.strip()
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d")
    except ValueError as exc:
        raise ValidationError(
            "Data prenotazione non valida: usa il formato YYYY-MM-DD (es. 2027-06-15)."
        ) from exc
    return parsed.strftime("%Y-%m-%d")


def _validate_guests_count(guests_count: int) -> int:
    """Valida il numero di ospiti per la postazione."""
    if isinstance(guests_count, bool) or not isinstance(guests_count, int):
        raise ValidationError("Il numero di ospiti deve essere un numero intero.")
    if guests_count < 1 or guests_count > _MAX_GUESTS_PER_SPOT:
        raise ValidationError(
            f"Il numero di ospiti deve essere compreso tra 1 e {_MAX_GUESTS_PER_SPOT}."
        )
    return guests_count


def _validate_status(status: str) -> str:
    """Valida lo stato della prenotazione ('confirmed' o 'cancelled')."""
    cleaned = status.strip().lower()
    if cleaned not in _ALLOWED_STATUSES:
        raise ValidationError(
            "Stato prenotazione non valido: usa 'confirmed' oppure 'cancelled'."
        )
    return cleaned

def _validate_notes(notes: str) -> str:
    """Valida e ripulisce le note della prenotazione."""
    cleaned = notes.strip()
    if len(cleaned) > 250:
        raise ValidationError("Le note non possono superare i 250 caratteri.")
    return cleaned


def _calculate_total_price(daily_price: float, guests_count: int, status: str) -> float:
    """Calcola il totale giornaliero (0.0 se cancellata; maggiorazione leggera oltre 4 ospiti)."""
    if status == "cancelled":
        return 0.0
    extra_guest_fee = 5.0 * max(0, guests_count - 4)
    return round(float(daily_price) + extra_guest_fee, 2)


def add_booking(
    connection: sqlite3.Connection,
    actor_id: int,
    actor_role: str | None,
    spot_id: int,
    booking_date: str,
    guests_count: int,
    notes: str = "",
    target_user_id: int | None = None,
) -> dict[str, Any]:
    """Crea una nuova prenotazione verificando postazione attiva e disponibilità."""
    if spot_id <= 0:
        raise ValidationError("L'ID della postazione deve essere un numero intero positivo.")

    admin = is_admin_role(actor_role)
    if target_user_id is not None and target_user_id != actor_id and not admin:
        raise AuthorizationError(
            "Accesso negato: solo un amministratore può creare prenotazioni per altri utenti."
        )
    owner_user_id = target_user_id if target_user_id is not None else actor_id
    if owner_user_id <= 0:
        raise ValidationError("L'ID utente deve essere un numero intero positivo.")

    spot = get_beach_spot_by_id(connection, spot_id)
    if spot is None:
        raise NotFoundError(f"La postazione con ID {spot_id} non esiste.")
    if spot["is_active"] != 1:
        raise ConflictError(
            f"La postazione '{spot['code']}' non è attiva e non può essere prenotata."
        )

    valid_date = _validate_booking_date(booking_date)
    valid_guests = _validate_guests_count(guests_count)
    valid_notes = _validate_notes(notes)

    if is_spot_booked_on_date(connection, spot_id=spot_id, booking_date=valid_date):
        raise ConflictError(
            f"La postazione '{spot['code']}' risulta già prenotata nella data {valid_date}."
        )

    total_price = _calculate_total_price(
        daily_price=spot["daily_price"],
        guests_count=valid_guests,
        status="confirmed",
    )

    new_booking_id = create_booking(
        connection=connection,
        user_id=owner_user_id,
        spot_id=spot_id,
        booking_date=valid_date,
        guests_count=valid_guests,
        total_price=total_price,
        status="confirmed",
        notes=valid_notes,
    )
    created = get_booking_by_id(connection, new_booking_id)
    if created is None:
        raise NotFoundError("Prenotazione creata ma non recuperabile dal database.")
    return created


def list_bookings(
    connection: sqlite3.Connection, actor_id: int, actor_role: str | None
) -> list[dict[str, Any]]:
    """Restituisce tutte le prenotazioni per admin oppure solo quelle dell'utente corrente."""
    if is_admin_role(actor_role):
        return get_all_bookings(connection)
    return get_bookings_by_user(connection, actor_id)


def list_all_bookings_admin(
    connection: sqlite3.Connection, actor_role: str | None
) -> list[dict[str, Any]]:
    """Restituisce tutte le prenotazioni del beach club (riservato ad admin)."""
    require_admin(actor_role)
    return get_all_bookings(connection)


def find_booking_by_id(
    connection: sqlite3.Connection,
    actor_id: int,
    actor_role: str | None,
    booking_id: int,
) -> dict[str, Any]:
    """Recupera una prenotazione per ID verificando i permessi di accesso."""
    if booking_id <= 0:
        raise ValidationError("L'ID prenotazione deve essere un numero intero positivo.")
    booking = get_booking_by_id(connection, booking_id)
    if booking is None:
        raise NotFoundError(f"Nessuna prenotazione trovata con ID {booking_id}.")
    if not is_admin_role(actor_role) and booking["user_id"] != actor_id:
        raise AuthorizationError(
            "Accesso negato: puoi visualizzare solo le tue prenotazioni."
        )
    return booking


def find_bookings_by_keyword(
    connection: sqlite3.Connection,
    actor_id: int,
    actor_role: str | None,
    keyword: str,
) -> list[dict[str, Any]]:
    """Cerca prenotazioni per parola chiave (limitata alle proprie per utenti non admin)."""
    cleaned = keyword.strip()
    if not cleaned:
        raise ValidationError("Inserisci una parola chiave per cercare le prenotazioni.")
    scoped_user_id = None if is_admin_role(actor_role) else actor_id
    return search_bookings(connection, keyword=cleaned, user_id=scoped_user_id)


def edit_booking(
    connection: sqlite3.Connection,
    actor_id: int,
    actor_role: str | None,
    booking_id: int,
    spot_id: int,
    booking_date: str,
    guests_count: int,
    status: str,
    notes: str = "",
) -> dict[str, Any]:
    """Aggiorna una prenotazione esistente verificando proprietà, disponibilità e prezzi."""
    existing = find_booking_by_id(connection, actor_id, actor_role, booking_id)

    if spot_id <= 0:
        raise ValidationError("L'ID della postazione deve essere un numero intero positivo.")
    spot = get_beach_spot_by_id(connection, spot_id)
    if spot is None:
        raise NotFoundError(f"La postazione con ID {spot_id} non esiste.")

    valid_date = _validate_booking_date(booking_date)
    valid_guests = _validate_guests_count(guests_count)
    valid_status = _validate_status(status)
    valid_notes = _validate_notes(notes)

    if valid_status == "confirmed" and spot["is_active"] != 1:
        raise ConflictError(
            f"Impossibile confermare: la postazione '{spot['code']}' non è attiva."
        )

    if valid_status == "confirmed" and is_spot_booked_on_date(
        connection=connection,
        spot_id=spot_id,
        booking_date=valid_date,
        exclude_booking_id=booking_id,
    ):
        raise ConflictError(
            f"La postazione '{spot['code']}' è già prenotata nella data {valid_date}."
        )

    total_price = _calculate_total_price(
        daily_price=spot["daily_price"],
        guests_count=valid_guests,
        status=valid_status,
    )

    updated = update_booking(
        connection=connection,
        booking_id=booking_id,
        spot_id=spot_id,
        booking_date=valid_date,
        guests_count=valid_guests,
        total_price=total_price,
        status=valid_status,
        notes=valid_notes,
    )
    if not updated and existing is None:
        raise ConflictError(f"Aggiornamento non riuscito per la prenotazione {booking_id}.")

    refreshed = get_booking_by_id(connection, booking_id)
    if refreshed is None:
        raise NotFoundError("Prenotazione aggiornata ma non recuperabile dal database.")
    return refreshed


def remove_booking(
    connection: sqlite3.Connection,
    actor_id: int,
    actor_role: str | None,
    booking_id: int,
) -> bool:
    """Elimina definitivamente una prenotazione (proprietario oppure admin)."""
    find_booking_by_id(connection, actor_id, actor_role, booking_id)
    deleted = delete_booking(connection, booking_id)
    if not deleted:
        raise ConflictError(f"Eliminazione non riuscita per la prenotazione {booking_id}.")
    return True