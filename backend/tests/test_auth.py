"""Tests de l'authentification et des protections associées."""
from .conftest import COMPTES, MOT_DE_PASSE


def test_health(app):
    assert app.test_client().get("/api/health").get_json() == {"status": "ok"}


def test_connexion_reussie(app, ids):
    client = app.test_client()
    rep = client.post("/api/auth/login",
                      json={"email": "AYA@ensaf.test ", "mot_de_passe": MOT_DE_PASSE})
    assert rep.status_code == 200
    corps = rep.get_json()
    assert corps["utilisateur"]["id"] == ids["etudiant"]
    assert "mot_de_passe_hash" not in corps["utilisateur"]
    cookie = rep.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie


def test_message_identique_email_inconnu_ou_mauvais_mdp(app, ids):  # pylint: disable=unused-argument
    client = app.test_client()
    mauvais_mdp = client.post("/api/auth/login",
                              json={"email": COMPTES["agent"][0], "mot_de_passe": "faux"})
    inconnu = client.post("/api/auth/login",
                          json={"email": "personne@ensaf.test", "mot_de_passe": "faux"})
    assert mauvais_mdp.status_code == inconnu.status_code == 401
    assert mauvais_mdp.get_json() == inconnu.get_json()


def test_force_brute_bloquee(app, ids):  # pylint: disable=unused-argument
    client = app.test_client()
    for _ in range(5):
        client.post("/api/auth/login",
                    json={"email": COMPTES["agent"][0], "mot_de_passe": "faux"})
    rep = client.post("/api/auth/login",
                      json={"email": COMPTES["agent"][0], "mot_de_passe": MOT_DE_PASSE})
    assert rep.status_code == 429


def test_me_sans_connexion(app):
    assert app.test_client().get("/api/auth/me").status_code == 401


def test_csrf_obligatoire(connecter, reclamation):
    session = connecter("etudiant")
    sans_jeton = session.client.post("/api/mes-reclamations", json=reclamation)
    assert sans_jeton.status_code == 403
    assert session.post("/api/mes-reclamations", json=reclamation).status_code == 201


def test_deconnexion(connecter):
    session = connecter("etudiant")
    assert session.post("/api/auth/logout").status_code == 204
    assert session.get("/api/auth/me").status_code == 401


def test_compte_desactive_perd_sa_session(connecter, ids):
    etudiant = connecter("etudiant")
    admin = connecter("admin")
    admin.patch(f"/api/utilisateurs/{ids['etudiant']}", json={"actif": False})
    assert etudiant.get("/api/mes-reclamations").status_code == 401


def test_entetes_securite(app):
    rep = app.test_client().get("/api/health")
    assert rep.headers["X-Content-Type-Options"] == "nosniff"
    assert rep.headers["X-Frame-Options"] == "DENY"
