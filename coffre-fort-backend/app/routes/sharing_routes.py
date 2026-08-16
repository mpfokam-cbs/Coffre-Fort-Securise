from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user

from app.services.vault_service import SecretNotFoundError, AccessDeniedError
from app.services.sharing_service import UserNotFoundError

bp = Blueprint("sharing", __name__, url_prefix="/api")


def _container():
    return current_app.extensions["vault_container"]


@bp.post("/vault/<secret_id>/share")
@login_required
def share_secret(secret_id):
    data = request.get_json(silent=True) or {}
    recipient_email = (data.get("email") or "").strip()
    if not recipient_email:
        return jsonify(error="'email' du destinataire requis."), 400

    try:
        _container().sharing_service.share_secret(
            secret_id, owner_id=current_user.id, recipient_email=recipient_email,
            ip_address=request.remote_addr,
        )
    except SecretNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except AccessDeniedError as exc:
        return jsonify(error=str(exc)), 403
    except UserNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except ValueError as exc:
        return jsonify(error=str(exc)), 400

    return jsonify(message=f"Secret partagé avec {recipient_email}."), 201


@bp.delete("/vault/<secret_id>/share")
@login_required
def revoke_share(secret_id):
    data = request.get_json(silent=True) or {}
    recipient_email = (data.get("email") or "").strip()
    if not recipient_email:
        return jsonify(error="'email' du destinataire requis."), 400

    try:
        revoked = _container().sharing_service.revoke_share(
            secret_id, owner_id=current_user.id, recipient_email=recipient_email,
            ip_address=request.remote_addr,
        )
    except SecretNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except AccessDeniedError as exc:
        return jsonify(error=str(exc)), 403
    except UserNotFoundError as exc:
        return jsonify(error=str(exc)), 404

    if not revoked:
        return jsonify(error="Ce partage n'existe pas."), 404
    return jsonify(message="Partage révoqué."), 200


@bp.get("/vault/<secret_id>/shares")
@login_required
def list_shares(secret_id):
    try:
        shares = _container().sharing_service.list_shares(secret_id, owner_id=current_user.id)
    except SecretNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except AccessDeniedError as exc:
        return jsonify(error=str(exc)), 403

    result = []
    for s in shares:
        recipient = _container().user_repository.get_by_id(s.shared_with_user_id)
        result.append({
            "shared_with_user_id": s.shared_with_user_id,
            "email": recipient.email if recipient else None,
            "full_name": recipient.full_name if recipient else None,
            "created_at": s.created_at.isoformat(),
        })
    return jsonify(result), 200


@bp.get("/shared-with-me")
@login_required
def shared_with_me():
    secrets = _container().sharing_service.list_secrets_shared_with_me(current_user.id)
    result = []
    for s in secrets:
        owner = _container().user_repository.get_by_id(s.owner_id)
        result.append({
            "id": s.id, "title": s.title, "owner_id": s.owner_id,
            "owner_email": owner.email if owner else None,
            "owner_full_name": owner.full_name if owner else None,
            "secret_type": s.secret_type, "updated_at": s.updated_at.isoformat(),
        })
    return jsonify(result), 200
