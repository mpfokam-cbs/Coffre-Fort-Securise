from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user

from app.services.category_service import CategoryNotFoundError, CategoryAccessDeniedError

bp = Blueprint("categories", __name__, url_prefix="/api/categories")


def _container():
    return current_app.extensions["vault_container"]


def _category_to_dict(category):
    return {
        "id": category.id,
        "name": category.name,
        "color": category.color,
        "icon": category.icon,
        "created_at": category.created_at.isoformat(),
    }


@bp.post("")
@login_required
def create_category():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify(error="'name' est requis."), 400

    try:
        category = _container().category_service.create_category(
            owner_id=current_user.id, name=name, color=data.get("color"), icon=data.get("icon"),
        )
    except Exception as exc:  # ex. nom déjà utilisé (contrainte unique)
        return jsonify(error="Cette catégorie existe déjà."), 409

    return jsonify(_category_to_dict(category)), 201


@bp.get("")
@login_required
def list_categories():
    categories = _container().category_service.list_categories(current_user.id)
    return jsonify([_category_to_dict(c) for c in categories]), 200


@bp.put("/<category_id>")
@login_required
def update_category(category_id):
    data = request.get_json(silent=True) or {}
    try:
        category = _container().category_service.update_category(
            category_id, requester_id=current_user.id,
            name=data.get("name"), color=data.get("color"), icon=data.get("icon"),
        )
    except CategoryNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except CategoryAccessDeniedError:
        return jsonify(error="Catégorie introuvable."), 404

    return jsonify(_category_to_dict(category)), 200


@bp.delete("/<category_id>")
@login_required
def delete_category(category_id):
    try:
        _container().category_service.delete_category(category_id, requester_id=current_user.id)
    except CategoryNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except CategoryAccessDeniedError:
        return jsonify(error="Catégorie introuvable."), 404

    return "", 204
