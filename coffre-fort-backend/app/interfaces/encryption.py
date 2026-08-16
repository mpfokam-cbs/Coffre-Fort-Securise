from abc import ABC, abstractmethod


class IEncryptionService(ABC):
    """Contrat pour le chiffrement/déchiffrement des secrets au repos.
    AESEncryption et FernetEncryption réalisent ce contrat de façon interchangeable (LSP)."""

    @abstractmethod
    def encrypt(self, plain_text: str) -> bytes:
        raise NotImplementedError

    @abstractmethod
    def decrypt(self, ciphertext: bytes) -> str:
        raise NotImplementedError
