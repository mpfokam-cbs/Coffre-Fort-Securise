from datetime import datetime, timedelta, timezone
from app.interfaces.repositories import IUserRepository
from app.interfaces.hashing import IHashingService
from app.interfaces.audit import IAuditLogger

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_DURATION = timedelta(minutes=15)


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class AccountLockedError(Exception):
    pass


class AuthService:
    """Responsabilité unique : authentification (inscription, connexion, mot de passe).
    Ne connaît QUE des abstractions -> Dependency Inversion (D)."""

    def __init__(self, user_repository: IUserRepository, hashing_service: IHashingService,
                 audit_logger: IAuditLogger):
        self._users = user_repository
        self._hasher = hashing_service
        self._audit = audit_logger

    def register(self, email: str, password: str, full_name: str = "", ip_address: str = None):
        if self._users.get_by_email(email):
            self._audit.log("register", None, success=False, ip_address=ip_address,
                             details=f"email déjà utilisé: {email}")
            raise EmailAlreadyRegisteredError("Cet email est déjà utilisé.")

        password_hash = self._hasher.hash(password)
        user = self._users.create(email=email, password_hash=password_hash, full_name=full_name)
        self._audit.log("register", user.id, success=True, ip_address=ip_address)
        return user

    def authenticate(self, email: str, password: str, ip_address: str = None):
        user = self._users.get_by_email(email)

        if user and user.locked_until:
            locked_until = user.locked_until
            if locked_until.tzinfo is None:
                locked_until = locked_until.replace(tzinfo=timezone.utc)
            if locked_until > datetime.now(timezone.utc):
                self._audit.log("login", user.id, success=False, ip_address=ip_address,
                                 details="compte verrouillé")
                raise AccountLockedError("Compte temporairement verrouillé suite à trop de tentatives.")

        if not user or not self._hasher.verify(password, user.password_hash):
            if user:
                self._register_failed_attempt(user)
            self._audit.log("login", user.id if user else None, success=False, ip_address=ip_address,
                             details=f"échec authentification: {email}")
            raise InvalidCredentialsError("Email ou mot de passe incorrect.")

        # succès -> réinitialiser le compteur d'échecs
        if user.failed_login_attempts:
            user.failed_login_attempts = 0
            user.locked_until = None
            self._users.save(user)

        self._audit.log("login", user.id, success=True, ip_address=ip_address)
        return user

    def change_password(self, user, old_password: str, new_password: str, ip_address: str = None):
        if not self._hasher.verify(old_password, user.password_hash):
            self._audit.log("change_password", user.id, success=False, ip_address=ip_address)
            raise InvalidCredentialsError("Ancien mot de passe incorrect.")
        user.password_hash = self._hasher.hash(new_password)
        self._users.save(user)
        self._audit.log("change_password", user.id, success=True, ip_address=ip_address)
        return user

    def _register_failed_attempt(self, user):
        user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
        if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
            user.locked_until = datetime.now(timezone.utc) + LOCKOUT_DURATION
        self._users.save(user)

    def search_users(self, query: str, requester_id: str, limit: int = 8):
        """Utilisé uniquement par le sélecteur de destinataires de partage.
        Exige au moins 2 caractères pour limiter l'énumération triviale des comptes."""
        query = (query or "").strip()
        if len(query) < 2:
            return []
        return self._users.search(query, exclude_user_id=requester_id, limit=limit)
