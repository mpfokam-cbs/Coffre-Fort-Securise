import os
from datetime import timedelta

# Racine du projet (dossier qui contient app/), indépendante du répertoire depuis
# lequel `python run.py` est lancé — évite les erreurs "unable to open database file".
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Config:
    """Configuration centralisée — toutes les valeurs sensibles viennent de l'environnement,
    jamais codées en dur (bonne pratique Security by Design)."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-key-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "instance", "vault.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Clé maître de chiffrement (Fernet). En production : gestionnaire de secrets (Vault, AWS KMS...).
    ENCRYPTION_KEY = os.environ.get("ENCRYPTION_KEY")

    # Sessions
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # En production derrière HTTPS : forcer True
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"

    # Rate limiting
    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")

    # Frontend autorisé (CORS) — plusieurs origines séparées par des virgules
    FRONTEND_ORIGINS = os.environ.get(
        "FRONTEND_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500"
    )
