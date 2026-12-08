"""Authentification : connexion, déconnexion, session, rôles, CSRF, audit."""
import hmac
import secrets
from functools import wraps

from flask import Blueprint, abort, g, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

MAX_ECHECS = 5
FENETRE_MINUTES = 15
METHODES_SURES = {"GET", "HEAD", "OPTIONS"}
# Empreinte factice : sert à garder un temps de réponse identique quand l'email est inconnu
HASH_FACTICE = generate_password_hash(secrets.token_hex(16))


def journaliser(action, details=None, utilisateur_id=None):
    """Ajoute une ligne au journal d'audit."""
    db = get_db()
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO journal_audit (utilisateur_id, action, details, adresse_ip) "
            "VALUES (%s, %s, %s, %s)",
            (utilisateur_id, action, (details or "")[:255], request.remote_addr),
        )
    db.commit()


def utilisateur_public(user):
    """Ce que le front a le droit de savoir sur l'utilisateur (jamais le hash)."""
    return {
        "id": user["id"],
        "email": user["email"],
        "nom_complet": user["nom_complet"],
        "role": user["role"],
    }


def utilisateur_courant():
    """Recharge l'utilisateur connecté depuis la base, à chaque requête."""
    if "utilisateur" not in g:
        g.utilisateur = None
        uid = session.get("utilisateur_id")
        if uid is not None:
            with get_db().cursor() as cur:
                cur.execute(
                    "SELECT * FROM utilisateurs WHERE id = %s AND actif = TRUE", (uid,)
                )
                g.utilisateur = cur.fetchone()
            if g.utilisateur is None:
                session.clear()
    return g.utilisateur


def role_requis(*roles):
    """Décorateur : 401 si non connecté, 403 si le rôle ne correspond pas."""
    def decorateur(vue):
        @wraps(vue)
        def enveloppe(*args, **kwargs):
            user = utilisateur_courant()
            if user is None:
                abort(401, "Authentification requise.")
            if user["role"] not in roles:
                abort(403, "Accès refusé.")
            return vue(*args, **kwargs)
        return enveloppe
    return decorateur


def verifier_csrf():
    """Toute requête qui modifie des données doit porter le jeton CSRF de la session."""
    if request.method in METHODES_SURES or request.endpoint == "auth.login":
        return None
    attendu = session.get("csrf")
    recu = request.headers.get("X-CSRF-Token", "")
    if not attendu or not hmac.compare_digest(attendu, recu):
        abort(403, "Jeton CSRF manquant ou invalide.")
    return None


def _trop_d_echecs(email):
    """Vrai si l'email a subi trop de connexions échouées récemment."""
    with get_db().cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) AS n FROM journal_audit "
            "WHERE action = 'connexion_echouee' AND details = %s "
            "AND cree_le > NOW() - INTERVAL %s MINUTE",
            (email, FENETRE_MINUTES),
        )
        return cur.fetchone()["n"] >= MAX_ECHECS


@bp.post("/login")
def login():
    """Connexion par email et mot de passe."""
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()[:255]
    mot_de_passe = str(data.get("mot_de_passe", ""))

    if _trop_d_echecs(email):
        abort(429, f"Trop de tentatives. Réessayez dans {FENETRE_MINUTES} minutes.")

    with get_db().cursor() as cur:
        cur.execute("SELECT * FROM utilisateurs WHERE email = %s", (email,))
        user = cur.fetchone()

    hash_a_verifier = user["mot_de_passe_hash"] if user else HASH_FACTICE
    mot_de_passe_ok = check_password_hash(hash_a_verifier, mot_de_passe)

    if not (user and user["actif"] and mot_de_passe_ok):
        journaliser("connexion_echouee", email, user["id"] if user else None)
        abort(401, "Email ou mot de passe incorrect.")

    session.clear()
    session.permanent = True
    session["utilisateur_id"] = user["id"]
    session["csrf"] = secrets.token_urlsafe(32)
    journaliser("connexion_reussie", utilisateur_id=user["id"])
    return jsonify(utilisateur=utilisateur_public(user), csrf=session["csrf"])


@bp.post("/logout")
def logout():
    """Déconnexion : la session est vidée."""
    user = utilisateur_courant()
    if user:
        journaliser("deconnexion", utilisateur_id=user["id"])
    session.clear()
    return "", 204


@bp.get("/me")
def moi():
    """Utilisateur connecté (utilisé par le front au chargement de la page)."""
    user = utilisateur_courant()
    if user is None:
        abort(401, "Authentification requise.")
    return jsonify(utilisateur=utilisateur_public(user), csrf=session["csrf"])
