import re
from app.interfaces.strength import IPasswordStrengthChecker

_COMMON_PASSWORDS = {
    "password", "123456", "123456789", "azerty", "motdepasse", "qwerty",
    "letmein", "admin", "welcome", "iloveyou", "12345678", "password1",
}


class BasicStrengthChecker(IPasswordStrengthChecker):
    """Vérification par règles simples (longueur, diversité de caractères,
    dictionnaire de mots de passe courants). Remplaçable par un modèle plus
    sophistiqué (ex. zxcvbn) sans toucher au reste de l'application (OCP)."""

    MIN_LENGTH = 12

    def is_weak(self, plaintext: str) -> bool:
        if not plaintext:
            return True
        if plaintext.lower() in _COMMON_PASSWORDS:
            return True
        if len(plaintext) < self.MIN_LENGTH:
            return True

        classes = 0
        if re.search(r"[a-z]", plaintext):
            classes += 1
        if re.search(r"[A-Z]", plaintext):
            classes += 1
        if re.search(r"[0-9]", plaintext):
            classes += 1
        if re.search(r"[^a-zA-Z0-9]", plaintext):
            classes += 1

        return classes < 3
