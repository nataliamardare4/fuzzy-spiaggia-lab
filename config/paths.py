"""Configurazione dinamica dei percorsi del progetto tramite pathlib."""

from pathlib import Path


def get_project_root() -> Path:
    """Restituisce la cartella radice del progetto FUZZY_SPIAGGIA."""
    return Path(__file__).resolve().parent.parent


def get_database_path(db_filename: str = "beach_club_bookings.db") -> Path:
    """Restituisce il percorso completo del file SQLite e crea la cartella dati se serve."""
    data_dir: Path = get_project_root() / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / db_filename