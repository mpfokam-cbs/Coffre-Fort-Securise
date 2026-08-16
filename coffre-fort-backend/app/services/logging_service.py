from app.interfaces.audit import IAuditLogger


class LoggingService:
    """Responsabilité unique : exposer la consultation des journaux d'audit.
    L'écriture des logs est déclenchée par les autres services eux-mêmes (via IAuditLogger) ;
    ce service ne gère que la lecture/consultation côté utilisateur ou admin."""

    def __init__(self, audit_logger: IAuditLogger):
        self._audit = audit_logger

    def get_logs_for_user(self, user_id: str, limit: int = 100):
        return self._audit.list_logs(user_id=user_id, limit=limit)

    def get_all_logs(self, limit: int = 100):
        return self._audit.list_logs(user_id=None, limit=limit)
