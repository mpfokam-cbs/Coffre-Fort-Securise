from datetime import datetime, timezone
from typing import List, Optional
from app.extensions import db
from app.models import Secret, SharedSecret
from app.interfaces.repositories import IVaultRepository


class SQLAlchemyVaultRepository(IVaultRepository):
    """Implémentation concrète de IVaultRepository via SQLAlchemy."""

    def create_secret(
        self, owner_id, title, ciphertext,
        category_id=None, secret_type="other", is_weak=False, expires_at=None,
    ) -> Secret:
        secret = Secret(
            owner_id=owner_id, title=title, ciphertext=ciphertext,
            category_id=category_id, secret_type=secret_type,
            is_weak=is_weak, expires_at=expires_at,
        )
        db.session.add(secret)
        db.session.commit()
        return secret

    def get_secret(self, secret_id: str) -> Optional[Secret]:
        return db.session.get(Secret, secret_id)

    def list_secrets_for_owner(
        self, owner_id, category_id=None, secret_type=None, favorite_only=False,
    ) -> List[Secret]:
        q = Secret.query.filter_by(owner_id=owner_id, deleted_at=None)
        if category_id:
            q = q.filter_by(category_id=category_id)
        if secret_type:
            q = q.filter_by(secret_type=secret_type)
        if favorite_only:
            q = q.filter_by(is_favorite=True)
        return q.order_by(Secret.updated_at.desc()).all()

    def list_trash_for_owner(self, owner_id: str) -> List[Secret]:
        return (
            Secret.query.filter(Secret.owner_id == owner_id, Secret.deleted_at.isnot(None))
            .order_by(Secret.deleted_at.desc())
            .all()
        )

    def update_secret(self, secret: Secret, **fields) -> Secret:
        """Applique uniquement les clés explicitement fournies (y compris None,
        ce qui permet par exemple de retirer un secret de sa catégorie)."""
        allowed = {"title", "ciphertext", "category_id", "secret_type", "is_favorite", "is_weak", "expires_at"}
        for key, value in fields.items():
            if key in allowed:
                setattr(secret, key, value)
        db.session.commit()
        return secret

    def soft_delete_secret(self, secret: Secret) -> None:
        secret.deleted_at = datetime.now(timezone.utc)
        db.session.commit()

    def restore_secret(self, secret: Secret) -> None:
        secret.deleted_at = None
        db.session.commit()

    def purge_secret(self, secret: Secret) -> None:
        db.session.delete(secret)
        db.session.commit()

    def get_stats_for_owner(self, owner_id: str) -> dict:
        now = datetime.now(timezone.utc)
        active = Secret.query.filter_by(owner_id=owner_id, deleted_at=None)
        total = active.count()
        favorites = active.filter_by(is_favorite=True).count()
        weak = active.filter_by(is_weak=True).count()
        trashed = Secret.query.filter(Secret.owner_id == owner_id, Secret.deleted_at.isnot(None)).count()
        expiring_soon = active.filter(
            Secret.expires_at.isnot(None), Secret.expires_at <= now
        ).count()
        return {
            "total": total,
            "favorites": favorites,
            "weak": weak,
            "expiring_soon": expiring_soon,
            "trashed": trashed,
        }

    def share_secret(self, secret_id: str, shared_by_user_id: str, shared_with_user_id: str) -> SharedSecret:
        share = SharedSecret(
            secret_id=secret_id,
            shared_by_user_id=shared_by_user_id,
            shared_with_user_id=shared_with_user_id,
        )
        db.session.add(share)
        db.session.commit()
        return share

    def revoke_share(self, secret_id: str, shared_with_user_id: str) -> bool:
        share = SharedSecret.query.filter_by(
            secret_id=secret_id, shared_with_user_id=shared_with_user_id
        ).first()
        if not share:
            return False
        db.session.delete(share)
        db.session.commit()
        return True

    def list_shares_for_secret(self, secret_id: str) -> List[SharedSecret]:
        return SharedSecret.query.filter_by(secret_id=secret_id).all()

    def get_share(self, secret_id: str, user_id: str) -> Optional[SharedSecret]:
        return SharedSecret.query.filter_by(secret_id=secret_id, shared_with_user_id=user_id).first()

    def list_secrets_shared_with(self, user_id: str) -> List[Secret]:
        return (
            Secret.query.join(SharedSecret, SharedSecret.secret_id == Secret.id)
            .filter(SharedSecret.shared_with_user_id == user_id, Secret.deleted_at.is_(None))
            .all()
        )
