"""Gestione della connessione SQLite per il database del beach club."""

import sqlite3
from pathlib import Path


def create_connection(db_path: Path) -> sqlite3.Connection:
    """Apre una connessione SQLite configurata con chiavi esterne attive."""
    try:
        connection = sqlite3.connect(db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON;")
        return connection
    except sqlite3.Error as exc:
        raise RuntimeError(
            f"Impossibile aprire la connessione al database '{db_path.name}'."
        ) from exc