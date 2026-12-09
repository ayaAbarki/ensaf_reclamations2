# ENSAF Réclamations — projet DevSecOps (version simplifiée)

Application de dépôt et de suivi des réclamations (étudiant, agent, administrateur),
livrée avec un pipeline **Jenkins** qui teste, analyse la sécurité, construit l'image
**Docker**, déploie l'application et lance un scan dynamique **OWASP ZAP**.

## Aperçu de l'application

### Connexion
Page d'accueil commune aux trois rôles. Les comptes sont créés par l'administration de l'école.

![Page de connexion](captures/connexion.png)

### Espace étudiant
L'étudiant suit l'avancement de sa réclamation (Déposée, En cours, Résolue) et lit la réponse de l'administration.

![Suivi d'une réclamation côté étudiant](captures/etudiant-suivi.png)

### Espace agent
La file des réclamations est triée par ancienneté, avec un compteur de jours d'attente (J+9) et une recherche par étudiant.

![File des réclamations côté agent](captures/agent-file.png)

L'agent change le statut et rédige la réponse. Une réponse est obligatoire pour passer en « Résolue ».

![Traitement d'une réclamation](captures/agent-traitement.png)

### Espace administrateur
L'administrateur crée les comptes, change les rôles et désactive les utilisateurs.

![Gestion des comptes](captures/admin-comptes.png)

## Ce qui a été simplifié

| Avant | Maintenant |
|---|---|
| 3 conteneurs (MySQL, Flask, Nginx) + 2 Dockerfiles | 2 conteneurs (MySQL + une seule image `app`) : Flask sert l'API **et** l'interface React compilée |
| Script shell d'initialisation MySQL (erreurs de fins de ligne sous Windows) | Les tables et le premier admin sont créés automatiquement au démarrage de `app` |
| SonarQube + Nexus (plusieurs Go, très lents) | Outils de sécurité légers lancés en conteneurs par Jenkins, sans rien installer |
| Jenkins à configurer à la main | Jenkins prêt à l'emploi : plugins, compte admin et job créés automatiquement |

## Structure

```
backend/            API Flask (app/), tests pytest (tests/)
frontend/           Interface React (Vite)
captures/           Captures d'écran de l'application
Dockerfile          Image unique : compile React puis l'embarque dans l'image Python
docker-compose.yml  MySQL + app  ->  http://localhost:8080
Jenkinsfile         Pipeline DevSecOps
jenkins/            Jenkins en Docker  ->  http://localhost:8081
.gitleaks.toml      Configuration de la détection de secrets
```

## Le pipeline Jenkins

| # | Étape | Outil | Bloquant ? |
|---|---|---|---|
| 1 | Détection de secrets | Gitleaks | non (orange) |
| 2 | SAST Python | Bandit | non (orange) |
| 2 | Dépendances vulnérables (SCA) | pip-audit, npm audit | non (orange) |
| 3 | Tests unitaires + couverture | pytest (MySQL jetable) | **oui** |
| 4 | Build de l'image | Docker | **oui** |
| 5 | Scan de l'image | Trivy | non (orange) |
| 6 | Déploiement | docker compose | **oui** |
| 7 | DAST (scan de l'appli en marche) | OWASP ZAP baseline | non (orange) |

Les rapports (`bandit.txt`, `pip-audit.txt`, `npm-audit.txt`, `tests.xml`, `trivy.txt`,
`zap-report.html`, `gitleaks.json`) sont archivés dans chaque build (lien **Artifacts**).

Sécurité de l'application elle-même : mots de passe hachés, session en cookie HttpOnly
+ SameSite, jeton CSRF, contrôle des rôles côté serveur, blocage après 5 échecs de connexion,
journal d'audit, requêtes SQL paramétrées, en-têtes de sécurité (CSP, X-Frame-Options...),
conteneur non-root sans capacités Linux, base MySQL non exposée.

---

## Prérequis

- **Docker Desktop** lancé (moteur WSL 2), avec au moins 4 Go de mémoire.
- **Git**.

Au premier lancement, Docker télécharge les images de base (Python, Node, MySQL, Jenkins,
puis Trivy et ZAP pendant le pipeline) : compte 10 à 20 minutes selon la connexion.
Les lancements suivants sont rapides.

## A. Lancer l'application seule (sans Jenkins)

Dans PowerShell, depuis le dossier du projet :

```powershell
Copy-Item .env.example .env
notepad .env          # remplacer chaque "a-remplacer" (ADMIN_PASSWORD : 12 caractères minimum)
docker compose up -d --build
docker compose ps     # attendre que "app" soit "healthy" (environ 30 s)
```

Ouvrir **http://localhost:8080** et se connecter avec `ADMIN_EMAIL` / `ADMIN_PASSWORD`.
Depuis l'écran **Comptes**, créer un agent et un étudiant pour tester les autres espaces.

```powershell
docker compose logs -f app     # voir les journaux
docker compose down            # arrêter (les données sont conservées)
docker compose down -v         # arrêter ET effacer la base
```

## B. Lancer le pipeline Jenkins

1. **Pousser ce code sur GitHub** : Jenkins récupère le code depuis le dépôt.
2. Configurer et démarrer Jenkins :

   ```powershell
   cd jenkins
   Copy-Item .env.example .env
   notepad .env          # mot de passe Jenkins + les MÊMES secrets que le .env de la racine
   docker compose up -d --build
   ```

3. Ouvrir **http://localhost:8081**, se connecter (`JENKINS_ADMIN_ID` / `JENKINS_ADMIN_PASSWORD`).
4. Ouvrir le job **ensaf-reclamations**, puis cliquer sur **Lancer un build** (*Build Now*).
5. À la fin : l'application est déployée sur **http://localhost:8080**, et les rapports
   sont dans **Artifacts**.

## Lancer les tests sans Docker (facultatif)

Il faut un MySQL local avec une base `reclamations_test`.

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
$env:MYSQL_TEST_PASSWORD = "..."
python -m pytest -v
```

(Sur un PC qui bloque `pip.exe` ou `pytest.exe`, toujours passer par `python -m ...`.)

## Dépannage

| Problème | Solution |
|---|---|
| `port is already allocated` (8080 ou 8081) | Un autre programme utilise le port : l'arrêter, ou changer `"8080:5000"` dans `docker-compose.yml` |
| `app` redémarre en boucle, « Access denied » dans `docker compose logs app` | Les mots de passe MySQL ont changé après la création de la base : `docker compose down -v` puis relancer |
| Le build Jenkins échoue à « Déploiement » avec la même erreur | Même cause : les secrets de `jenkins/.env` doivent être identiques à ceux du `.env` racine (ou faire `docker compose down -v` à la racine) |
| `Cannot connect to the Docker daemon` dans Jenkins | Docker Desktop doit être lancé avant Jenkins : démarrer Docker Desktop puis `docker compose restart` dans `jenkins/` |
| Build orange (UNSTABLE) | Normal si un outil de sécurité a trouvé quelque chose : lire le rapport dans *Artifacts* |