from datetime import datetime, timezone
from app.interfaces.repositories import IVaultRepository
from app.interfaces.encryption import IEncryptionService
from app.interfaces.audit import IAuditLogger
from app.interfaces.strength import IPasswordStrengthChecker
from app.models import SECRET_TYPES


class SecretNotFoundError(Exception):
    pass


class AccessDeniedError(Exception):
    """Levée en cas de tentative d'IDOR : l'utilisateur n'est ni propriétaire ni destinataire d'un partage."""
    pass


class ValidationError(Exception):
    pass


class VaultService:
    """Responsabilité unique : cycle de vie des secrets (CRUD chiffré, corbeille,
    favoris, catégorisation). Reçoit repository, chiffrement ET vérificateur de
    robustesse par injection (D) -> chacun remplaçable sans toucher cette classe (O, L)."""

    def __init__(self, vault_repository: IVaultRepository, encryption_service: IEncryptionService,
                 audit_logger: IAuditLogger, strength_checker: IPasswordStrengthChecker = None):
        self._repo = vault_repository
        self._encryption = encryption_service
        self._audit = audit_logger
        self._strength = strength_checker

    # ------------------------------------------------------------------
    # Création / lecture / mise à jour
    # ------------------------------------------------------------------
    def create_secret(self, owner_id: str, title: str, content: str, category_id: str = None,
                       secret_type: str = "other", expires_at: datetime = None, ip_address: str = None):
        if secret_type not in SECRET_TYPES:
            raise ValidationError("Type de secret invalide.")

        is_weak = False
        if secret_type == "password" and self._strength is not None:
            is_weak = self._strength.is_weak(content)

        ciphertext = self._encryption.encrypt(content)
        secret = self._repo.create_secret(
            owner_id=owner_id, title=title, ciphertext=ciphertext,
            category_id=category_id, secret_type=secret_type,
            is_weak=is_weak, expires_at=expires_at,
        )
        self._audit.log("vault_create", owner_id, success=True, resource_id=secret.id, ip_address=ip_address)
        return secret

    def get_secret(self, secret_id: str, requester_id: str, ip_address: str = None):
        secret = self._get_active_or_404(secret_id)
        self._assert_can_read(secret, requester_id)

        plain = self._encryption.decrypt(secret.ciphertext)
        self._audit.log("vault_read", requester_id, success=True, resource_id=secret.id, ip_address=ip_address)
        return secret, plain

    def list_secrets(self, owner_id: str, category_id: str = None, secret_type: str = None,
                      favorite_only: bool = False):
        """Ne retourne QUE les secrets appartenant à l'utilisateur connecté (pas de listing global)."""
        return self._repo.list_secrets_for_owner(
            owner_id, category_id=category_id, secret_type=secret_type, favorite_only=favorite_only
        )

    def list_trash(self, owner_id: str):
        return self._repo.list_trash_for_owner(owner_id)

    def get_stats(self, owner_id: str):
        return self._repo.get_stats_for_owner(owner_id)

    def update_secret(self, secret_id: str, requester_id: str, title: str = None, content: str = None,
                       category_id=..., secret_type: str = None, is_favorite: bool = None,
                       expires_at=..., ip_address: str = None):
        secret = self._get_active_or_404(secret_id)
        self._assert_is_owner(secret, requester_id)

        fields = {}
        if title is not None:
            fields["title"] = title
        if content is not None:
            fields["ciphertext"] = self._encryption.encrypt(content)
            effective_type = secret_type or secret.secret_type
            if effective_type == "password" and self._strength is not None:
                fields["is_weak"] = self._strength.is_weak(content)
        if secret_type is not None:
            if secret_type not in SECRET_TYPES:
                raise ValidationError("Type de secret invalide.")
            fields["secret_type"] = secret_type
        if is_favorite is not None:
            fields["is_favorite"] = is_favorite
        if category_id is not ...:  # Ellipsis = non fourni ; None = retirer explicitement la catégorie
            fields["category_id"] = category_id
        if expires_at is not ...:
            fields["expires_at"] = expires_at

        secret = self._repo.update_secret(secret, **fields)
        self._audit.log("vault_update", requester_id, success=True, resource_id=secret.id, ip_address=ip_address)
        return secret

    def toggle_favorite(self, secret_id: str, requester_id: str, ip_address: str = None):
        secret = self._get_active_or_404(secret_id)
        self._assert_is_owner(secret, requester_id)
        secret = self._repo.update_secret(secret, is_favorite=not secret.is_favorite)
        self._audit.log("vault_favorite", requester_id, success=True, resource_id=secret.id, ip_address=ip_address)
        return secret

    # ------------------------------------------------------------------
    # Corbeille (suppression douce, restauration, purge définitive)
    # ------------------------------------------------------------------
    def trash_secret(self, secret_id: str, requester_id: str, ip_address: str = None):
        secret = self._get_active_or_404(secret_id)
        self._assert_is_owner(secret, requester_id)
        self._repo.soft_delete_secret(secret)
        self._audit.log("vault_trash", requester_id, success=True, resource_id=secret_id, ip_address=ip_address)

    def restore_secret(self, secret_id: str, requester_id: str, ip_address: str = None):
        secret = self._repo.get_secret(secret_id)
        if not secret or secret.deleted_at is None:
            raise SecretNotFoundError("Secret introuvable dans la corbeille.")
        self._assert_is_owner(secret, requester_id)
        self._repo.restore_secret(secret)
        self._audit.log("vault_restore", requester_id, success=True, resource_id=secret_id, ip_address=ip_address)

    def purge_secret(self, secret_id: str, requester_id: str, ip_address: str = None):
        secret = self._repo.get_secret(secret_id)
        if not secret or secret.deleted_at is None:
            raise SecretNotFoundError("Secret introuvable dans la corbeille.")
        self._assert_is_owner(secret, requester_id)
        self._repo.purge_secret(secret)
        self._audit.log("vault_purge", requester_id, success=True, resource_id=secret_id, ip_address=ip_address)

    # ------------------------------------------------------------------
    # Contrôle d'accès (contre-mesure IDOR, cf. Note de Cadrage §3.1)
    # ------------------------------------------------------------------
    def _get_active_or_404(self, secret_id: str):
        secret = self._repo.get_secret(secret_id)
        if not secret or secret.deleted_at is not None:
            raise SecretNotFoundError("Secret introuvable.")
        return secret

    def _assert_is_owner(self, secret, requester_id: str):
        if secret.owner_id != requester_id:
            self._audit.log("vault_access_denied", requester_id, success=False, resource_id=secret.id)
            raise AccessDeniedError("Vous n'êtes pas propriétaire de ce secret.")

    def _assert_can_read(self, secret, requester_id: str):
        if secret.owner_id == requester_id:
            return
        share = self._repo.get_share(secret.id, requester_id)
        if not share:
            self._audit.log("vault_access_denied", requester_id, success=False, resource_id=secret.id)
            raise AccessDeniedError("Vous n'avez pas accès à ce secret.")
