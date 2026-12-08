"""Gestion des comptes (administrateur uniquement)."""
import re

import pymysql
from flask import Blueprint, abort, jsonify, request
from werkzeug.security import generate_password_hash

from .auth import journaliser, role_requis, utilisateur_courant
from .db import get_db

bp = Blueprint("admin", __name__, url_prefix="/api/utilisateurs")

ROLES = ("etudiant", "agent", "admin")
LONGUEUR_MIN_MDP = 12
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")


def _serialiser(row):
    """Ligne utilisateur vers JSON (sans le hash du mot de passe)."""
    return {**row, "actif": bool(row["actif"]), "cree_le": row["cree_le"].isoformat()}


@bp.get("")
@role_requis("admin")
def lister():
    """Liste des comptes."""
    with get_db().cursor() as cur:
        cur.execute(
            "SELECT id, email, nom_complet, role, actif, cree_le "
            "FROM utilisateurs ORDER BY role, nom_complet"
        )
        rows = cur.fetchall()
    return jsonify([_serialiser(r) for r in rows])


@bp.post("")
@role_requis("admin")
def creer():
    """Crée un compte avec un mot de passe initial."""
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    nom = str(data.get("nom_complet", "")).strip()
    role = data.get("role")
    mot_de_passe = str(data.get("mot_de_passe", ""))

    erreurs = {}
    if not EMAIL_RE.match(email) or len(email) > 255:
        erreurs["email"] = "Adresse email invalide."
    if not nom or len(nom) > 100:
        erreurs["nom_complet"] = "Nom obligatoire (100 caractères maximum)."
    if role not in ROLES:
        erreurs["role"] = "Rôle invalide."
    if len(mot_de_passe) < LONGUEUR_MIN_MDP:
        erreurs["mot_de_passe"] = f"{LONGUEUR_MIN_MDP} caractères minimum."
    if erreurs:
        return jsonify(erreurs=erreurs), 400

    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(
                "INSERT INTO utilisateurs (email, nom_complet, mot_de_passe_hash, role) "
                "VALUES (%s, %s, %s, %s)",
                (email, nom, generate_password_hash(mot_de_passe), role),
            )
            uid = cur.lastrowid
        db.commit()
    except pymysql.err.IntegrityError:
        return jsonify(erreurs={"email": "Cet email est déjà utilisé."}), 409

    journaliser("utilisateur_cree", f"{email} ({role})", utilisateur_courant()["id"])
    return jsonify(id=uid), 201


@bp.patch("/<int:uid>")
@role_requis("admin")
def modifier(uid):
    """Active/désactive un compte ou change son rôle."""
    data = request.get_json(silent=True) or {}
    admin = utilisateur_courant()
    if uid == admin["id"]:
        abort(400, "Vous ne pouvez pas modifier votre propre compte.")

    champs, params = [], []
    if "actif" in data:
        if not isinstance(data["actif"], bool):
            abort(400, "Valeur 'actif' invalide.")
        champs.append("actif = %s")
        params.append(data["actif"])
    if "role" in data:
        if data["role"] not in ROLES:
            abort(400, "Rôle invalide.")
        champs.append("role = %s")
        params.append(data["role"])
    if not champs:
        abort(400, "Rien à modifier.")

    db = get_db()
    with db.cursor() as cur:
        cur.execute(
            f"UPDATE utilisateurs SET {', '.join(champs)} WHERE id = %s",  # nosec B608
            (*params, uid),
        )
        trouvees = cur.rowcount
    db.commit()
    if trouvees == 0:
        abort(404, "Utilisateur introuvable.")
    journaliser("utilisateur_modifie", f"utilisateur {uid}: {data}", admin["id"])
    return jsonify(id=uid)
