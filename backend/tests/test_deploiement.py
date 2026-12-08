"""Tests des éléments ajoutés pour le déploiement Docker."""
import pytest

from app import create_app
from app.commands import ensure_admin, init_db_command


@pytest.fixture
def app_avec_front(app, tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("<div id=root></div>", encoding="utf-8")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    monkeypatch.setenv("FRONTEND_DIST", str(tmp_path))
    return create_app({**{k: app.config[k] for k in app.config if k.startswith("MYSQL")},
                       "TESTING": True})


def test_front_servi_et_routes_react(app_avec_front):
    client = app_avec_front.test_client()
    assert b"root" in client.get("/").data
    assert b"root" in client.get("/agent/reclamations/3").data      # React Router
    assert client.get("/assets/app.js").data == b"console.log(1)"
    assert client.get("/api/inconnue").status_code == 404           # pas d'index.html pour l'API
    assert client.get("/api/health").get_json() == {"status": "ok"}


def test_entetes_csp(app):
    rep = app.test_client().get("/api/health")
    assert "default-src 'self'" in rep.headers["Content-Security-Policy"]


def test_init_db_idempotent(app):
    rep = app.test_cli_runner().invoke(init_db_command)
    assert "Base de données prête." in rep.output


def test_ensure_admin(app, ids, monkeypatch):  # pylint: disable=unused-argument
    runner = app.test_cli_runner()
    monkeypatch.setenv("ADMIN_EMAIL", "nouvel-admin@ensaf.test")
    monkeypatch.setenv("ADMIN_PASSWORD", "UnMotDePasseLong-2026")
    # La fixture "ids" crée déjà un admin : rien n'est ajouté
    assert "existe déjà" in runner.invoke(ensure_admin).output

    monkeypatch.setenv("ADMIN_PASSWORD", "court")
    assert runner.invoke(ensure_admin).exit_code != 0

    monkeypatch.delenv("ADMIN_EMAIL")
    assert "aucun admin créé" in runner.invoke(ensure_admin).output
