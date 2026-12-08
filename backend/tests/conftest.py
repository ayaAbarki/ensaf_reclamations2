"""Fixtures partagées par tous les tests."""
import os

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.db import get_db, init_db

MOT_DE_PASSE = "MotDePasseTest-2026"
COMPTES = {
    "etudiant": ("aya@ensaf.test", "Aya Etudiante"),
    "etudiant2": ("omar@ensaf.test", "Omar Etudiant"),
    "agent": ("agent@ensaf.test", "Sara Agent"),
    "admin": ("admin@ensaf.test", "Admin ENSA"),
}


@pytest.fixture(scope="session")
def app():
    """Application configurée sur la base de test (créée une seule fois)."""
    mot_de_passe = os.environ.get("MYSQL_TEST_PASSWORD")
    if not mot_de_passe:
        pytest.exit("Définis la variable d'environnement MYSQL_TEST_PASSWORD.", 1)

    application = create_app({
        "TESTING": True,
        "MYSQL_USER": os.environ.get("MYSQL_TEST_USER", "reclamations_test"),
        "MYSQL_PASSWORD": mot_de_passe,
        "MYSQL_DATABASE": os.environ.get("MYSQL_TEST_DATABASE", "reclamations_test"),
    })
    with application.app_context():
        init_db()
    return application


@pytest.fixture(scope="session")
def hash_test():
    """Empreinte calculée une seule fois (le hachage est volontairement lent)."""
    return generate_password_hash(MOT_DE_PASSE)


@pytest.fixture
def ids(app, hash_test):
    """Vide les tables puis crée un compte par rôle. Renvoie {nom: id}."""
    with app.app_context():
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS = 0")
            for table in ("journal_audit", "reclamations", "utilisateurs"):
                cur.execute(f"TRUNCATE TABLE {table}")
            cur.execute("SET FOREIGN_KEY_CHECKS = 1")
            resultat = {}
            for nom, (email, nom_complet) in COMPTES.items():
                role = "etudiant" if nom.startswith("etudiant") else nom
                cur.execute(
                    "INSERT INTO utilisateurs (email, nom_complet, mot_de_passe_hash, role) "
                    "VALUES (%s, %s, %s, %s)",
                    (email, nom_complet, hash_test, role),
                )
                resultat[nom] = cur.lastrowid
        db.commit()
    return resultat


class Session:
    """Client de test connecté, qui envoie automatiquement le jeton CSRF."""

    def __init__(self, client, csrf):
        self.client = client
        self.csrf = csrf

    def get(self, url, **kw):
        return self.client.get(url, **kw)

    def post(self, url, **kw):
        return self.client.post(url, headers={"X-CSRF-Token": self.csrf}, **kw)

    def patch(self, url, **kw):
        return self.client.patch(url, headers={"X-CSRF-Token": self.csrf}, **kw)


@pytest.fixture
def connecter(app, ids):  # pylint: disable=unused-argument
    """connecter("agent") renvoie une Session connectée avec ce compte."""
    def _connecter(nom):
        client = app.test_client()
        rep = client.post("/api/auth/login",
                          json={"email": COMPTES[nom][0], "mot_de_passe": MOT_DE_PASSE})
        assert rep.status_code == 200, rep.get_json()
        return Session(client, rep.get_json()["csrf"])
    return _connecter


@pytest.fixture
def reclamation():
    """Données valides pour une réclamation."""
    return {"sujet": "Note de DevOps", "description": "Ma note du contrôle n'apparaît pas."}
