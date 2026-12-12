"""Tests de l'API (api.py).

Ils utilisent la base DuckDB : lancer generator.py, ingest.py et features.py avant.
"""

from fastapi.testclient import TestClient

from api import app

client = TestClient(app)


def test_health_answers_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_responses_have_security_headers():
    response = client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_stats_counts_all_events():
    response = client.get("/stats")
    assert response.status_code == 200
    assert response.json()["nb_events"] > 0


def test_alerts_respects_the_limit():
    response = client.get("/alerts", params={"limit": 3})
    assert response.status_code == 200
    assert len(response.json()["alerts"]) <= 3


def test_alerts_rejects_a_too_large_limit():
    response = client.get("/alerts", params={"limit": 10000})
    assert response.status_code == 422


def test_predict_detects_a_brute_force_attempt():
    connection = {
        "hour": 14,
        "is_failed": 1,
        "ip_recent_fails": 20,
        "ip_recent_usernames": 4,
        "is_new_ip_for_user": 0,
    }
    response = client.post("/predict", json=connection)
    assert response.status_code == 200
    assert response.json()["prediction"] == "attaque"


def test_predict_accepts_a_normal_login():
    connection = {
        "hour": 10,
        "is_failed": 0,
        "ip_recent_fails": 0,
        "ip_recent_usernames": 0,
        "is_new_ip_for_user": 0,
    }
    response = client.post("/predict", json=connection)
    assert response.status_code == 200
    assert response.json()["prediction"] == "normale"


def test_predict_rejects_an_impossible_hour():
    connection = {
        "hour": 25,
        "is_failed": 0,
        "ip_recent_fails": 0,
        "ip_recent_usernames": 0,
        "is_new_ip_for_user": 0,
    }
    response = client.post("/predict", json=connection)
    assert response.status_code == 422
