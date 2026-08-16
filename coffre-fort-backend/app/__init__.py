import os
from flask import Flask, jsonify
from flask_cors import CORS
from app.config import Config
from app.extensions import db, login_manager, limiter
from app.container import Container


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    os.makedirs(app.instance_path, exist_ok=True)

    # --- CORS : autorise le frontend (origine distincte) à appeler l'API
    # avec les cookies de session (credentials: 'include' côté client). ---
    frontend_origins = [
        o.strip() for o in app.config.get("FRONTEND_ORIGINS", "").split(",") if o.strip()
    ]
    CORS(app, resources={r"/api/*": {"origins": frontend_origins}}, supports_credentials=True)

    # --- Extensions ---
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = None  # API pure : pas de redirection HTML
    limiter.init_app(app)

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, user_id)

    @login_manager.unauthorized_handler
    def unauthorized():
        return jsonify(error="Authentification requise."), 401

    # --- Composition root : construit les services une seule fois ---
    app.extensions["vault_container"] = Container(encryption_key=app.config["ENCRYPTION_KEY"])

    # --- Blueprints (couche Présentation) ---
    from app.routes.auth_routes import bp as auth_bp
    from app.routes.vault_routes import bp as vault_bp
    from app.routes.sharing_routes import bp as sharing_bp
    from app.routes.logs_routes import bp as logs_bp
    from app.routes.categories_routes import bp as categories_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(vault_bp)
    app.register_blueprint(sharing_bp)
    app.register_blueprint(logs_bp)
    app.register_blueprint(categories_bp)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok"), 200

    @app.errorhandler(429)
    def ratelimit_handler(e):
        return jsonify(error="Trop de requêtes, réessayez plus tard."), 429

    @app.errorhandler(404)
    def not_found(e):
        return jsonify(error="Ressource introuvable."), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify(error="Erreur interne."), 500

    with app.app_context():
        db.create_all()

    return app
