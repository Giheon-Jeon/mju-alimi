import requests

from mju_alimi import monitor

PING_URL = "https://hc.example/secret-uuid"


def test_ping_failure_is_swallowed_without_leaking_url(monkeypatch, capsys):
    def get(url, timeout):
        raise requests.ConnectionError(f"failed: {url}")

    monkeypatch.setattr(monitor.requests, "get", get)

    monitor.ping(PING_URL)

    err = capsys.readouterr().err
    assert "ConnectionError" in err
    assert "secret-uuid" not in err
