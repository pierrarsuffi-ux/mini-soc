"""Tests de l'assistant IA (assistant.py et route /ask).

Ils n'appellent jamais le vrai Gemini : la fonction ask_gemini est remplacée par une fausse.
"""

from fastapi.testclient import TestClient

import api
from assistant import AssistantError, build_context

client = TestClient(api.app)

STATS = {"nb_events": 10, "nb_failed": 4, "nb_source_ips": 2, "nb_usernames": 3}
ALERTS = [
    {"timestamp": "2026-11-01T14:17:19", "username": "root", "source_ip": "203.0.113.42",
     "event": "login_failed", "probability": 0.94},
    {"timestamp": "2026-11-01T14:18:01", "username": "alice", "source_ip": "203.0.113.42",
     "event": "login_success", "probability": 0.81},
]


def test_context_contains_the_stats_and_the_attacker_ip():
    context = build_context(STATS, ALERTS)
    assert "10 événements" in context
    assert "203.0.113.42" in context
    assert "2 alertes" in context


def test_context_highlights_successful_logins():
    context = build_context(STATS, ALERTS)
    assert "CONNEXIONS RÉUSSIES : alice à 2026-11-01T14:18:01" in context


def test_ask_returns_the_assistant_answer(monkeypatch):
    def fake_ask_gemini(question, context):
        return "Réponse de test"

    monkeypatch.setattr(api, "ask_gemini", fake_ask_gemini)
    response = client.post("/ask", json={"question": "Y a-t-il eu des attaques ?"})
    assert response.status_code == 200
    assert response.json()["answer"] == "Réponse de test"


def test_ask_answers_503_when_the_assistant_is_unavailable(monkeypatch):
    def broken_ask_gemini(question, context):
        raise AssistantError("Clé GEMINI_API_KEY absente")

    monkeypatch.setattr(api, "ask_gemini", broken_ask_gemini)
    response = client.post("/ask", json={"question": "Y a-t-il eu des attaques ?"})
    assert response.status_code == 503


def test_ask_rejects_an_empty_question():
    response = client.post("/ask", json={"question": ""})
    assert response.status_code == 422
