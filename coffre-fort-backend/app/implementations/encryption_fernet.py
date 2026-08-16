from cryptography.fernet import Fernet, InvalidToken
from app.interfaces.encryption import IEncryptionService


class FernetEncryption(IEncryptionService):
    """Implémentation retenue par défaut (cf. Note de Cadrage §3.2) : chiffrement symétrique
    authentifié (AES-128-CBC + HMAC sous le capot), simple et sûr pour des notes texte."""

    def __init__(self, key: str):
        if not key:
            raise ValueError(
                "ENCRYPTION_KEY manquante. Générez-en une avec : "
                "python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
            )
        self._fernet = Fernet(key.encode("utf-8") if isinstance(key, str) else key)

    def encrypt(self, plain_text: str) -> bytes:
        return self._fernet.encrypt(plain_text.encode("utf-8"))

    def decrypt(self, ciphertext: bytes) -> str:
        try:
            return self._fernet.decrypt(ciphertext).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("Impossible de déchiffrer : jeton invalide ou clé incorrecte.") from exc
