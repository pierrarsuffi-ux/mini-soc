"""API web du Mini-SOC : statistiques, alertes et prédiction en direct."""

import os
from functools import lru_cache

import duckdb
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sklearn.ensemble import RandomForestClassifier

from assistant import AssistantError, ask_gemini, build_context
from ingest import DB_FILE
from model import FEATURE_COLUMNS, load_features

load_dotenv()

ALERT_THRESHOLD = 0.5

# La documentation interactive (/docs) est pratique pour les démos, mais elle révèle
# le fonctionnement de l'API : on peut la couper en production avec MINISOC_DOCS=false.
SHOW_DOCS = os.getenv("MINISOC_DOCS", "true").lower() == "true"

app = FastAPI(
    title="Mini-SOC API",
    description="Détection d'attaques sur des logs de connexion SSH.",
    version="0.1.0",
    docs_url="/docs" if SHOW_DOCS else None,
    redoc_url="/redoc" if SHOW_DOCS else None,
    openapi_url="/openapi.json" if SHOW_DOCS else None,
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Ajoute des en-têtes de sécurité à chaque réponse."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


class Connection(BaseModel):
    """Les features d'une connexion, telles que les calcule features.py."""

    hour: int = Field(ge=0, le=23, description="Heure de la connexion (0 à 23)")
    is_failed: int = Field(ge=0, le=1, description="1 si la tentative a échoué, sinon 0")
    ip_recent_fails: int = Field(ge=0, description="Échecs de cette IP dans les 5 minutes précédentes")
    ip_recent_usernames: int = Field(
        ge=0, description="Comptes différents essayés par cette IP dans les 5 minutes précédentes"
    )
    is_new_ip_for_user: int = Field(ge=0, le=1, description="1 si ce compte n'a jamais utilisé cette IP")


class Question(BaseModel):
    """Une question posée en français à l'assistant IA."""

    question: str = Field(min_length=3, max_length=500, description="La question de l'analyste")


@lru_cache
def get_model():
    """Entraîne le modèle au premier appel, puis le garde en mémoire pour les suivants."""
    X, y = load_features()
    model = RandomForestClassifier(random_state=42)
    model.fit(X, y)
    return model


@app.get("/health")
def health():
    """Vérifie que l'API répond."""
    return {"status": "ok"}


@app.get("/stats")
def stats():
    """Quelques chiffres sur les logs chargés dans la base."""
    query = """
        SELECT
            COUNT(*),
            SUM(CASE WHEN event = 'login_failed' THEN 1 ELSE 0 END),
            COUNT(DISTINCT source_ip),
            COUNT(DISTINCT username)
        FROM raw_logs
    """
    with duckdb.connect(DB_FILE, read_only=True) as con:
        nb_events, nb_failed, nb_ips, nb_usernames = con.execute(query).fetchall()[0]

    return {
        "nb_events": nb_events,
        "nb_failed": int(nb_failed),
        "nb_source_ips": nb_ips,
        "nb_usernames": nb_usernames,
    }


@app.get("/alerts")
def alerts(limit: int = Query(default=20, ge=1, le=500, description="Nombre maximum d'alertes renvoyées")):
    """Les connexions que le modèle juge suspectes, dans l'ordre chronologique."""
    columns = ["timestamp", "username", "source_ip", "event"] + FEATURE_COLUMNS
    query = f"SELECT {', '.join(columns)} FROM features ORDER BY timestamp"
    with duckdb.connect(DB_FILE, read_only=True) as con:
        rows = con.execute(query).fetchall()

    probabilities = get_model().predict_proba([row[4:] for row in rows])[:, 1]

    found = []
    for row, probability in zip(rows, probabilities):
        if probability >= ALERT_THRESHOLD:
            found.append({
                "timestamp": row[0].isoformat(),
                "username": row[1],
                "source_ip": row[2],
                "event": row[3],
                "probability": round(float(probability), 2),
            })

    return {"nb_alerts": len(found), "alerts": found[:limit]}


@app.post("/predict")
def predict(connection: Connection):
    """Prédit si une connexion est une attaque, à partir de ses features."""
    features = [[getattr(connection, name) for name in FEATURE_COLUMNS]]
    probability = float(get_model().predict_proba(features)[0][1])
    return {
        "prediction": "attaque" if probability >= ALERT_THRESHOLD else "normale",
        "probability": round(probability, 2),
    }


@app.post("/ask")
def ask(body: Question):
    """Pose une question à l'assistant IA, qui répond à partir des statistiques et des alertes."""
    context = build_context(stats(), alerts(limit=500)["alerts"])
    try:
        answer = ask_gemini(body.question, context)
    except AssistantError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return {"question": body.question, "answer": answer}
