"""Interfaccia testuale interattiva da terminale per il beach club e le prenotazioni online."""

import sqlite3
from typing import Any
from exceptions import BeachClubError

from services.beach_spot_service import (
    add_beach_spot,
    edit_beach_spot,
    find_beach_spot_by_id,
    find_beach_spots_by_keyword,
    list_beach_spots,
    remove_beach_spot,
)
from services.booking_service import (
    add_booking,
    edit_booking,
    find_booking_by_id,
    find_bookings_by_keyword,
    list_bookings,
    remove_booking,
)
from services.role_service import (
    add_role,
    edit_role,
    find_role_by_id,
    find_roles_by_keyword,
    list_roles,
    remove_role,
)
from services.user_service import (
    authenticate_user,
    edit_user,
    find_user_by_id,
    list_all_users,
    register_user,
    remove_user,
    search_users_by_keyword,
)


def _prompt_non_empty(label: str) -> str:
    """Chiede una stringa non vuota all'utente."""
    while True:
        value = input(f"{label}: ").strip()
        if value:
            return value
        print("Input non valido: inserisci un valore non vuoto.")


def _prompt_optional_text(label: str) -> str:
    """Chiede un testo opzionale (può essere lasciato vuoto)."""
    return input(f"{label}: ").strip()


def _prompt_int(label: str) -> int:
    """Chiede un numero intero valido gestendo eventuali errori di conversione."""
    while True:
        raw = input(f"{label}: ").strip()
        try:
            return int(raw)
        except ValueError:
            print("Inserisci un numero intero valido.")


def _prompt_float(label: str) -> float:
    """Chiede un numero decimale valido (accetta anche la virgola)."""
    while True:
        raw = input(f"{label}: ").strip().replace(",", ".")
        try:
            return float(raw)
        except ValueError:
            print("Inserisci un numero valido (es. 35.00).")


def _print_spots_table(spots: list[dict[str, Any]]) -> None:
    """Stampa in formato leggibile l'elenco delle postazioni spiaggia."""
    if not spots:
        print("Nessuna postazione trovata.")
        return
    print("\n--- POSTAZIONI BEACH CLUB ---")
    for spot in spots:
        stato = "Attiva" if spot["is_active"] == 1 else "Non attiva"
        print(
            f"ID: {spot['id']} | Codice: {spot['code']} | Zona: {spot['zone']} | "
            f"Prezzo/giorno: EUR {spot['daily_price']:.2f} | Stato: {stato}"
        )


def _print_bookings_table(bookings: list[dict[str, Any]]) -> None:
    """Stampa in formato leggibile l'elenco delle prenotazioni."""
    if not bookings:
        print("Nessuna prenotazione trovata.")
        return
    print("\n--- PRENOTAZIONI ONLINE ---")
    for booking in bookings:
        note_txt = f" | Note: {booking['notes']}" if booking.get("notes") else ""
        print(
            f"ID: {booking['id']} | Data: {booking['booking_date']} | "
            f"Postazione: {booking['spot_code']} ({booking['spot_zone']}) | "
            f"Utente: {booking['username']} | Ospiti: {booking['guests_count']} | "
            f"Totale: EUR {booking['total_price']:.2f} | Stato: {booking['status']}{note_txt}"
        )


def _print_users_table(users: list[dict[str, Any]]) -> None:
    """Stampa in formato leggibile l'elenco utenti."""
    if not users:
        print("Nessun utente trovato.")
        return
    print("\n--- UTENTI REGISTRATI ---")
    for user in users:
        print(
            f"ID: {user['id']} | Username: {user['username']} | "
            f"Email: {user['email']} | Ruolo: {user['role_name']}"
        )


def _print_roles_table(roles: list[dict[str, Any]]) -> None:
    """Stampa in formato leggibile l'elenco dei ruoli."""
    if not roles:
        print("Nessun ruolo trovato.")
        return
    print("\n--- RUOLI DISPONIBILI ---")
    for role in roles:
        print(f"ID: {role['id']} | Ruolo: {role['name']} | Descrizione: {role['description']}")


