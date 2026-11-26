class BeachClubError(Exception):
    """Eccezione base per gli errori di dominio di Fuzzy Spiaggia."""


class ValidationError(BeachClubError):
    """Dati o parametri non validi."""


class AuthenticationError(BeachClubError):
    """Credenziali o sessione di autenticazione non valide."""


class AuthorizationError(BeachClubError):
    """Utente privo dei permessi o della proprietà della risorsa."""


class NotFoundError(BeachClubError):
    """Risorsa non trovata (postazione, prenotazione, utente, ruolo)."""


class ConflictError(BeachClubError):
    """Conflitto di stato, ad esempio doppia prenotazione o duplicato."""