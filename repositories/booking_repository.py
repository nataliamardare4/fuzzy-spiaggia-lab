"""Operazioni SQLite sulla tabella bookings (prenotazioni online)."""

import sqlite3
from typing import Any
from exceptions import BeachClubError, ConflictError

def is_spot_booked_on_date(
    connection: sqlite3.Connection,
    spot_id: int,
    booking_date: str,
    exclude_booking_id: int | None = None,
) -> bool:
    """Verifica se esiste già una prenotazione confermata per la postazione nella data indicata."""
    query = """
        SELECT 1
        FROM bookings
        WHERE spot_id = ?
          AND booking_date = ?
          AND status = 'confirmed'
    """
    params: list[Any] = [spot_id, booking_date]

    if exclude_booking_id is not None:
        query += " AND id != ?"
        params.append(exclude_booking_id)

    query += " LIMIT 1;"

    try:
        row = connection.execute(query, params).fetchone()
        return row is not None
    except sqlite3.Error as exc:
        raise BeachClubError(
            "Errore SQL durante la verifica di disponibilità della postazione."
        ) from exc


def create_booking(
    connection: sqlite3.Connection,
    user_id: int,
    spot_id: int,
    booking_date: str,
    guests_count: int,
    total_price: float,
    status: str = "confirmed",
    notes: str = "",
) -> int:
    """Inserisce una nuova prenotazione e restituisce il suo ID."""
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO bookings (
                    user_id, spot_id, booking_date, guests_count, total_price, status, notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (user_id, spot_id, booking_date, guests_count, total_price, status, notes),
            )
            return int(cursor.lastrowid)
    except sqlite3.IntegrityError as exc:
        raise ConflictError(
            "Impossibile creare la prenotazione: verifica utente, postazione e dati inseriti."
        ) from exc
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante il salvataggio della prenotazione.") from exc


def get_all_bookings(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    """Restituisce tutte le prenotazioni con dettagli di utente e postazione."""
    try:
        rows = connection.execute(
            """
            SELECT b.id, b.user_id, u.username, u.email,
                   b.spot_id, s.code AS spot_code, s.zone AS spot_zone,
                   b.booking_date, b.guests_count, b.total_price,
                   b.status, b.notes, b.created_at
            FROM bookings AS b
            INNER JOIN users AS u ON b.user_id = u.id
            INNER JOIN beach_spots AS s ON b.spot_id = s.id
            ORDER BY b.booking_date DESC, b.id DESC;
            """
        ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la lettura delle prenotazioni.") from exc

def get_bookings_by_user(
    connection: sqlite3.Connection, user_id: int
) -> list[dict[str, Any]]:
    """Restituisce le prenotazioni associate a uno specifico utente."""
    try:
        rows = connection.execute(
            """
            SELECT b.id, b.user_id, u.username, u.email,
                   b.spot_id, s.code AS spot_code, s.zone AS spot_zone,
                   b.booking_date, b.guests_count, b.total_price,
                   b.status, b.notes, b.created_at
            FROM bookings AS b
            INNER JOIN users AS u ON b.user_id = u.id
            INNER JOIN beach_spots AS s ON b.spot_id = s.id
            WHERE b.user_id = ?
            ORDER BY b.booking_date DESC, b.id DESC;
            """,
            (user_id,),
        ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise BeachClubError(
            "Errore SQL durante la lettura delle prenotazioni dell'utente."
        ) from exc


def get_booking_by_id(
    connection: sqlite3.Connection, booking_id: int
) -> dict[str, Any] | None:
    """Recupera una singola prenotazione per ID."""
    try:
        row = connection.execute(
            """
            SELECT b.id, b.user_id, u.username, u.email,
                   b.spot_id, s.code AS spot_code, s.zone AS spot_zone,
                   b.booking_date, b.guests_count, b.total_price,
                   b.status, b.notes, b.created_at
            FROM bookings AS b
            INNER JOIN users AS u ON b.user_id = u.id
            INNER JOIN beach_spots AS s ON b.spot_id = s.id
            WHERE b.id = ?;
            """,
            (booking_id,),
        ).fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la ricerca prenotazione per ID.") from exc


def search_bookings(
    connection: sqlite3.Connection,
    keyword: str,
    user_id: int | None = None,
) -> list[dict[str, Any]]:
    """Cerca prenotazioni per codice postazione, zona, username, data o stato."""
    pattern = f"%{keyword}%"
    query = """
        SELECT b.id, b.user_id, u.username, u.email,
               b.spot_id, s.code AS spot_code, s.zone AS spot_zone,
               b.booking_date, b.guests_count, b.total_price,
               b.status, b.notes, b.created_at
        FROM bookings AS b
        INNER JOIN users AS u ON b.user_id = u.id
        INNER JOIN beach_spots AS s ON b.spot_id = s.id
        WHERE (
            s.code LIKE ?
            OR s.zone LIKE ?
            OR u.username LIKE ?
            OR b.booking_date LIKE ?
            OR b.status LIKE ?
        )
    """
    params: list[Any] = [pattern, pattern, pattern, pattern, pattern]

    if user_id is not None:
        query += " AND b.user_id = ?"
        params.append(user_id)

    query += " ORDER BY b.booking_date DESC, b.id DESC;"

    try:
        rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la ricerca prenotazioni.") from exc


def update_booking(
    connection: sqlite3.Connection,
    booking_id: int,
    spot_id: int,
    booking_date: str,
    guests_count: int,
    total_price: float,
    status: str,
    notes: str,
) -> bool:
    """Aggiorna i dati di una prenotazione esistente."""
    try:
        with connection:
            cursor = connection.execute(
                """
                UPDATE bookings
                SET spot_id = ?, booking_date = ?, guests_count = ?,
                    total_price = ?, status = ?, notes = ?
                WHERE id = ?;
                """,
                (spot_id, booking_date, guests_count, total_price, status, notes, booking_id),
            )
            return cursor.rowcount > 0
    except sqlite3.IntegrityError as exc:
        raise ConflictError(
            "Impossibile aggiornare la prenotazione: dati non validi o postazione inesistente."
        ) from exc
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante l'aggiornamento della prenotazione.") from exc

def delete_booking(connection: sqlite3.Connection, booking_id: int) -> bool:
    """Elimina definitivamente una prenotazione per ID."""
    try:
        with connection:
            cursor = connection.execute(
                "DELETE FROM bookings WHERE id = ?;", (booking_id,)
            )
            return cursor.rowcount > 0
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante l'eliminazione della prenotazione.") from exc