def _handle_guest_menu(connection: sqlite3.Connection) -> dict[str, Any] | None:
    """Gestisce il menu per utente non autenticato (login o registrazione)."""
    print("\n=== FUZZY SPIAGGIA - ACCESSO ===")
    print("1. Accedi (Login)")
    print("2. Registrati come nuovo utente")
    print("0. Esci dall'applicazione")

    choice = input("Seleziona un'opzione: ").strip()
    if choice == "1":
        email = _prompt_non_empty("Email")
        password = _prompt_non_empty("Password")
        user = authenticate_user(connection, email=email, plain_password=password)
        print(f"\nAccesso effettuato. Benvenuto/a, {user['username']} ({user['role_name']}).")
        return user
    if choice == "2":
        username = _prompt_non_empty("Username")
        email = _prompt_non_empty("Email")
        password = _prompt_non_empty("Password (min. 6 caratteri)")
        created = register_user(
            connection=connection,
            username=username,
            email=email,
            plain_password=password,
        )
        print(
            f"\nRegistrazione completata per '{created['username']}' ({created['email']}). "
            "Ora puoi effettuare il login."
        )
        return None
    if choice == "0":
        return {"_exit": True}

    print("Scelta non valida: riprova.")
    return None


def _handle_spots_and_bookings_menu(
    connection: sqlite3.Connection, current_user: dict[str, Any]
) -> None:
    """Gestisce le operazioni su postazioni spiaggia e prenotazioni online."""
    actor_id = int(current_user["id"])
    actor_role = str(current_user["role_name"])

    while True:
        print("\n=== PRENOTAZIONI & POSTAZIONI BEACH CLUB ===")
        print("1. Visualizza postazioni")
        print("2. Cerca postazioni (per codice/zona o disponibilità in data)")
        print("3. Dettaglio postazione per ID")
        print("4. Nuova prenotazione online")
        print("5. Visualizza prenotazioni (le tue / tutte se admin)")
        print("6. Cerca prenotazioni")
        print("7. Dettaglio prenotazione per ID")
        print("8. Modifica prenotazione")
        print("9. Elimina prenotazione")
        print("0. Torna al menu principale")

        choice = input("Seleziona un'opzione: ").strip()
        try:
            if choice == "1":
                spots = list_beach_spots(connection, actor_role=actor_role)
                _print_spots_table(spots)
            elif choice == "2":
                keyword = _prompt_non_empty("Parola chiave (es. A01, Prima Fila)")
                date_filter = _prompt_optional_text(
                    "Data disponibilità YYYY-MM-DD (invio per saltare)"
                )
                only_avail = False
                if date_filter:
                    ans = input("Mostrare solo libere in questa data? (s/n): ").strip().lower()
                    only_avail = ans in ("s", "si", "y", "yes")
                spots = find_beach_spots_by_keyword(
                    connection=connection,
                    actor_role=actor_role,
                    keyword=keyword,
                    booking_date=date_filter or None,
                    only_available=only_avail,
                )
                _print_spots_table(spots)
            elif choice == "3":
                spot_id = _prompt_int("ID postazione")
                spot = find_beach_spot_by_id(connection, actor_role=actor_role, spot_id=spot_id)
                _print_spots_table([spot])
            elif choice == "4":
                spots = list_beach_spots(connection, actor_role=actor_role)
                _print_spots_table(spots)
                spot_id = _prompt_int("ID postazione da prenotare")
                booking_date = _prompt_non_empty("Data prenotazione (YYYY-MM-DD)")
                guests_count = _prompt_int("Numero ospiti (1-6)")
                notes = _prompt_optional_text("Note opzionali")
                target_user_id: int | None = None
                if actor_role == "admin":
                    custom_uid = _prompt_optional_text(
                        "ID utente per cui prenotare (invio per te stesso)"
                    )
                    if custom_uid:
                        target_user_id = int(custom_uid)
                created = add_booking(
                    connection=connection,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    spot_id=spot_id,
                    booking_date=booking_date,
                    guests_count=guests_count,
                    notes=notes,
                    target_user_id=target_user_id,
                )
                print(
                    f"Prenotazione #{created['id']} confermata per {created['spot_code']} "
                    f"in data {created['booking_date']} (Totale: EUR {created['total_price']:.2f})."
                )
            elif choice == "5":
                bookings = list_bookings(connection, actor_id=actor_id, actor_role=actor_role)
                _print_bookings_table(bookings)
            elif choice == "6":
                keyword = _prompt_non_empty(
                    "Parola chiave (codice, zona, username, data o stato)"
                )
                bookings = find_bookings_by_keyword(
                    connection=connection,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    keyword=keyword,
                )
                _print_bookings_table(bookings)
            elif choice == "7":
                booking_id = _prompt_int("ID prenotazione")
                booking = find_booking_by_id(
                    connection=connection,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    booking_id=booking_id,
                )
                _print_bookings_table([booking])
            elif choice == "8":
                booking_id = _prompt_int("ID prenotazione da modificare")
                current_b = find_booking_by_id(
                    connection=connection,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    booking_id=booking_id,
                )
                spot_id = _prompt_int(f"Nuovo ID postazione [{current_b['spot_id']}]")
                booking_date = (
                    _prompt_optional_text(f"Nuova data YYYY-MM-DD [{current_b['booking_date']}]")
                    or current_b["booking_date"]
                )
                guests_count = _prompt_int(
                    f"Nuovo numero ospiti (1-6) [{current_b['guests_count']}]"
                )
                status = (
                    _prompt_optional_text(
                        f"Stato (confirmed/cancelled) [{current_b['status']}]"
                    )
                    or current_b["status"]
                )
                notes = _prompt_optional_text(f"Nuove note [{current_b['notes']}]")
                updated = edit_booking(
                    connection=connection,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    booking_id=booking_id,
                    spot_id=spot_id,
                    booking_date=booking_date,
                    guests_count=guests_count,
                    status=status,
                    notes=notes,
                )
                print(
                    f"Prenotazione #{updated['id']} aggiornata "
                    f"(Stato: {updated['status']}, Totale: EUR {updated['total_price']:.2f})."
                )
            elif choice == "9":
                booking_id = _prompt_int("ID prenotazione da eliminare")
                confirm = input(
                    f"Confermi l'eliminazione definitiva della prenotazione #{booking_id}? (s/n): "
                ).strip().lower()
                if confirm in ("s", "si", "y", "yes"):
                    remove_booking(
                        connection=connection,
                        actor_id=actor_id,
                        actor_role=actor_role,
                        booking_id=booking_id,
                    )
                    print(f"Prenotazione #{booking_id} eliminata.")
                else:
                    print("Eliminazione annullata.")
            elif choice == "0":
                return
            else:
                print("Scelta non valida.")
        except (BeachClubError, sqlite3.Error) as exc:
            print(f"Operazione non riuscita: {exc}")


