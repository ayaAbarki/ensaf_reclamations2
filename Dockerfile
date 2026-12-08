# Une seule image : l'interface React compilée + l'API Flask (servie par Gunicorn)

# ---- Étape 1 : compilation de l'interface React ----
FROM node:22-alpine AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---- Étape 2 : image finale (Python seulement, ni Node ni code source du front) ----
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    FRONTEND_DIST=/app/frontend \
    FLASK_APP=app

WORKDIR /app

# Utilisateur sans privilèges
RUN groupadd --system app && useradd --system --gid app --no-create-home app

COPY backend/requirements.txt .
RUN pip install -r requirements.txt

COPY backend/app/ ./app/
COPY --from=frontend /frontend/dist/ ./frontend/

USER app
EXPOSE 5000

HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=5 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:5000/api/health', timeout=2).status == 200 else 1)"

# Au démarrage : tables + admin initial (si absents), puis le serveur
CMD ["sh", "-c", "flask init-db && flask ensure-admin && exec gunicorn --bind 0.0.0.0:5000 --workers 2 --access-logfile - 'app:create_app()'"]
