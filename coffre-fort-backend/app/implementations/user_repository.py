from typing import List, Optional
from app.extensions import db
from app.models import User
from app.interfaces.repositories import IUserRepository


class SQLAlchemyUserRepository(IUserRepository):
    """Implémentation concrète de IUserRepository via SQLAlchemy.
    AuthService ne connaît que le contrat, jamais SQLAlchemy directement (DIP)."""

    def get_by_id(self, user_id: str) -> Optional[User]:
        return db.session.get(User, user_id)

    def get_by_email(self, email: str) -> Optional[User]:
        return User.query.filter_by(email=email.lower().strip()).first()

    def create(self, email: str, password_hash: str, full_name: str = "") -> User:
        user = User(email=email.lower().strip(), password_hash=password_hash, full_name=full_name.strip())
        db.session.add(user)
        db.session.commit()
        return user

    def save(self, user: User) -> None:
        db.session.add(user)
        db.session.commit()

    def search(self, query: str, exclude_user_id: str, limit: int = 8) -> List[User]:
        """Recherche par nom ou email — utilisée uniquement pour le sélecteur de
        destinataires de partage. Nécessite une requête non vide côté appelant."""
        like = f"%{query.strip()}%"
        return (
            User.query.filter(
                User.id != exclude_user_id,
                db.or_(User.full_name.ilike(like), User.email.ilike(like)),
            )
            .order_by(User.full_name.asc())
            .limit(limit)
            .all()
        )