def _handle_profile_menu(
    connection: sqlite3.Connection, current_user: dict[str, Any]
) -> dict[str, Any] | None:
    """Gestisce visualizzazione, modifica ed eliminazione del profilo utente corrente."""
    actor_id = int(current_user["id"])
    actor_role = str(current_user["role_name"])

    while True:
        print("\n=== IL MIO PROFILO ===")
        print("1. Visualizza dati profilo")
        print("2. Modifica username / email / password")
        print("3. Elimina il mio account")
        print("0. Torna al menu principale")

        choice = input("Seleziona un'opzione: ").strip()
        try:
            if choice == "1":
                profile = find_user_by_id(
                    connection=connection,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    target_user_id=actor_id,
                )
                _print_users_table([profile])
            elif choice == "2":
                current = find_user_by_id(
                    connection=connection,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    target_user_id=actor_id,
                )
                new_username = (
                    _prompt_optional_text(f"Nuovo username [{current['username']}]")
                    or current["username"]
                )
                new_email = (
                    _prompt_optional_text(f"Nuova email [{current['email']}]")
                    or current["email"]
                )
                new_password = _prompt_optional_text(
                    "Nuova password (lascia vuoto per non cambiarla)"
                )
                updated = edit_user(
                    connection=connection,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    target_user_id=actor_id,
                    username=new_username,
                    email=new_email,
                    new_plain_password=new_password or None,
                )
                print("Profilo aggiornato con successo.")
                return updated
            elif choice == "3":
                confirm = input(
                    "Sei sicuro di voler eliminare definitivamente il tuo account? (s/n): "
                ).strip().lower()
                if confirm in ("s", "si", "y", "yes"):
                    remove_user(
                        connection=connection,
                        actor_id=actor_id,
                        actor_role=actor_role,
                        target_user_id=actor_id,
                    )
                    print("Account eliminato. Verrai disconnesso.")
                    return {"_logged_out": True}
            elif choice == "0":
                return current_user
            else:
                print("Scelta non valida.")
        except (ValueError, PermissionError, RuntimeError, sqlite3.Error) as exc:
            print(f"Errore profilo: {exc}")

    return current_user


