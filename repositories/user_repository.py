"""Operazioni SQLite sulla tabella users in join con roles."""

import sqlite3
from typing import Any
from exceptions import BeachClubError, ConflictError

def create_user(
    connection: sqlite3.Connection,
    username: str,
    email: str,
    password_hash: str,
    role_id: int,
) -> int:
    """Inserisce un nuovo utente e restituisce il suo ID."""
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO users (username, email, password_hash, role_id)
                VALUES (?, ?, ?, ?);
                """,
                (username, email, password_hash, role_id),
            )
            return int(cursor.lastrowid)
    except sqlite3.IntegrityError as exc:
        raise ConflictError(
            "Username, email già registrata oppure ruolo non valido."
        ) from exc
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la registrazione dell'utente.") from exc


def get_all_users(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    """Restituisce tutti gli utenti con il nome del relativo ruolo."""
    try:
        rows = connection.execute(
            """
            SELECT u.id, u.username, u.email, u.role_id, r.name AS role_name, u.created_at
            FROM users AS u
            INNER JOIN roles AS r ON u.role_id = r.id
            ORDER BY u.id ASC;
            """
        ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la lettura degli utenti.") from exc


def get_user_by_id(connection: sqlite3.Connection, user_id: int) -> dict[str, Any] | None:
    """Recupera un utente per ID includendo password_hash e ruolo."""
    try:
        row = connection.execute(
            """
            SELECT u.id, u.username, u.email, u.password_hash, u.role_id,
                   r.name AS role_name, u.created_at
            FROM users AS u
            INNER JOIN roles AS r ON u.role_id = r.id
            WHERE u.id = ?;
            """,
            (user_id,),
        ).fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la ricerca utente per ID.") from exc


def get_user_by_email(connection: sqlite3.Connection, normalized_email: str) -> dict[str, Any] | None:
    """Recupera un utente tramite email normalizzata in minuscolo."""
    try:
        row = connection.execute(
            """
            SELECT u.id, u.username, u.email, u.password_hash, u.role_id,
                   r.name AS role_name, u.created_at
            FROM users AS u
            INNER JOIN roles AS r ON u.role_id = r.id
            WHERE u.email = ?;
            """,
            (normalized_email,),
        ).fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la ricerca utente per email.") from exc


def search_users(connection: sqlite3.Connection, keyword: str) -> list[dict[str, Any]]:
    """Cerca utenti per username, email o nome ruolo."""
    pattern = f"%{keyword}%"
    try:
        rows = connection.execute(
            """
            SELECT u.id, u.username, u.email, u.role_id, r.name AS role_name, u.created_at
            FROM users AS u
            INNER JOIN roles AS r ON u.role_id = r.id
            WHERE u.username LIKE ? OR u.email LIKE ? OR r.name LIKE ?
            ORDER BY u.username ASC;
            """,
            (pattern, pattern, pattern),
        ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante la ricerca utenti.") from exc


def update_user(
    connection: sqlite3.Connection,
    user_id: int,
    username: str,
    email: str,
    role_id: int,
    password_hash: str | None = None,
) -> bool:
    """Aggiorna i dati di un utente (e opzionalmente l'hash password)."""
    try:
        with connection:
            if password_hash is not None:
                cursor = connection.execute(
                    """
                    UPDATE users
                    SET username = ?, email = ?, role_id = ?, password_hash = ?
                    WHERE id = ?;
                    """,
                    (username, email, role_id, password_hash, user_id),
                )
            else:
                cursor = connection.execute(
                    """
                    UPDATE users
                    SET username = ?, email = ?, role_id = ?
                    WHERE id = ?;
                    """,
                    (username, email, role_id, user_id),
                )
            return cursor.rowcount > 0
    except sqlite3.IntegrityError as exc:
        raise ConflictError(
            "Impossibile aggiornare: username o email già in uso da un altro utente."
        ) from exc
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante l'aggiornamento dell'utente.") from exc


def delete_user(connection: sqlite3.Connection, user_id: int) -> bool:
    """Elimina un utente per ID."""
    try:
        with connection:
            cursor = connection.execute("DELETE FROM users WHERE id = ?;", (user_id,))
            return cursor.rowcount > 0
    except sqlite3.Error as exc:
        raise BeachClubError("Errore SQL durante l'eliminazione dell'utente.") from exc