"""Tests de la gestion des comptes."""


def test_admin_cree_un_compte_qui_peut_se_connecter(app, connecter):
    admin = connecter("admin")
    rep = admin.post("/api/utilisateurs", json={
        "email": "nouveau@ensaf.test", "nom_complet": "Nouvel Agent",
        "role": "agent", "mot_de_passe": "UnMotDePasseLong1",
    })
    assert rep.status_code == 201
    login = app.test_client().post("/api/auth/login", json={
        "email": "nouveau@ensaf.test", "mot_de_passe": "UnMotDePasseLong1"})
    assert login.get_json()["utilisateur"]["role"] == "agent"


def test_mot_de_passe_trop_court_et_email_invalide(connecter):
    rep = connecter("admin").post("/api/utilisateurs", json={
        "email": "pas-un-email", "nom_complet": "X", "role": "etudiant",
        "mot_de_passe": "court"})
    assert rep.status_code == 400
    assert set(rep.get_json()["erreurs"]) == {"email", "mot_de_passe"}


def test_email_en_double(connecter):
    rep = connecter("admin").post("/api/utilisateurs", json={
        "email": "aya@ensaf.test", "nom_complet": "Doublon", "role": "etudiant",
        "mot_de_passe": "UnMotDePasseLong1"})
    assert rep.status_code == 409


def test_admin_ne_peut_pas_se_desactiver(connecter, ids):
    admin = connecter("admin")
    rep = admin.patch(f"/api/utilisateurs/{ids['admin']}", json={"actif": False})
    assert rep.status_code == 400


def test_liste_sans_hash(connecter):
    liste = connecter("admin").get("/api/utilisateurs").get_json()
    assert len(liste) == 4
    assert all("mot_de_passe_hash" not in u for u in liste)


def test_agent_interdit_gestion_comptes(connecter):
    assert connecter("agent").get("/api/utilisateurs").status_code == 403
