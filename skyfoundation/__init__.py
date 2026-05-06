"""
Flask application factory.
Call create_app() to get a configured Flask instance.
"""
import logging
from flask import Flask, send_from_directory
import os

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from .extensions import db, bcrypt, jwt, migrate, cors
from config.settings import get_config


def create_app(config_class=None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(
        __name__,
        # Serve the frontend from the sibling 'frontend' directory.
        static_folder=os.path.join(os.path.dirname(__file__), "..", "frontend"),
        static_url_path="",
    )

    # ---- Config --------------------------------------------------------
    cfg = config_class or get_config()
    app.config.from_object(cfg)

    # ---- Logging -------------------------------------------------------
    logging.basicConfig(
        level=logging.DEBUG if app.config.get("DEBUG") else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    # ---- Extensions ----------------------------------------------------
    db.init_app(app)
    bcrypt.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["FRONTEND_URL"]}},
        supports_credentials=True,
    )

    # ---- Blueprints ----------------------------------------------------
    from .api import auth_bp, opportunities_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(opportunities_bp)

    # ---- DB auto-create (dev convenience) ------------------------------
    with app.app_context():
        db.create_all()

    # ---- JWT error handlers --------------------------------------------
    @jwt.unauthorized_loader
    def missing_token_callback(reason):
        from .utils import error as err_response
        return err_response("Authentication required. " + reason, status=401)

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        from .utils import error as err_response
        return err_response("Invalid token. " + reason, status=401)

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        from .utils import error as err_response
        return err_response("Your session has expired. Please log in again.", status=401)

    # ---- Frontend catch-all (SPA) ----------------------------------------
    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_frontend(path):
        static_folder = app.static_folder
        file_path = os.path.join(static_folder, path)
        if path and os.path.exists(file_path):
            return send_from_directory(static_folder, path)
        return send_from_directory(static_folder, "admin.html")

    return app