"""Gestion de la connexion MySQL."""
import pymysql
from flask import current_app, g
from pymysql.constants import CLIENT


def get_db():
    """Retourne la connexion de la requête en cours (créée à la demande)."""
    if "db" not in g:
        cfg = current_app.config
        g.db = pymysql.connect(
            host=cfg["MYSQL_HOST"],
            port=cfg["MYSQL_PORT"],
            user=cfg["MYSQL_USER"],
            password=cfg["MYSQL_PASSWORD"],
            database=cfg["MYSQL_DATABASE"],
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            client_flag=CLIENT.FOUND_ROWS,
            connect_timeout=5,
        )
    return g.db


def close_db(_exc=None):
    """Ferme la connexion à la fin de la requête."""
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    """Crée les tables à partir de schema.sql (utilisé par les tests)."""
    with current_app.open_resource("schema.sql") as fichier:
        sql = fichier.read().decode("utf-8")
    db = get_db()
    with db.cursor() as cur:
        for instruction in sql.split(";"):
            if instruction.strip():
                cur.execute(instruction)
    db.commit()


def init_app(app):
    """Enregistre la fermeture automatique de la connexion."""
    app.teardown_appcontext(close_db)
