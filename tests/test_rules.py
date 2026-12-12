"""Tests des fonctions de la règle de détection (rules.py)."""

from rules import is_different_ip, is_too_close


def make_login(timestamp, source_ip):
    """Fabrique une connexion minimale, juste pour les tests."""
    return {"timestamp": timestamp, "source_ip": source_ip}


def test_30_seconds_apart_is_too_close():
    previous = make_login("2026-11-01T14:18:00", "10.0.0.11")
    current = make_login("2026-11-01T14:18:30", "10.0.0.11")
    assert is_too_close(previous, current)


def test_2_minutes_apart_is_not_too_close():
    previous = make_login("2026-11-01T14:18:00", "10.0.0.11")
    current = make_login("2026-11-01T14:20:00", "10.0.0.11")
    assert not is_too_close(previous, current)


def test_exactly_60_seconds_is_not_too_close():
    previous = make_login("2026-11-01T14:18:00", "10.0.0.11")
    current = make_login("2026-11-01T14:19:00", "10.0.0.11")
    assert not is_too_close(previous, current)


def test_two_ips_are_different():
    previous = make_login("2026-11-01T14:18:00", "203.0.113.42")
    current = make_login("2026-11-01T14:18:12", "10.0.0.11")
    assert is_different_ip(previous, current)


def test_same_ip_is_not_different():
    previous = make_login("2026-11-01T14:18:00", "10.0.0.11")
    current = make_login("2026-11-01T14:18:12", "10.0.0.11")
    assert not is_different_ip(previous, current)