def _handle_admin_section(
    connection: sqlite3.Connection, current_user: dict[str, Any]
) -> None:
    """Sezione amministrativa riservata agli utenti con ruolo 'admin'."""
    actor_id = int(current_user["id"])
    actor_role = str(current_user["role_name"])

    if actor_role.lower() != "admin":
        print("Accesso negato: questa sezione è riservata agli utenti con ruolo 'admin'.")
        return

    while True:
        print("\n=== SEZIONE AMMINISTRATIVA (ADMIN) ===")
        print("--- Postazioni Spiaggia (beach_spots) ---")
        print("1. Crea postazione spiaggia")
        print("2. Modifica postazione spiaggia")
        print("3. Elimina postazione spiaggia")
        print("--- Utenti (users) ---")
        print("4. Elenca tutti gli utenti")
        print("5. Cerca utenti")
        print("6. Crea utente con ruolo")
        print("7. Modifica utente / assegna ruolo")
        print("8. Elimina utente")
        print("--- Ruoli (roles) ---")
        print("9. Elenca ruoli")
        print("10. Cerca ruoli")
        print("11. Crea ruolo")
        print("12. Modifica ruolo")
        print("13. Elimina ruolo")
        print("0. Torna al menu principale")

        choice = input("Seleziona un'opzione admin: ").strip()
        try:
            if choice == "1":
                code = _prompt_non_empty("Codice postazione (es. A01, VIP02)")
                zone = _prompt_non_empty("Zona (es. Prima Fila, Centrale, VIP)")
                daily_price = _prompt_float("Prezzo giornaliero EUR")
                is_active = _prompt_int("Stato attivo (1 = attiva, 0 = non attiva)")
                spot = add_beach_spot(
                    connection=connection,
                    actor_role=actor_role,
                    code=code,
                    zone=zone,
                    daily_price=daily_price,
                    is_active=is_active,
                )
                print(f"Postazione creata: ID {spot['id']} - {spot['code']}.")
            elif choice == "2":
                spot_id = _prompt_int("ID postazione da modificare")
                spot = find_beach_spot_by_id(
                    connection=connection, actor_role=actor_role, spot_id=spot_id
                )
                code = _prompt_optional_text(f"Nuovo codice [{spot['code']}]") or spot["code"]
                zone = _prompt_optional_text(f"Nuova zona [{spot['zone']}]") or spot["zone"]
                daily_price = _prompt_float(f"Nuovo prezzo giornaliero [{spot['daily_price']}]")
                is_active = _prompt_int(f"Stato (1/0) [{spot['is_active']}]")
                updated = edit_beach_spot(
                    connection=connection,
                    actor_role=actor_role,
                    spot_id=spot_id,
                    code=code,
                    zone=zone,
                    daily_price=daily_price,
                    is_active=is_active,
                )
                print(f"Postazione #{updated['id']} ({updated['code']}) aggiornata.")
            elif choice == "3":
                spot_id = _prompt_int("ID postazione da eliminare")
                remove_beach_spot(connection=connection, actor_role=actor_role, spot_id=spot_id)
                print(f"Postazione #{spot_id} eliminata.")
            elif choice == "4":
                _print_users_table(list_all_users(connection, actor_role=actor_role))
            elif choice == "5":
                kw = _prompt_non_empty("Parola chiave utente (username, email o ruolo)")
                _print_users_table(
                    search_users_by_keyword(connection, actor_role=actor_role, keyword=kw)
                )
            elif choice == "6":
                _print_roles_table(list_roles(connection, actor_role=actor_role))
                username = _prompt_non_empty("Username")
                email = _prompt_non_empty("Email")
                password = _prompt_non_empty("Password (min. 6 caratteri)")
                role_id = _prompt_int("ID ruolo da assegnare")
                created = register_user(
                    connection=connection,
                    username=username,
                    email=email,
                    plain_password=password,
                    role_id=role_id,
                    actor_role=actor_role,
                )
                print(
                    f"Utente '{created['username']}' creato con ruolo '{created['role_name']}'."
                )
            elif choice == "7":
                user_id = _prompt_int("ID utente da modificare")
                target = find_user_by_id(
                    connection=connection,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    target_user_id=user_id,
                )
                _print_roles_table(list_roles(connection, actor_role=actor_role))
                username = (
                    _prompt_optional_text(f"Nuovo username [{target['username']}]")
                    or target["username"]
                )
                email = (
                    _prompt_optional_text(f"Nuova email [{target['email']}]")
                    or target["email"]
                )
                role_id = _prompt_int(f"Nuovo ID ruolo [{target['role_id']}]")
                new_pwd = _prompt_optional_text(
                    "Nuova password (invio per lasciarla invariata)"
                )
                edit_user(
                    connection=connection,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    target_user_id=user_id,
                    username=username,
                    email=email,
                    role_id=role_id,
                    new_plain_password=new_pwd or None,
                )
                print(f"Utente #{user_id} aggiornato.")
            elif choice == "8":
                user_id = _prompt_int("ID utente da eliminare")
                remove_user(
                    connection=connection,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    target_user_id=user_id,
                )
                print(f"Utente #{user_id} eliminato.")
            elif choice == "9":
                _print_roles_table(list_roles(connection, actor_role=actor_role))
            elif choice == "10":
                kw = _prompt_non_empty("Parola chiave ruolo")
                _print_roles_table(
                    find_roles_by_keyword(connection, actor_role=actor_role, keyword=kw)
                )
            elif choice == "11":
                name = _prompt_non_empty("Nome nuovo ruolo")
                description = _prompt_non_empty("Descrizione ruolo")
                new_id = add_role(
                    connection=connection,
                    actor_role=actor_role,
                    name=name,
                    description=description,
                )
                print(f"Ruolo creato con ID {new_id}.")
            elif choice == "12":
                role_id = _prompt_int("ID ruolo da modificare")
                existing_role = find_role_by_id(
                    connection=connection, actor_role=actor_role, role_id=role_id
                )
                name = (
                    _prompt_optional_text(f"Nuovo nome [{existing_role['name']}]")
                    or existing_role["name"]
                )
                description = (
                    _prompt_optional_text(
                        f"Nuova descrizione [{existing_role['description']}]"
                    )
                    or existing_role["description"]
                )
                edit_role(
                    connection=connection,
                    actor_role=actor_role,
                    role_id=role_id,
                    name=name,
                    description=description,
                )
                print(f"Ruolo #{role_id} aggiornato.")
            elif choice == "13":
                role_id = _prompt_int("ID ruolo da eliminare")
                remove_role(connection=connection, actor_role=actor_role, role_id=role_id)
                print(f"Ruolo #{role_id} eliminato.")
            elif choice == "0":
                return
            else:
                print("Scelta non valida.")
        except (ValueError, PermissionError, RuntimeError, sqlite3.Error) as exc:
            print(f"Azione admin non riuscita: {exc}")


