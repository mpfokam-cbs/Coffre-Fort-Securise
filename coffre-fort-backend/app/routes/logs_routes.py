from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user

bp = Blueprint("logs", __name__, url_prefix="/api/logs")


def _container():
    return current_app.extensions["vault_container"]


@bp.get("")
@login_required
def my_logs():
    """Un utilisateur ne peut consulter QUE ses propres logs (pas d'accès aux logs d'autrui)."""
    limit = min(int(request.args.get("limit", 100)), 500)
    logs = _container().logging_service.get_logs_for_user(current_user.id, limit=limit)
    return jsonify([
        {
            "timestamp": l.timestamp.isoformat(),
            "action": l.action,
            "resource_id": l.resource_id,
            "success": l.success,
            "ip_address": l.ip_address,
            "details": l.details,
        }
        for l in logs
    ]), 200
