"""Punto d'ingresso dell'applicazione SQL + Python + Werkzeug per il beach club."""

import sqlite3
from typing import Any

from config.paths import get_database_path
from database.connection import create_connection
from database.schema import initialize_database
from repositories.role_repository import get_role_by_name
from repositories.user_repository import create_user, get_all_users
from security.auth import hash_password, normalize_email
from ui.menu import run_cli_application
from exceptions import BeachClubError


def _ensure_initial_admin(connection: sqlite3.Connection) -> None:
    """Crea un account admin predefinito solo se non esiste ancora alcun utente nel DB."""
    existing_users = get_all_users(connection)
    if existing_users:
        return

    admin_role = get_role_by_name(connection, "admin")
    if admin_role is None:
        return

    create_user(
        connection=connection,
        username="admin_spiaggia",
        email=normalize_email("admin@fuzzyspiaggia.it"),
        password_hash=hash_password("AdminSpiaggia2026!"),
        role_id=int(admin_role["id"]),
    )


def main() -> None:
    """Inizializza il percorso DB con pathlib, il database e il menu interattivo."""
    db_path = get_database_path()
    connection: sqlite3.Connection | None = None

    try:
        connection = create_connection(db_path)
        initialize_database(connection)
        _ensure_initial_admin(connection)
        run_cli_application(connection)
    except (BeachClubError, sqlite3.Error) as exc:
        print(f"Errore di inizializzazione: {exc}")
    except Exception as exc:
        print(f"Errore inatteso: {exc}")
    finally:
        if connection is not None:
            try:
                connection.close()
            except sqlite3.Error:
                pass


def _unused_typing_anchor(_: dict[str, Any] | None = None) -> None:
    """Mantiene l'import Any disponibile per estensioni future."""


if __name__ == "__main__":
    main()