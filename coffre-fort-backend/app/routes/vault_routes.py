from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user

from app.services.vault_service import SecretNotFoundError, AccessDeniedError, ValidationError

bp = Blueprint("vault", __name__, url_prefix="/api/vault")


def _container():
    return current_app.extensions["vault_container"]


def _parse_dt(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def _secret_to_dict(secret, include_content=None):
    d = {
        "id": secret.id,
        "title": secret.title,
        "owner_id": secret.owner_id,
        "category_id": secret.category_id,
        "secret_type": secret.secret_type,
        "is_favorite": secret.is_favorite,
        "is_weak": secret.is_weak,
        "expires_at": secret.expires_at.isoformat() if secret.expires_at else None,
        "deleted_at": secret.deleted_at.isoformat() if secret.deleted_at else None,
        "created_at": secret.created_at.isoformat(),
        "updated_at": secret.updated_at.isoformat(),
    }
    if include_content is not None:
        d["content"] = include_content
    return d


# ----------------------------------------------------------------------
# CRUD principal
# ----------------------------------------------------------------------
@bp.post("")
@login_required
def create_secret():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    content = data.get("content") or ""

    if not title or not content:
        return jsonify(error="'title' et 'content' sont requis."), 400

    try:
        secret = _container().vault_service.create_secret(
            owner_id=current_user.id, title=title, content=content,
            category_id=data.get("category_id"), secret_type=data.get("secret_type", "other"),
            expires_at=_parse_dt(data.get("expires_at")), ip_address=request.remote_addr,
        )
    except ValidationError as exc:
        return jsonify(error=str(exc)), 400

    return jsonify(_secret_to_dict(secret)), 201


@bp.get("")
@login_required
def list_secrets():
    secrets = _container().vault_service.list_secrets(
        owner_id=current_user.id,
        category_id=request.args.get("category_id"),
        secret_type=request.args.get("type"),
        favorite_only=request.args.get("favorite") == "true",
    )
    return jsonify([_secret_to_dict(s) for s in secrets]), 200


@bp.get("/stats")
@login_required
def get_stats():
    return jsonify(_container().vault_service.get_stats(current_user.id)), 200


@bp.get("/trash")
@login_required
def list_trash():
    secrets = _container().vault_service.list_trash(current_user.id)
    return jsonify([_secret_to_dict(s) for s in secrets]), 200


@bp.get("/<secret_id>")
@login_required
def get_secret(secret_id):
    try:
        secret, plain = _container().vault_service.get_secret(
            secret_id, requester_id=current_user.id, ip_address=request.remote_addr
        )
    except SecretNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except AccessDeniedError:
        # 404 plutôt que 403 : ne pas révéler l'existence d'un secret à qui n'y a pas accès
        return jsonify(error="Secret introuvable."), 404

    return jsonify(_secret_to_dict(secret, include_content=plain)), 200


@bp.put("/<secret_id>")
@login_required
def update_secret(secret_id):
    data = request.get_json(silent=True) or {}
    kwargs = dict(
        requester_id=current_user.id,
        title=data.get("title"),
        content=data.get("content"),
        secret_type=data.get("secret_type"),
        is_favorite=data.get("is_favorite"),
        ip_address=request.remote_addr,
    )
    if "category_id" in data:
        kwargs["category_id"] = data["category_id"]
    if "expires_at" in data:
        kwargs["expires_at"] = _parse_dt(data["expires_at"])

    try:
        secret = _container().vault_service.update_secret(secret_id, **kwargs)
    except SecretNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except AccessDeniedError:
        return jsonify(error="Secret introuvable."), 404
    except ValidationError as exc:
        return jsonify(error=str(exc)), 400

    return jsonify(_secret_to_dict(secret)), 200


@bp.post("/<secret_id>/favorite")
@login_required
def toggle_favorite(secret_id):
    try:
        secret = _container().vault_service.toggle_favorite(
            secret_id, requester_id=current_user.id, ip_address=request.remote_addr
        )
    except SecretNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except AccessDeniedError:
        return jsonify(error="Secret introuvable."), 404

    return jsonify(_secret_to_dict(secret)), 200


# ----------------------------------------------------------------------
# Corbeille : suppression douce, restauration, purge définitive
# ----------------------------------------------------------------------
@bp.delete("/<secret_id>")
@login_required
def trash_secret(secret_id):
    try:
        _container().vault_service.trash_secret(
            secret_id, requester_id=current_user.id, ip_address=request.remote_addr
        )
    except SecretNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except AccessDeniedError:
        return jsonify(error="Secret introuvable."), 404

    return "", 204


@bp.post("/<secret_id>/restore")
@login_required
def restore_secret(secret_id):
    try:
        _container().vault_service.restore_secret(
            secret_id, requester_id=current_user.id, ip_address=request.remote_addr
        )
    except SecretNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except AccessDeniedError:
        return jsonify(error="Secret introuvable."), 404

    return "", 204


@bp.delete("/<secret_id>/permanent")
@login_required
def purge_secret(secret_id):
    try:
        _container().vault_service.purge_secret(
            secret_id, requester_id=current_user.id, ip_address=request.remote_addr
        )
    except SecretNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except AccessDeniedError:
        return jsonify(error="Secret introuvable."), 404

    return "", 204
