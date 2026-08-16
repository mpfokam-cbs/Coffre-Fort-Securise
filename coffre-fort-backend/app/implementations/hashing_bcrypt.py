import bcrypt
from app.interfaces.hashing import IHashingService


class BcryptHasher(IHashingService):
    """Implémentation alternative — interchangeable avec Argon2Hasher sans impact
    sur AuthService, tant qu'elle respecte le contrat IHashingService (LSP)."""

    def __init__(self, rounds=12):
        self._rounds = rounds

    def hash(self, plain_text: str) -> str:
        salt = bcrypt.gensalt(rounds=self._rounds)
        return bcrypt.hashpw(plain_text.encode("utf-8"), salt).decode("utf-8")

    def verify(self, plain_text: str, hashed: str) -> bool:
        try:
            return bcrypt.checkpw(plain_text.encode("utf-8"), hashed.encode("utf-8"))
        except ValueError:
            return False
