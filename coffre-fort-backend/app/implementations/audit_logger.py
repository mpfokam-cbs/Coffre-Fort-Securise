from typing import List, Optional
from app.extensions import db
from app.models import AuditLog
from app.interfaces.audit import IAuditLogger


class DBAuditLogger(IAuditLogger):
    """Implémentation par défaut : persiste chaque événement en base (table audit_logs).
    Une FileAuditLogger (fichier append-only) pourrait la remplacer sans changer
    LoggingService, AuthService, VaultService ou SharingService (DIP)."""

    def log(self, action: str, user_id: Optional[str], success: bool,
             resource_id: Optional[str] = None, ip_address: Optional[str] = None,
             details: Optional[str] = None) -> None:
        entry = AuditLog(
            action=action,
            user_id=user_id,
            success=success,
            resource_id=resource_id,
            ip_address=ip_address,
            details=details,
        )
        db.session.add(entry)
        db.session.commit()

    def list_logs(self, user_id: Optional[str] = None, limit: int = 100) -> List[AuditLog]:
        query = AuditLog.query
        if user_id:
            query = query.filter_by(user_id=user_id)
        return query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