def run_cli_application(connection: sqlite3.Connection) -> None:
    """Avvia il ciclo principale del menu interattivo senza mai interrompersi su errori input/dati."""
    current_user: dict[str, Any] | None = None

    while True:
        try:
            if current_user is None:
                result = _handle_guest_menu(connection)
                if result and result.get("_exit"):
                    print("\nChiusura di Fuzzy Spiaggia. A presto!")
                    return
                if result:
                    current_user = result
                continue

            role_name = str(current_user["role_name"])
            print(
                f"\n=== MENU PRINCIPALE | Utente: {current_user['username']} "
                f"({current_user['email']}) | Ruolo: {role_name} ==="
            )
            print("1. Postazioni & Prenotazioni Online")
            print("2. Gestione Profilo")
            if role_name.lower() == "admin":
                print("3. Sezione Amministrativa (Admin)")
            print("9. Logout")
            print("0. Esci")

            choice = input("Seleziona un'opzione: ").strip()
            if choice == "1":
                _handle_spots_and_bookings_menu(connection, current_user)
            elif choice == "2":
                profile_res = _handle_profile_menu(connection, current_user)
                if profile_res and profile_res.get("_logged_out"):
                    current_user = None
                elif profile_res:
                    current_user = profile_res
            elif choice == "3":
                _handle_admin_section(connection, current_user)
            elif choice == "9":
                print(f"Logout effettuato per {current_user['username']}.")
                current_user = None
            elif choice == "0":
                print("\nChiusura di Fuzzy Spiaggia. A presto!")
                return
            else:
                print("Scelta non valida: inserisci un numero tra quelli elencati.")
        except KeyboardInterrupt:
            print("\nOperazione interrotta da tastiera: ritorno al menu senza blocchi.")
        except (ValueError, PermissionError, RuntimeError, sqlite3.Error) as exc:
            print(f"\nErrore gestito: {exc}")
        except Exception as exc:
            print(f"\nSi è verificato un imprevisto gestito in sicurezza: {exc}")