# Fuzzy Spiaggia — Beach Club Online Booking System

[Italiano](#italiano) | [English](#english)

---

## Italiano

### Scopo del progetto
Fuzzy Spiaggia è un'applicazione da terminale (CLI) sviluppata in Python e SQLite per gestire le prenotazioni online di uno stabilimento balneare (beach club). Gli utenti registrati possono consultare le postazioni spiaggia disponibili, cercare per codice, zona o disponibilità in una determinata data e gestire le proprie prenotazioni. Gli utenti con ruolo amministratore (`admin`) dispongono di un'area dedicata per gestire postazioni, utenti, ruoli e prenotazioni dell'intera struttura.

### Stack tecnologico
* Linguaggio: Python 3.12+
* Database relazionale: SQLite (`sqlite3`)
* Sicurezza e hashing password: `Werkzeug` (`werkzeug.security`)
* Percorsi dinamici: `pathlib.Path`
* Controllo versione: Git e GitHub

### Pacchetti principali e ruolo nel progetto
* `Werkzeug` (`werkzeug.security`): fornisce `generate_password_hash()` e `check_password_hash()` per creare hash sicuri con *salt* casuale alla registrazione o all'aggiornamento password e verificare le credenziali in fase di login senza salvare password in chiaro.
* `sqlite3` (Standard Library): gestisce la connessione al database SQLite, abilita i vincoli di integrità referenziale (`PRAGMA foreign_keys = ON;`), coordina le transazioni e protegge da SQL injection tramite query parametrizzate.
* `pathlib` (Standard Library): costruisce in modo dinamico e portabile il percorso del file database (`data/beach_club_bookings.db`) a partire dalla radice del progetto.
* `re` e `datetime` (Standard Library): validano il formato di email, username, codici postazione e date (`YYYY-MM-DD`).
* `typing` (Standard Library): aggiunge annotazioni di tipo (*type hinting*) su funzioni e moduli.

### Struttura del progetto e scelte architetturali
Il progetto segue una separazione a strati (*layered architecture*) con delegazione chiara delle responsabilità: i moduli di accesso dati e logica di business non stampano direttamente su terminale e non gestiscono l'input/output.

* `config/paths.py`: risoluzione dinamica del percorso del database tramite `pathlib.Path`.
* `database/connection.py` e `database/schema.py`: connessione SQLite con `PRAGMA foreign_keys = ON;`, creazione delle quattro tabelle (`roles`, `users`, `beach_spots`, `bookings`) e popolamento iniziale dei ruoli (`admin`, `user`).
* `security/auth.py`: normalizzazione delle email in minuscolo, funzioni di hashing/verifica password con Werkzeug e controllo del ruolo amministratore.
* `repositories/`: query SQL parametrizzate per CRUD e ricerca su `roles`, `users`, `beach_spots` e `bookings`.
* `services/`: validazioni di input, regole di business (blocco doppie prenotazioni sulla stessa postazione nella stessa data, calcolo tariffe, controllo proprietà delle prenotazioni per gli utenti `user`, protezione delle operazioni admin) e propagazione di eccezioni (`ValueError`, `PermissionError`, `RuntimeError`).
* `ui/menu.py` e `main.py`: avvio dell'applicazione, eventuale creazione dell'account amministratore iniziale a database vuoto, menu interattivo CLI e gestione centralizzata degli errori tramite `try ... except` per evitare blocchi o crash improvvisi.
* Sicurezza e anti-enumerazione: in fase di login viene restituito un messaggio generico in caso di credenziali errate, evitando di esporre se un indirizzo email sia presente o meno nel database.

### Come clonare e usare il progetto

1. Clona il repository:
   `git clone https://github.com/nataliamardare4/fuzzy-spiaggia-lab.git`
   `cd fuzzy-spiaggia-lab`

2. Crea e attiva un ambiente virtuale Python:
   * Windows (PowerShell):
     `python -m venv .venv`
     `.\.venv\Scripts\Activate.ps1`
   * macOS / Linux:
     `python3 -m venv .venv`
     `source .venv/bin/activate`

3. Installa i pacchetti necessari:
   `pip install -r requirements.txt`

4. Avvia l'applicazione:
   `python main.py`

> Nota sulle credenziali iniziali (solo per test locale): al primo avvio, se il database è vuoto, il programma crea un account amministrativo iniziale di prova (`admin@fuzzyspiaggia.it`) configurato in `main.py` per consentire subito i test didattici. In un ambiente reale non bisogna mai lasciare credenziali predefinite o password cablate nel codice: è consigliato cambiarla subito o gestirla tramite variabili d'ambiente (es. `.env` escluso tramite `.gitignore`).

---

## English

### Project Purpose
Fuzzy Spiaggia is a Python and SQLite command-line application (CLI) built to manage online bookings for a beach club. Registered users can view active beach spots, search by code, zone, or availability on a given date, and manage their own bookings. Administrators (`admin`) have access to a dedicated section to manage beach spots, users, roles, and bookings across the facility.

### Tech Stack
* Language: Python 3.12+
* Relational Database: SQLite (`sqlite3`)
* Security & Password Hashing: `Werkzeug` (`werkzeug.security`)
* Dynamic Path Handling: `pathlib.Path`
* Version Control: Git & GitHub

### Key Packages & Responsibilities
* `Werkzeug` (`werkzeug.security`): provides `generate_password_hash()` and `check_password_hash()` to create salted password hashes upon user registration/password updates and verify credentials at login without storing plaintext passwords.
* `sqlite3` (Standard Library): manages the SQLite connection, enforces referential integrity (`PRAGMA foreign_keys = ON;`), coordinates transactions, and uses parameterized queries to prevent SQL injection.
* `pathlib` (Standard Library): dynamically resolves the database file path (`data/beach_club_bookings.db`) from the project root.
* `re` and `datetime` (Standard Library): validate email formats, usernames, spot codes, and ISO dates (`YYYY-MM-DD`).
* `typing` (Standard Library): provides static type hints across functions and modules.

### Project Structure & Architecture Choices
The application follows a layered architecture with strict separation of concerns: data access and business logic modules do not print to the terminal or handle user input/output directly.

* `config/paths.py`: dynamic database path resolution via `pathlib.Path`.
* `database/connection.py` and `database/schema.py`: SQLite connection with `PRAGMA foreign_keys = ON;`, creation of the four tables (`roles`, `users`, `beach_spots`, `bookings`), and initial seeding of roles (`admin`, `user`).
* `security/auth.py`: lowercase email normalization, Werkzeug password hashing/verification helpers, and admin role guards.
* `repositories/`: parameterized SQL queries for CRUD and search across `roles`, `users`, `beach_spots`, and `bookings`.
* `services/`: input validation, business rules (preventing double bookings on the same spot and date, pricing calculation, booking ownership checks for `user` accounts, admin operation checks), and exception propagation (`ValueError`, `PermissionError`, `RuntimeError`).
* `ui/menu.py` and `main.py`: application startup, optional initial admin account creation on an empty database, interactive CLI menu, and centralized error handling via `try ... except` so the application never crashes unexpectedly.
* Security & anti-enumeration: failed login attempts return a generic error message regardless of whether the email or password is wrong, preventing account enumeration.

### How to Clone & Run

1. Clone the repository:
   `git clone https://github.com/nataliamardare4/fuzzy-spiaggia-lab.git`
   `cd fuzzy-spiaggia-lab`

2. Create and activate a Python virtual environment:
   * Windows (PowerShell):
     `python -m venv .venv`
     `.\.venv\Scripts\Activate.ps1`
   * macOS / Linux:
     `python3 -m venv .venv`
     `source .venv/bin/activate`

3. Install dependencies:
   `pip install -r requirements.txt`

4. Run the application:
   `python main.py`

> Note on initial credentials (local testing only): on first launch with an empty database, the application seeds an initial local test administrator account (`admin@fuzzyspiaggia.it`) defined in `main.py` for educational testing. In real-world deployments, hardcoded default credentials should never be used—change the password immediately or load secrets via environment variables (such as a `.env` file ignored by `.gitignore`).