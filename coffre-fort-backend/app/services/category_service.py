from app.interfaces.repositories import ICategoryRepository
from app.interfaces.audit import IAuditLogger

DEFAULT_COLOR = "#028090"
DEFAULT_ICON = "🗂"


class CategoryNotFoundError(Exception):
    pass


class CategoryAccessDeniedError(Exception):
    pass


class CategoryService:
    """Responsabilité unique : organisation des secrets en catégories personnelles.
    Ne connaît rien du chiffrement ni de VaultService (SRP / ISP) — les deux services
    communiquent uniquement via l'identifiant category_id, jamais par appel direct."""

    def __init__(self, category_repository: ICategoryRepository, audit_logger: IAuditLogger):
        self._repo = category_repository
        self._audit = audit_logger

    def create_category(self, owner_id: str, name: str, color: str = None, icon: str = None):
        category = self._repo.create(
            owner_id=owner_id, name=name.strip(),
            color=color or DEFAULT_COLOR, icon=icon or DEFAULT_ICON,
        )
        self._audit.log("category_create", owner_id, success=True, resource_id=category.id)
        return category

    def list_categories(self, owner_id: str):
        return self._repo.list_for_owner(owner_id)

    def update_category(self, category_id: str, requester_id: str, name: str = None,
                         color: str = None, icon: str = None):
        category = self._get_owned_or_404(category_id, requester_id)
        category = self._repo.update(category, name=name, color=color, icon=icon)
        self._audit.log("category_update", requester_id, success=True, resource_id=category.id)
        return category

    def delete_category(self, category_id: str, requester_id: str):
        category = self._get_owned_or_404(category_id, requester_id)
        self._repo.delete(category)
        self._audit.log("category_delete", requester_id, success=True, resource_id=category_id)

    def _get_owned_or_404(self, category_id: str, requester_id: str):
        category = self._repo.get_by_id(category_id)
        if not category:
            raise CategoryNotFoundError("Catégorie introuvable.")
        if category.owner_id != requester_id:
            self._audit.log("category_access_denied", requester_id, success=False, resource_id=category_id)
            raise CategoryAccessDeniedError("Vous n'êtes pas propriétaire de cette catégorie.")
        return category
