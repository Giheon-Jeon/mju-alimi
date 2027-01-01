import threading

import pytest
import requests

from mju_alimi import __main__ as app
from mju_alimi.feeds import FEEDS, Feed

ACADEMIC = Feed("academic", "학사공지", "https://example.com/academic", "HOOK_ACADEMIC")
DORM = Feed("dorm", "생활관 공지", "https://example.com/dorm", "HOOK_DORM")


def make_entry(guid):
    return {"guid": guid, "title": f"공지 {guid}", "link": f"https://example.com/{guid}", "published": ""}


class Env:
    """피드와 전송을 가짜로 바꾼 실행 환경. failing에 넣은 guid나 피드 URL은 실패한다."""

    def __init__(self, db_path):
        self.db_path = db_path
        self.feeds = {ACADEMIC.url: [make_entry("a1")], DORM.url: [make_entry("d1")]}
        self.failing = set()
        self.sent = []

    def fetch_entries(self, url):
        if url in self.failing:
            raise requests.ConnectionError("down")
        return self.feeds[url]

    def send_entry(self, url, entry, feed_name):
        if entry["guid"] in self.failing:
            raise app.webhook.WebhookError("HTTP 500")
        self.sent.append((url, entry["guid"]))

    def run(self):
        self.sent = []
        return app.run({"HOOK_ACADEMIC": "hook-a", "HOOK_DORM": "hook-d"}, self.db_path)


@pytest.fixture
def env(monkeypatch, tmp_path):
    state = Env(str(tmp_path / "test.db"))
    monkeypatch.setattr(app, "FEEDS", [ACADEMIC, DORM])
    monkeypatch.setattr(app.rss, "fetch_entries", state.fetch_entries)
    monkeypatch.setattr(app.webhook, "send_entry", state.send_entry)
    return state


def test_first_run_records_without_sending(env):
    assert env.run() == 0
    assert env.sent == []


def test_new_entries_are_sent_once_oldest_first(env):
    env.run()
    env.feeds[ACADEMIC.url] = [make_entry("a3"), make_entry("a2"), make_entry("a1")]

    env.run()
    assert env.sent == [("hook-a", "a2"), ("hook-a", "a3")]

    env.run()
    assert env.sent == []


def test_each_feed_uses_its_own_webhook(env):
    env.run()
    env.feeds[ACADEMIC.url].insert(0, make_entry("a2"))
    env.feeds[DORM.url].insert(0, make_entry("d2"))

    env.run()
    assert env.sent == [("hook-a", "a2"), ("hook-d", "d2")]


def test_failed_entry_is_retried_on_next_run(env):
    env.run()
    env.feeds[ACADEMIC.url] = [make_entry("a3"), make_entry("a2"), make_entry("a1")]
    env.failing = {"a2"}

    assert env.run() == 1
    assert env.sent == [("hook-a", "a3")]

    env.failing = set()
    assert env.run() == 0
    assert env.sent == [("hook-a", "a2")]


def test_fetch_failure_does_not_stop_other_feeds(env):
    env.run()
    env.feeds[DORM.url].insert(0, make_entry("d2"))
    env.failing = {ACADEMIC.url}

    assert env.run() == 1
    assert env.sent == [("hook-d", "d2")]


def test_feed_keys_are_unique():
    assert len({feed.key for feed in FEEDS}) == len(FEEDS)


def test_main_requires_environment_variables(monkeypatch, capsys):
    for name in ("DISCORD_WEBHOOK_URL", "DISCORD_WEBHOOK_URL_DORM", "DB_PATH"):
        monkeypatch.delenv(name, raising=False)

    assert app.main() == 2
    assert "DISCORD_WEBHOOK_URL, DISCORD_WEBHOOK_URL_DORM, DB_PATH" in capsys.readouterr().err


def test_main_rejects_invalid_interval(monkeypatch, capsys):
    for name in ("DISCORD_WEBHOOK_URL", "DISCORD_WEBHOOK_URL_DORM", "DB_PATH"):
        monkeypatch.setenv(name, "x")
    monkeypatch.setenv("INTERVAL_SECONDS", "10m")

    assert app.main() == 2
    assert "INTERVAL_SECONDS" in capsys.readouterr().err


def test_run_forever_survives_errors_until_stopped(monkeypatch):
    stop = threading.Event()
    runs = []

    def run(webhook_urls, db_path):
        runs.append(db_path)
        if len(runs) == 1:
            raise RuntimeError("boom")
        stop.set()

    monkeypatch.setattr(app, "run", run)

    app.run_forever({}, "test.db", None, 0, stop)

    assert len(runs) == 2


@pytest.mark.parametrize(
    ("failed", "url", "expected"),
    [(0, "https://hc.example/x", ["https://hc.example/x"]), (1, "https://hc.example/x", []), (0, None, [])],
)
def test_ping_is_sent_only_after_successful_run(monkeypatch, failed, url, expected):
    pings = []
    monkeypatch.setattr(app, "run", lambda webhook_urls, db_path: failed)
    monkeypatch.setattr(app.monitor, "ping", pings.append)

    assert app.run_and_report({}, "test.db", url) == failed
    assert pings == expected


def test_empty_feed_counts_as_failure(env):
    env.run()
    env.feeds[ACADEMIC.url] = []
    env.feeds[DORM.url].insert(0, make_entry("d2"))

    assert env.run() == 1
    assert env.sent == [("hook-d", "d2")]
