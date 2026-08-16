import uuid
from datetime import datetime, timezone
from flask_login import UserMixin
from app.extensions import db


def gen_uuid():
    # Identifiants non séquentiels -> contre-mesure IDOR (cf. Note de Cadrage, §3.1)
    return str(uuid.uuid4())


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(255), nullable=False, default="")
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    failed_login_attempts = db.Column(db.Integer, default=0, nullable=False)
    locked_until = db.Column(db.DateTime, nullable=True)

    secrets = db.relationship("Secret", backref="owner", lazy=True, cascade="all, delete-orphan")
    categories = db.relationship("Category", backref="owner", lazy=True, cascade="all, delete-orphan")

    def get_id(self):
        return self.id


class Category(db.Model):
    """Catégorie personnelle pour organiser les secrets (ex. Réseau, Serveurs, Comptes web)."""
    __tablename__ = "categories"

    id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    owner_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    color = db.Column(db.String(7), nullable=False, default="#028090")  # hex
    icon = db.Column(db.String(8), nullable=False, default="🗂")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    secrets = db.relationship("Secret", backref="category", lazy=True)

    __table_args__ = (
        db.UniqueConstraint("owner_id", "name", name="uq_category_owner_name"),
    )


SECRET_TYPES = ("password", "note", "api_key", "card", "other")


class Secret(db.Model):
    __tablename__ = "secrets"

    id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    owner_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)

    # Le contenu n'est JAMAIS stocké en clair : ciphertext = résultat d'IEncryptionService.encrypt()
    ciphertext = db.Column(db.LargeBinary, nullable=False)

    category_id = db.Column(db.String(36), db.ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)
    secret_type = db.Column(db.String(20), nullable=False, default="other", index=True)
    is_favorite = db.Column(db.Boolean, nullable=False, default=False, index=True)
    is_weak = db.Column(db.Boolean, nullable=False, default=False)
    expires_at = db.Column(db.DateTime, nullable=True)

    # Corbeille : suppression douce. NULL = actif. Purge définitive = suppression réelle de la ligne.
    deleted_at = db.Column(db.DateTime, nullable=True, index=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    shares = db.relationship("SharedSecret", backref="secret", lazy=True, cascade="all, delete-orphan")


class SharedSecret(db.Model):
    """Table d'association : qui peut lire quel secret (contrôle d'accès explicite)."""
    __tablename__ = "shared_secrets"

    id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    secret_id = db.Column(db.String(36), db.ForeignKey("secrets.id"), nullable=False, index=True)
    shared_with_user_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    shared_by_user_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.UniqueConstraint("secret_id", "shared_with_user_id", name="uq_secret_recipient"),
    )


class AuditLog(db.Model):
    """Journal d'accès — append-only depuis l'application (aucune route d'UPDATE/DELETE n'est exposée)."""
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    user_id = db.Column(db.String(36), nullable=True, index=True)
    action = db.Column(db.String(64), nullable=False)
    resource_id = db.Column(db.String(36), nullable=True)
    success = db.Column(db.Boolean, nullable=False, default=True)
    ip_address = db.Column(db.String(64), nullable=True)
    details = db.Column(db.String(500), nullable=True)
