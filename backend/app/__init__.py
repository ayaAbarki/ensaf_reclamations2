"""Création de l'application Flask (pattern application factory)."""
import os
import secrets
from datetime import timedelta

from flask import Flask, abort, jsonify, send_from_directory
from werkzeug.exceptions import HTTPException

from . import db
from .admin import bp as admin_bp
from .auth import bp as auth_bp
from .auth import verifier_csrf
from .commands import create_admin, ensure_admin, init_db_command
from .reclamations import bp as reclamations_bp


# Politique de contenu : uniquement des ressources servies par l'application elle-même
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "font-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; "
    "base-uri 'self'; form-action 'self'"
)


def _servir_frontend(app):
    """Sert l'interface React compilée (dossier FRONTEND_DIST) si elle est présente.

    Une seule image Docker contient l'API et l'interface : pas de Nginx à configurer.
    """
    dist = os.environ.get("FRONTEND_DIST")
    if not dist or not os.path.isdir(dist):
        return

    @app.get("/", defaults={"chemin": ""})
    @app.get("/<path:chemin>")
    def frontend(chemin):
        if chemin.startswith("api/"):
            abort(404)
        if chemin and os.path.isfile(os.path.join(dist, chemin)):
            return send_from_directory(dist, chemin)
        # Toute autre URL (/login, /agent/...) est gérée par React Router
        return send_from_directory(dist, "index.html")


def create_app(test_config=None):
    """Construit et configure une instance de l'application."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        MYSQL_HOST=os.environ.get("MYSQL_HOST", "localhost"),
        MYSQL_PORT=int(os.environ.get("MYSQL_PORT", "3306")),
        MYSQL_USER=os.environ.get("MYSQL_USER", "reclamations_app"),
        MYSQL_PASSWORD=os.environ.get("MYSQL_PASSWORD", ""),
        MYSQL_DATABASE=os.environ.get("MYSQL_DATABASE", "reclamations_db"),
        # Cookie de session
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    app.cli.add_command(create_admin)
    app.cli.add_command(ensure_admin)
    app.cli.add_command(init_db_command)
    app.before_request(verifier_csrf)
    app.register_blueprint(auth_bp)
    app.register_blueprint(reclamations_bp)
    app.register_blueprint(admin_bp)

    @app.errorhandler(HTTPException)
    def erreur_http(err):
        """Toutes les erreurs HTTP sont renvoyées en JSON, sans détail interne."""
        return jsonify(erreur=err.description), err.code

    @app.after_request
    def entetes_securite(reponse):
        """En-têtes HTTP de sécurité ajoutés à chaque réponse."""
        reponse.headers["X-Content-Type-Options"] = "nosniff"
        reponse.headers["X-Frame-Options"] = "DENY"
        reponse.headers["Referrer-Policy"] = "no-referrer"
        reponse.headers["Cache-Control"] = "no-store"
        reponse.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        reponse.headers["Content-Security-Policy"] = CSP
        reponse.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        reponse.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        return reponse

    _servir_frontend(app)

    return app
