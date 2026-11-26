"""Operazioni SQLite sulla tabella roles."""

import sqlite3
from typing import Any
from exceptions import BeachClubError, ConflictError

def create_role(connection: sqlite3.Connection, name: str, description: str) -> int:
    """Inserisce un nuovo ruolo e restituisce il suo ID."""
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO roles (name, description)
                VALUES (?, ?);
                """,
                (name, description),
            )
            return int(cursor.lastrowid)
    except sqlite3.IntegrityError as exc:
        raise ConflictError(f"Il ruolo '{name}' esiste già.") from exc
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la creazione del ruolo.") from exc


def get_all_roles(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    """Restituisce tutti i ruoli ordinati per nome."""
    try:
        rows = connection.execute(
            "SELECT id, name, description FROM roles ORDER BY name ASC;"
        ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la lettura dei ruoli.") from exc


def get_role_by_id(connection: sqlite3.Connection, role_id: int) -> dict[str, Any] | None:
    """Cerca un ruolo per ID."""
    try:
        row = connection.execute(
            "SELECT id, name, description FROM roles WHERE id = ?;",
            (role_id,),
        ).fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la ricerca del ruolo per ID.") from exc


def get_role_by_name(connection: sqlite3.Connection, name: str) -> dict[str, Any] | None:
    """Cerca un ruolo per nome esatto."""
    try:
        row = connection.execute(
            "SELECT id, name, description FROM roles WHERE LOWER(name) = LOWER(?);",
            (name,),
        ).fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la ricerca del ruolo per nome.") from exc


def search_roles(connection: sqlite3.Connection, keyword: str) -> list[dict[str, Any]]:
    """Cerca ruoli il cui nome o descrizione contiene la parola chiave."""
    pattern = f"%{keyword}%"
    try:
        rows = connection.execute(
            """
            SELECT id, name, description
            FROM roles
            WHERE name LIKE ? OR description LIKE ?
            ORDER BY name ASC;
            """,
            (pattern, pattern),
        ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la ricerca dei ruoli.") from exc


def update_role(
    connection: sqlite3.Connection, role_id: int, name: str, description: str
) -> bool:
    """Aggiorna nome e descrizione di un ruolo esistente."""
    try:
        with connection:
            cursor = connection.execute(
                """
                UPDATE roles
                SET name = ?, description = ?
                WHERE id = ?;
                """,
                (name, description, role_id),
            )
            return cursor.rowcount > 0
    except sqlite3.IntegrityError as exc:
        raise ConflictError(f"Impossibile aggiornare: il ruolo '{name}' è già in uso.") from exc
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante l'aggiornamento del ruolo.") from exc


def delete_role(connection: sqlite3.Connection, role_id: int) -> bool:
    """Elimina un ruolo per ID se non referenziato da utenti."""
    try:
        with connection:
            cursor = connection.execute("DELETE FROM roles WHERE id = ?;", (role_id,))
            return cursor.rowcount > 0
    except sqlite3.IntegrityError as exc:
        raise ConflictError(
            "Impossibile eliminare il ruolo: ci sono utenti associati a questo ruolo."
        ) from exc
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante l'eliminazione del ruolo.") from exc