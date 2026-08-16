from abc import ABC, abstractmethod


class IHashingService(ABC):
    """Contrat pour tout mécanisme de hachage de mot de passe.
    Toute implémentation (Argon2, Bcrypt...) doit rester substituable (LSP)."""

    @abstractmethod
    def hash(self, plain_text: str) -> str:
        """Retourne le hash (encodage incluant sel + paramètres) d'un texte en clair."""
        raise NotImplementedError

    @abstractmethod
    def verify(self, plain_text: str, hashed: str) -> bool:
        """Vérifie qu'un texte en clair correspond au hash fourni."""
        raise NotImplementedError
