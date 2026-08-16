from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHash
from app.interfaces.hashing import IHashingService


class Argon2Hasher(IHashingService):
    """Implémentation retenue par défaut (cf. Note de Cadrage §3.2) :
    Argon2id, lauréat de la Password Hashing Competition, coût mémoire réglable."""

    def __init__(self, time_cost=3, memory_cost=65536, parallelism=2):
        self._ph = PasswordHasher(time_cost=time_cost, memory_cost=memory_cost, parallelism=parallelism)

    def hash(self, plain_text: str) -> str:
        return self._ph.hash(plain_text)

    def verify(self, plain_text: str, hashed: str) -> bool:
        try:
            self._ph.verify(hashed, plain_text)
            return True
        except (VerifyMismatchError, InvalidHash):
            return False
