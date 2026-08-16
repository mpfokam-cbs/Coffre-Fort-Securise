from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional


class IUserRepository(ABC):
    """Interface dédiée à l'accès aux utilisateurs — séparée de IVaultRepository (ISP)."""

    @abstractmethod
    def get_by_id(self, user_id: str) -> Optional[object]:
        raise NotImplementedError

    @abstractmethod
    def get_by_email(self, email: str) -> Optional[object]:
        raise NotImplementedError

    @abstractmethod
    def create(self, email: str, password_hash: str, full_name: str = "") -> object:
        raise NotImplementedError

    @abstractmethod
    def save(self, user) -> None:
        raise NotImplementedError

    @abstractmethod
    def search(self, query: str, exclude_user_id: str, limit: int = 8) -> List[object]:
        raise NotImplementedError


class ICategoryRepository(ABC):
    """Interface dédiée aux catégories — indépendante de IVaultRepository (ISP)."""

    @abstractmethod
    def create(self, owner_id: str, name: str, color: str, icon: str) -> object:
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, category_id: str) -> Optional[object]:
        raise NotImplementedError

    @abstractmethod
    def list_for_owner(self, owner_id: str) -> List[object]:
        raise NotImplementedError

    @abstractmethod
    def update(self, category, name: str = None, color: str = None, icon: str = None) -> object:
        raise NotImplementedError

    @abstractmethod
    def delete(self, category) -> None:
        raise NotImplementedError


class IVaultRepository(ABC):
    """Interface dédiée à l'accès aux secrets, à leur cycle de vie et à leurs partages."""

    @abstractmethod
    def create_secret(
        self, owner_id: str, title: str, ciphertext: bytes,
        category_id: Optional[str] = None, secret_type: str = "other",
        is_weak: bool = False, expires_at: Optional[datetime] = None,
    ) -> object:
        raise NotImplementedError

    @abstractmethod
    def get_secret(self, secret_id: str) -> Optional[object]:
        raise NotImplementedError

    @abstractmethod
    def list_secrets_for_owner(
        self, owner_id: str, category_id: Optional[str] = None,
        secret_type: Optional[str] = None, favorite_only: bool = False,
    ) -> List[object]:
        raise NotImplementedError

    @abstractmethod
    def list_trash_for_owner(self, owner_id: str) -> List[object]:
        raise NotImplementedError

    @abstractmethod
    def update_secret(self, secret, **fields) -> object:
        raise NotImplementedError

    @abstractmethod
    def soft_delete_secret(self, secret) -> None:
        raise NotImplementedError

    @abstractmethod
    def restore_secret(self, secret) -> None:
        raise NotImplementedError

    @abstractmethod
    def purge_secret(self, secret) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_stats_for_owner(self, owner_id: str) -> dict:
        raise NotImplementedError

    @abstractmethod
    def share_secret(self, secret_id: str, shared_by_user_id: str, shared_with_user_id: str) -> object:
        raise NotImplementedError

    @abstractmethod
    def revoke_share(self, secret_id: str, shared_with_user_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def list_shares_for_secret(self, secret_id: str) -> List[object]:
        raise NotImplementedError

    @abstractmethod
    def get_share(self, secret_id: str, user_id: str) -> Optional[object]:
        raise NotImplementedError

    @abstractmethod
    def list_secrets_shared_with(self, user_id: str) -> List[object]:
        raise NotImplementedError
