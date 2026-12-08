"""Réclamations : espace étudiant et espace agent."""
from flask import Blueprint, abort, jsonify, request

from .auth import journaliser, role_requis, utilisateur_courant
from .db import get_db

bp = Blueprint("reclamations", __name__, url_prefix="/api")

STATUTS = ("ouverte", "en_cours", "resolue")
LIMITES = {"sujet": 150, "description": 2000}
LIMITE_REPONSE = 2000

SELECT_RECLAMATION = (
    "SELECT r.id, r.sujet, r.description, r.statut, r.reponse, r.cree_le, r.modifiee_le, "
    "e.nom_complet AS etudiant_nom, e.email AS etudiant_email, "
    "a.nom_complet AS agent_nom "
    "FROM reclamations r "
    "JOIN utilisateurs e ON e.id = r.etudiant_id "
    "LEFT JOIN utilisateurs a ON a.id = r.traitee_par "
)


def _valider(data):
    """Vérifie les champs obligatoires et leur longueur."""
    erreurs = {}
    for champ, maxi in LIMITES.items():
        valeur = data.get(champ)
        if not isinstance(valeur, str) or not valeur.strip():
            erreurs[champ] = "Champ obligatoire."
        elif len(valeur) > maxi:
            erreurs[champ] = f"{maxi} caractères maximum."
    return erreurs


def _serialiser(row):
    """Convertit une ligne MySQL en JSON (dates au format ISO)."""
    return {
        **row,
        "cree_le": row["cree_le"].isoformat(),
        "modifiee_le": row["modifiee_le"].isoformat(),
    }


def _echapper_like(texte):
    """Neutralise les jokers % et _ de LIKE dans une saisie utilisateur."""
    return texte.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@bp.get("/health")
def health():
    """Health check : l'app répond et la base est accessible."""
    try:
        with get_db().cursor() as cur:
            cur.execute("SELECT 1")
    except Exception:  # pylint: disable=broad-exception-caught
        return jsonify(status="indisponible"), 503
    return jsonify(status="ok")


# ---------- Espace étudiant ----------

@bp.get("/mes-reclamations")
@role_requis("etudiant")
def mes_reclamations():
    """Les réclamations de l'étudiant connecté, et seulement les siennes."""
    with get_db().cursor() as cur:
        cur.execute(
            SELECT_RECLAMATION + "WHERE r.etudiant_id = %s ORDER BY r.cree_le DESC",
            (utilisateur_courant()["id"],),
        )
        rows = cur.fetchall()
    return jsonify([_serialiser(r) for r in rows])


@bp.post("/mes-reclamations")
@role_requis("etudiant")
def creer():
    """L'étudiant connecté dépose une réclamation."""
    data = request.get_json(silent=True) or {}
    erreurs = _valider(data)
    if erreurs:
        return jsonify(erreurs=erreurs), 400

    user = utilisateur_courant()
    db = get_db()
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO reclamations (etudiant_id, sujet, description) "
            "VALUES (%s, %s, %s)",
            (user["id"], data["sujet"].strip(), data["description"].strip()),
        )
        rid = cur.lastrowid
    db.commit()
    journaliser("reclamation_creee", f"reclamation {rid}", user["id"])
    return jsonify(id=rid), 201


@bp.get("/mes-reclamations/<int:rid>")
@role_requis("etudiant")
def ma_reclamation(rid):
    """Détail d'une réclamation, uniquement si elle appartient à l'étudiant."""
    with get_db().cursor() as cur:
        cur.execute(
            SELECT_RECLAMATION + "WHERE r.id = %s AND r.etudiant_id = %s",
            (rid, utilisateur_courant()["id"]),
        )
        row = cur.fetchone()
    if row is None:
        abort(404, "Réclamation introuvable.")
    return jsonify(_serialiser(row))


# ---------- Espace agent ----------

@bp.get("/reclamations")
@role_requis("agent")
def lister():
    """Toutes les réclamations, les plus anciennes d'abord, filtrables."""
    statut = request.args.get("statut")
    recherche = request.args.get("q", "").strip()[:100]

    conditions, params = [], []
    if statut:
        if statut not in STATUTS:
            abort(400, "Statut invalide.")
        conditions.append("r.statut = %s")
        params.append(statut)
    if recherche:
        motif = f"%{_echapper_like(recherche)}%"
        conditions.append("(e.nom_complet LIKE %s OR e.email LIKE %s)")
        params += [motif, motif]

    sql = SELECT_RECLAMATION
    if conditions:
        sql += "WHERE " + " AND ".join(conditions) + " "
    sql += "ORDER BY r.cree_le ASC, r.id ASC"

    with get_db().cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    return jsonify([_serialiser(r) for r in rows])


@bp.get("/reclamations/stats")
@role_requis("agent")
def statistiques():
    """Compteurs par statut et ancienneté de la plus vieille réclamation ouverte."""
    with get_db().cursor() as cur:
        cur.execute("SELECT statut, COUNT(*) AS n FROM reclamations GROUP BY statut")
        compteurs = {s: 0 for s in STATUTS}
        compteurs.update({r["statut"]: r["n"] for r in cur.fetchall()})
        cur.execute(
            "SELECT TIMESTAMPDIFF(DAY, MIN(cree_le), NOW()) AS jours "
            "FROM reclamations WHERE statut <> 'resolue'"
        )
        plus_ancienne = cur.fetchone()["jours"]
    return jsonify(compteurs=compteurs, plus_ancienne_jours=plus_ancienne)


@bp.get("/reclamations/<int:rid>")
@role_requis("agent")
def detail(rid):
    """Détail d'une réclamation (agent)."""
    with get_db().cursor() as cur:
        cur.execute(SELECT_RECLAMATION + "WHERE r.id = %s", (rid,))
        row = cur.fetchone()
    if row is None:
        abort(404, "Réclamation introuvable.")
    return jsonify(_serialiser(row))


@bp.patch("/reclamations/<int:rid>")
@role_requis("agent")
def traiter(rid):
    """L'agent change le statut et/ou rédige la réponse."""
    data = request.get_json(silent=True) or {}
    statut = data.get("statut")
    reponse = data.get("reponse")

    if statut not in STATUTS:
        return jsonify(erreurs={"statut": "Statut invalide."}), 400
    if reponse is not None and (not isinstance(reponse, str) or len(reponse) > LIMITE_REPONSE):
        return jsonify(erreurs={"reponse": f"{LIMITE_REPONSE} caractères maximum."}), 400
    if statut == "resolue" and not (reponse or "").strip():
        return jsonify(erreurs={"reponse": "Une réponse est requise pour clore."}), 400

    agent = utilisateur_courant()
    db = get_db()
    with db.cursor() as cur:
        cur.execute(
            "UPDATE reclamations SET statut = %s, reponse = %s, traitee_par = %s "
            "WHERE id = %s",
            (statut, (reponse or "").strip() or None, agent["id"], rid),
        )
        trouvees = cur.rowcount
    db.commit()
    if trouvees == 0:
        abort(404, "Réclamation introuvable.")
    journaliser("reclamation_modifiee", f"reclamation {rid} -> {statut}", agent["id"])
    return jsonify(id=rid, statut=statut)
