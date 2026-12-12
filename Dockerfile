# Image Docker du Mini-SOC : l'API, prête à l'emploi, avec ses données générées.

# 1. Point de départ : une image officielle avec Python 3.12, en version légère
FROM python:3.12-slim

# 2. Réglages Python : pas de fichiers .pyc, et les logs s'affichent immédiatement
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 3. Dossier de travail dans le conteneur
WORKDIR /app

# 4. Les dépendances d'abord : Docker garde cette étape en cache tant que
#    requirements.txt ne change pas (les reconstructions sont alors bien plus rapides)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Le code, puis la génération des données et de la base DuckDB
COPY src/ src/
RUN python src/minisoc/generator.py \
    && python src/minisoc/ingest.py \
    && python src/minisoc/features.py

# 6. Sécurité : l'API ne tourne pas en administrateur (root), mais avec un utilisateur limité
RUN useradd --create-home minisoc && chown -R minisoc /app
USER minisoc

# 7. Démarrage de l'API sur le port 8000
EXPOSE 8000
CMD ["uvicorn", "api:app", "--app-dir", "src/minisoc", "--host", "0.0.0.0", "--port", "8000", "--no-server-header"]
