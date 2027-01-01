import pytest
import requests

from mju_alimi import webhook

WEBHOOK_URL = "https://discord.example/api/webhooks/1/secret-token"
ENTRY = {
    "guid": "1",
    "title": "@everyone 공지",
    "link": "https://example.com/1",
    "published": "2026-12-31 15:10:47.0",
}


class FakeResponse:
    def __init__(self, status_code, headers=None):
        self.status_code = status_code
        self.headers = headers or {}
        self.ok = status_code < 400


def fake_post(monkeypatch, responses):
    calls = []

    def post(url, json, timeout):
        calls.append(json)
        return responses[len(calls) - 1]

    monkeypatch.setattr(webhook.requests, "post", post)
    return calls


def test_payload_blocks_mentions_and_links_to_entry():
    payload = webhook.build_payload(ENTRY, "학사공지")

    assert payload["allowed_mentions"] == {"parse": []}
    assert payload["embeds"][0]["url"] == ENTRY["link"]
    assert payload["embeds"][0]["author"] == {"name": "학사공지"}


def test_payload_truncates_long_title():
    payload = webhook.build_payload({**ENTRY, "title": "가" * 300}, "학사공지")

    assert len(payload["embeds"][0]["title"]) == 256


def test_send_entry_waits_and_retries_on_rate_limit(monkeypatch):
    calls = fake_post(monkeypatch, [FakeResponse(429, {"Retry-After": "2"}), FakeResponse(204)])
    sleeps = []
    monkeypatch.setattr(webhook.time, "sleep", sleeps.append)

    webhook.send_entry(WEBHOOK_URL, ENTRY, "학사공지")

    assert len(calls) == 2
    assert sleeps == [2.0]


def test_send_entry_raises_on_http_error(monkeypatch):
    calls = fake_post(monkeypatch, [FakeResponse(404)])

    with pytest.raises(webhook.WebhookError, match="HTTP 404"):
        webhook.send_entry(WEBHOOK_URL, ENTRY, "학사공지")
    assert len(calls) == 1


def test_connection_error_does_not_leak_webhook_url(monkeypatch):
    def post(url, json, timeout):
        raise requests.ConnectionError(f"failed: {url}")

    monkeypatch.setattr(webhook.requests, "post", post)

    with pytest.raises(webhook.WebhookError) as error:
        webhook.send_entry(WEBHOOK_URL, ENTRY, "학사공지")
    assert "secret-token" not in str(error.value)
