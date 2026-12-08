"""Commandes d'administration : flask --app app <commande>."""
import os
import time

import click
import pymysql
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

from .db import get_db, init_db

LONGUEUR_MIN_MDP = 12


def _inserer_admin(email, nom, mot_de_passe):
    db = get_db()
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO utilisateurs (email, nom_complet, mot_de_passe_hash, role) "
            "VALUES (%s, %s, %s, 'admin')",
            (email.strip().lower(), nom.strip(), generate_password_hash(mot_de_passe)),
        )
    db.commit()


@click.command("create-admin")
@with_appcontext
@click.option("--email", prompt="Email")
@click.option("--nom", prompt="Nom complet")
@click.password_option("--mot-de-passe", prompt="Mot de passe")
def create_admin(email, nom, mot_de_passe):
    """Crée un compte administrateur (interactif)."""
    if len(mot_de_passe) < LONGUEUR_MIN_MDP:
        raise click.BadParameter(f"{LONGUEUR_MIN_MDP} caractères minimum.")
    _inserer_admin(email, nom, mot_de_passe)
    click.echo(f"Administrateur {email} créé.")


@click.command("init-db")
@with_appcontext
@click.option("--essais", default=20, help="Tentatives de connexion à MySQL.")
def init_db_command(essais):
    """Crée les tables si elles n'existent pas (attend que MySQL soit prêt)."""
    for numero in range(1, essais + 1):
        try:
            init_db()
            click.echo("Base de données prête.")
            return
        except pymysql.err.OperationalError as err:
            if err.args[0] < 2000:      # erreur SQL (droits...) : inutile de réessayer
                raise
            click.echo(f"MySQL pas encore prêt ({numero}/{essais}) : {err.args[0]}")
            time.sleep(3)
    raise click.ClickException("Impossible de joindre MySQL.")


@click.command("ensure-admin")
@with_appcontext
def ensure_admin():
    """Crée l'admin défini par ADMIN_EMAIL / ADMIN_PASSWORD s'il n'existe aucun admin."""
    email = os.environ.get("ADMIN_EMAIL", "").strip()
    mot_de_passe = os.environ.get("ADMIN_PASSWORD", "")
    if not email or not mot_de_passe:
        click.echo("ADMIN_EMAIL / ADMIN_PASSWORD absents : aucun admin créé.")
        return
    if len(mot_de_passe) < LONGUEUR_MIN_MDP:
        raise click.ClickException(f"ADMIN_PASSWORD : {LONGUEUR_MIN_MDP} caractères minimum.")
    with get_db().cursor() as cur:
        cur.execute("SELECT COUNT(*) AS n FROM utilisateurs WHERE role = 'admin'")
        if cur.fetchone()["n"] > 0:
            click.echo("Un administrateur existe déjà.")
            return
    _inserer_admin(email, "Administrateur", mot_de_passe)
    click.echo(f"Administrateur {email} créé.")
