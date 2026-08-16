from typing import List, Optional
from app.extensions import db
from app.models import Category
from app.interfaces.repositories import ICategoryRepository


class SQLAlchemyCategoryRepository(ICategoryRepository):
    """Implémentation concrète de ICategoryRepository via SQLAlchemy."""

    def create(self, owner_id: str, name: str, color: str, icon: str) -> Category:
        category = Category(owner_id=owner_id, name=name, color=color, icon=icon)
        db.session.add(category)
        db.session.commit()
        return category

    def get_by_id(self, category_id: str) -> Optional[Category]:
        return db.session.get(Category, category_id)

    def list_for_owner(self, owner_id: str) -> List[Category]:
        return Category.query.filter_by(owner_id=owner_id).order_by(Category.name.asc()).all()

    def update(self, category: Category, name: str = None, color: str = None, icon: str = None) -> Category:
        if name is not None:
            category.name = name
        if color is not None:
            category.color = color
        if icon is not None:
            category.icon = icon
        db.session.commit()
        return category

    def delete(self, category: Category) -> None:
        db.session.delete(category)
        db.session.commit()
