from abc import ABC, abstractmethod


class IPasswordStrengthChecker(ABC):
    """Interface dédiée à l'évaluation de robustesse — utilisée uniquement
    pour les secrets de type 'password', jamais pour juger un contenu quelconque (SRP)."""

    @abstractmethod
    def is_weak(self, plaintext: str) -> bool:
        raise NotImplementedError
