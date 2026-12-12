"""Tests du générateur de logs (generator.py)."""

from datetime import datetime

from generator import (
    ATTACKER_IPS,
    USERS,
    generate_brute_force,
    generate_suspicious_login,
    make_event,
)

MOMENT = datetime(2026, 11, 1, 14, 0, 0)


def test_make_event_builds_the_expected_dict():
    event = make_event(MOMENT, "alice", "10.0.0.11", "login_success", "normal")
    assert event == {
        "timestamp": "2026-11-01T14:00:00",
        "service": "ssh",
        "username": "alice",
        "source_ip": "10.0.0.11",
        "event": "login_success",
        "label": "normal",
    }


def test_brute_force_has_between_30_and_60_attempts():
    events = generate_brute_force(MOMENT)
    assert 30 <= len(events) <= 60


def test_brute_force_is_only_failures_from_one_attacker_ip():
    events = generate_brute_force(MOMENT)
    attacker_ip = events[0]["source_ip"]
    assert attacker_ip in ATTACKER_IPS
    for event in events:
        assert event["source_ip"] == attacker_ip
        assert event["event"] == "login_failed"
        assert event["label"] == "brute_force"


def test_suspicious_login_is_a_success_from_an_attacker_ip():
    event = generate_suspicious_login(MOMENT)
    assert event["username"] in USERS
    assert event["source_ip"] in ATTACKER_IPS
    assert event["event"] == "login_success"
    assert event["label"] == "suspicious_login"
