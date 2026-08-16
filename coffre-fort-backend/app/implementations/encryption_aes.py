import os
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from app.interfaces.encryption import IEncryptionService


class AESGCMEncryption(IEncryptionService):
    """Implémentation alternative — AES-256 en mode GCM (chiffrement authentifié).
    Interchangeable avec FernetEncryption sans changer VaultService (LSP)."""

    NONCE_SIZE = 12  # 96 bits, recommandé pour GCM

    def __init__(self, key: str):
        if not key:
            raise ValueError("ENCRYPTION_KEY manquante pour AESGCMEncryption.")
        raw_key = base64.urlsafe_b64decode(key) if isinstance(key, str) else key
        if len(raw_key) not in (16, 24, 32):
            raise ValueError("La clé AES doit faire 16, 24 ou 32 octets une fois décodée.")
        self._aesgcm = AESGCM(raw_key)

    def encrypt(self, plain_text: str) -> bytes:
        nonce = os.urandom(self.NONCE_SIZE)
        ct = self._aesgcm.encrypt(nonce, plain_text.encode("utf-8"), associated_data=None)
        return nonce + ct  # on préfixe le nonce, nécessaire pour déchiffrer

    def decrypt(self, ciphertext: bytes) -> str:
        nonce, ct = ciphertext[: self.NONCE_SIZE], ciphertext[self.NONCE_SIZE :]
        plain = self._aesgcm.decrypt(nonce, ct, associated_data=None)
        return plain.decode("utf-8")
