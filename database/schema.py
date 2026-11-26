"""Definizione dello schema SQLite e popolamento iniziale dei ruoli base."""

import sqlite3


def initialize_database(connection: sqlite3.Connection) -> None:
    """Crea le tabelle principali e inserisce i ruoli predefiniti ('admin', 'user')."""
    try:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT NOT NULL
                );
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role_id INTEGER NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (role_id) REFERENCES roles (id)
                        ON UPDATE CASCADE
                        ON DELETE RESTRICT
                );
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS beach_spots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL UNIQUE,
                    zone TEXT NOT NULL,
                    daily_price REAL NOT NULL CHECK (daily_price > 0),
                    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
                );
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS bookings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    spot_id INTEGER NOT NULL,
                    booking_date TEXT NOT NULL,
                    guests_count INTEGER NOT NULL CHECK (guests_count > 0),
                    total_price REAL NOT NULL CHECK (total_price >= 0),
                    status TEXT NOT NULL DEFAULT 'confirmed'
                        CHECK (status IN ('confirmed', 'cancelled')),
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                        ON UPDATE CASCADE
                        ON DELETE CASCADE,
                    FOREIGN KEY (spot_id) REFERENCES beach_spots (id)
                        ON UPDATE CASCADE
                        ON DELETE RESTRICT
                );
                """
            )
            connection.executemany(
                """
                INSERT OR IGNORE INTO roles (name, description)
                VALUES (?, ?);
                """,
                [
                    ("admin", "Amministratore con accesso completo e sezione gestionale"),
                    ("user", "Utente registrato per consultazione e prenotazioni online"),
                ],
            )
    except sqlite3.Error as exc:
        raise RuntimeError(
            "Errore durante l'inizializzazione dello schema del database."
        ) from exc