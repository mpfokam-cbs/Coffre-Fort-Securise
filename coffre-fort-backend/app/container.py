"""
Composition root : c'est ICI, et nulle part ailleurs, que les implémentations
concrètes sont choisies et injectées dans les services. Pour permuter Argon2 <-> Bcrypt
ou Fernet <-> AES-GCM, il suffit de changer une ligne dans ce fichier — aucun service,
aucune route n'a besoin d'être modifié (Open/Closed + Dependency Inversion).
"""
from app.implementations.hashing_argon2 import Argon2Hasher
from app.implementations.encryption_fernet import FernetEncryption
from app.implementations.user_repository import SQLAlchemyUserRepository
from app.implementations.vault_repository import SQLAlchemyVaultRepository
from app.implementations.category_repository import SQLAlchemyCategoryRepository
from app.implementations.audit_logger import DBAuditLogger
from app.implementations.strength_checker import BasicStrengthChecker

from app.services.auth_service import AuthService
from app.services.vault_service import VaultService
from app.services.sharing_service import SharingService
from app.services.logging_service import LoggingService
from app.services.category_service import CategoryService


class Container:
    def __init__(self, encryption_key: str):
        # --- Implémentations concrètes (interchangeables) ---
        self.hasher = Argon2Hasher()
        self.encryption = FernetEncryption(encryption_key)
        self.user_repository = SQLAlchemyUserRepository()
        self.vault_repository = SQLAlchemyVaultRepository()
        self.category_repository = SQLAlchemyCategoryRepository()
        self.audit_logger = DBAuditLogger()
        self.strength_checker = BasicStrengthChecker()

        # --- Services métier, construits par injection ---
        self.auth_service = AuthService(self.user_repository, self.hasher, self.audit_logger)
        self.vault_service = VaultService(
            self.vault_repository, self.encryption, self.audit_logger, self.strength_checker
        )
        self.sharing_service = SharingService(self.vault_repository, self.user_repository, self.audit_logger)
        self.logging_service = LoggingService(self.audit_logger)
        self.category_service = CategoryService(self.category_repository, self.audit_logger)
