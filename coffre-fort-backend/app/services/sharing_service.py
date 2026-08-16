from app.interfaces.repositories import IVaultRepository, IUserRepository
from app.interfaces.audit import IAuditLogger
from app.services.vault_service import SecretNotFoundError, AccessDeniedError


class UserNotFoundError(Exception):
    pass


class SharingService:
    """Responsabilité unique : partage et révocation de secrets entre utilisateurs.
    Distincte de VaultService (SRP) même si les deux dépendent d'IVaultRepository."""

    def __init__(self, vault_repository: IVaultRepository, user_repository: IUserRepository,
                 audit_logger: IAuditLogger):
        self._vault_repo = vault_repository
        self._users = user_repository
        self._audit = audit_logger

    def share_secret(self, secret_id: str, owner_id: str, recipient_email: str, ip_address: str = None):
        secret = self._vault_repo.get_secret(secret_id)
        if not secret:
            raise SecretNotFoundError("Secret introuvable.")
        if secret.owner_id != owner_id:
            self._audit.log("share_denied", owner_id, success=False, resource_id=secret_id)
            raise AccessDeniedError("Seul le propriétaire peut partager ce secret.")

        recipient = self._users.get_by_email(recipient_email)
        if not recipient:
            raise UserNotFoundError("Destinataire introuvable.")
        if recipient.id == owner_id:
            raise ValueError("Impossible de partager un secret avec soi-même.")

        share = self._vault_repo.share_secret(secret_id, owner_id, recipient.id)
        self._audit.log("share_create", owner_id, success=True, resource_id=secret_id,
                         ip_address=ip_address, details=f"partagé avec {recipient_email}")
        return share

    def revoke_share(self, secret_id: str, owner_id: str, recipient_email: str, ip_address: str = None):
        secret = self._vault_repo.get_secret(secret_id)
        if not secret:
            raise SecretNotFoundError("Secret introuvable.")
        if secret.owner_id != owner_id:
            raise AccessDeniedError("Seul le propriétaire peut révoquer un partage.")

        recipient = self._users.get_by_email(recipient_email)
        if not recipient:
            raise UserNotFoundError("Destinataire introuvable.")

        revoked = self._vault_repo.revoke_share(secret_id, recipient.id)
        self._audit.log("share_revoke", owner_id, success=revoked, resource_id=secret_id,
                         ip_address=ip_address, details=f"révoqué pour {recipient_email}")
        return revoked

    def list_shares(self, secret_id: str, owner_id: str):
        secret = self._vault_repo.get_secret(secret_id)
        if not secret:
            raise SecretNotFoundError("Secret introuvable.")
        if secret.owner_id != owner_id:
            raise AccessDeniedError("Seul le propriétaire peut voir les partages.")
        return self._vault_repo.list_shares_for_secret(secret_id)

    def list_secrets_shared_with_me(self, user_id: str):
        return self._vault_repo.list_secrets_shared_with(user_id)
