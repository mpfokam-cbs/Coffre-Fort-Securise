from abc import ABC, abstractmethod
from typing import List, Optional


class IAuditLogger(ABC):
    """Contrat de traçabilité — n'importe quel backend de logs (DB, fichier, SIEM externe...)
    peut réaliser cette interface sans que LoggingService ou les autres services ne changent."""

    @abstractmethod
    def log(self, action: str, user_id: Optional[str], success: bool,
             resource_id: Optional[str] = None, ip_address: Optional[str] = None,
             details: Optional[str] = None) -> None:
        raise NotImplementedError

    @abstractmethod
    def list_logs(self, user_id: Optional[str] = None, limit: int = 100) -> List[object]:
        raise NotImplementedError
