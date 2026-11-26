"""Operazioni SQLite sulla tabella beach_spots (postazioni del beach club)."""

import sqlite3
from typing import Any
from exceptions import BeachClubError, ConflictError

def create_beach_spot(
    connection: sqlite3.Connection,
    code: str,
    zone: str,
    daily_price: float,
    is_active: int = 1,
) -> int:
    """Inserisce una nuova postazione spiaggia e restituisce il suo ID."""
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO beach_spots (code, zone, daily_price, is_active)
                VALUES (?, ?, ?, ?);
                """,
                (code, zone, daily_price, is_active),
            )
            return int(cursor.lastrowid)
    except sqlite3.IntegrityError as exc:
        raise ConflictError(
            f"Impossibile creare la postazione '{code}': codice già presente o dati non validi."
        ) from exc
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la creazione della postazione.") from exc


def get_all_beach_spots(
    connection: sqlite3.Connection, only_active: bool = False
) -> list[dict[str, Any]]:
    """Restituisce le postazioni spiaggia, opzionalmente solo quelle attive."""
    query = """
        SELECT id, code, zone, daily_price, is_active
        FROM beach_spots
    """
    params: list[Any] = []
    if only_active:
        query += " WHERE is_active = 1"
    query += " ORDER BY code ASC;"

    try:
        rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la lettura delle postazioni.") from exc


def get_beach_spot_by_id(
    connection: sqlite3.Connection, spot_id: int
) -> dict[str, Any] | None:
    """Recupera una postazione per ID."""
    try:
        row = connection.execute(
            """
            SELECT id, code, zone, daily_price, is_active
            FROM beach_spots
            WHERE id = ?;
            """,
            (spot_id,),
        ).fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la ricerca postazione per ID.") from exc


def search_beach_spots(
    connection: sqlite3.Connection,
    keyword: str,
    booking_date: str | None = None,
    only_available: bool = False,
) -> list[dict[str, Any]]:
    """Cerca postazioni per codice o zona, filtrando per disponibilità nella data indicata."""
    pattern = f"%{keyword}%"
    query = """
        SELECT s.id, s.code, s.zone, s.daily_price, s.is_active
        FROM beach_spots AS s
        WHERE (s.code LIKE ? OR s.zone LIKE ?)
    """
    params: list[Any] = [pattern, pattern]

    if only_available and booking_date:
        query += """
            AND s.is_active = 1
            AND NOT EXISTS (
                SELECT 1
                FROM bookings AS b
                WHERE b.spot_id = s.id
                  AND b.booking_date = ?
                  AND b.status = 'confirmed'
            )
        """
        params.append(booking_date)

    query += " ORDER BY s.code ASC;"

    try:
        rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la ricerca delle postazioni.") from exc


def update_beach_spot(
    connection: sqlite3.Connection,
    spot_id: int,
    code: str,
    zone: str,
    daily_price: float,
    is_active: int,
) -> bool:
    """Aggiorna i dati di una postazione esistente."""
    try:
        with connection:
            cursor = connection.execute(
                """
                UPDATE beach_spots
                SET code = ?, zone = ?, daily_price = ?, is_active = ?
                WHERE id = ?;
                """,
                (code, zone, daily_price, is_active, spot_id),
            )
            return cursor.rowcount > 0
    except sqlite3.IntegrityError as exc:
        raise ConflictError(
            f"Impossibile aggiornare: il codice '{code}' è già utilizzato o i valori non sono validi."
        ) from exc
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante l'aggiornamento della postazione.") from exc


def delete_beach_spot(connection: sqlite3.Connection, spot_id: int) -> bool:
    """Elimina una postazione per ID se non ha prenotazioni collegate."""
    try:
        with connection:
            cursor = connection.execute(
                "DELETE FROM beach_spots WHERE id = ?;", (spot_id,)
            )
            return cursor.rowcount > 0
    except sqlite3.IntegrityError as exc:
        raise ConflictError(
            "Impossibile eliminare la postazione: esistono prenotazioni associate."
        ) from exc
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante l'eliminazione della postazione.") from exc