from flask import Blueprint, request, jsonify, current_app, session
from flask_login import login_user, logout_user, login_required, current_user

from app.extensions import limiter
from app.services.auth_service import (
    EmailAlreadyRegisteredError, InvalidCredentialsError, AccountLockedError,
)

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _container():
    return current_app.extensions["vault_container"]


def _user_dict(user):
    return {"id": user.id, "email": user.email, "full_name": user.full_name or ""}


@bp.post("/register")
@limiter.limit("10 per hour")
def register():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""
    confirm_password = data.get("confirm_password")
    full_name = (data.get("full_name") or "").strip()

    if not email or "@" not in email:
        return jsonify(error="Email invalide."), 400
    if not full_name:
        return jsonify(error="Le nom et prénom sont requis."), 400
    if len(password) < 10:
        return jsonify(error="Le mot de passe doit contenir au moins 10 caractères."), 400
    # Vérification serveur en plus de la vérification côté client : ne jamais faire
    # confiance uniquement au JavaScript pour une règle de validation.
    if confirm_password is not None and password != confirm_password:
        return jsonify(error="Les mots de passe ne correspondent pas."), 400

    try:
        user = _container().auth_service.register(
            email, password, full_name=full_name, ip_address=request.remote_addr
        )
    except EmailAlreadyRegisteredError as exc:
        return jsonify(error=str(exc)), 409

    return jsonify(_user_dict(user)), 201


@bp.post("/login")
@limiter.limit("5 per minute")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""

    try:
        user = _container().auth_service.authenticate(email, password, ip_address=request.remote_addr)
    except (InvalidCredentialsError, AccountLockedError) as exc:
        return jsonify(error=str(exc)), 401

    session.permanent = True
    login_user(user)
    return jsonify(_user_dict(user)), 200


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    return jsonify(message="Déconnecté."), 200


@bp.get("/me")
@login_required
def me():
    return jsonify(_user_dict(current_user)), 200


@bp.post("/change-password")
@login_required
@limiter.limit("5 per hour")
def change_password():
    data = request.get_json(silent=True) or {}
    old_password = data.get("old_password") or ""
    new_password = data.get("new_password") or ""

    if len(new_password) < 10:
        return jsonify(error="Le nouveau mot de passe doit contenir au moins 10 caractères."), 400

    try:
        _container().auth_service.change_password(
            current_user, old_password, new_password, ip_address=request.remote_addr
        )
    except InvalidCredentialsError as exc:
        return jsonify(error=str(exc)), 401

    return jsonify(message="Mot de passe modifié."), 200


@bp.get("/users/search")
@login_required
@limiter.limit("30 per minute")
def search_users():
    """Alimente le sélecteur de destinataires dans la modale de partage.
    Ne retourne que id/email/full_name — jamais de données sensibles."""
    query = request.args.get("q", "")
    users = _container().auth_service.search_users(query, requester_id=current_user.id)
    return jsonify([_user_dict(u) for u in users]), 200
