import re
import threading

import pytest
import requests

from mju_alimi import __main__ as app
from mju_alimi.feeds import FEEDS, Feed

ACADEMIC = Feed("academic", "학사공지", "https://example.com/academic", "HOOK_ACADEMIC")
DORM = Feed("dorm", "생활관 공지", "https://example.com/dorm", "HOOK_DORM")
REQUIRED_ENVS = [*{feed.webhook_env for feed in FEEDS}, app.meals.WEBHOOK_ENV, "DB_PATH"]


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
        return app.run(
            {"HOOK_ACADEMIC": "hook-a", "HOOK_DORM": "hook-d", app.meals.WEBHOOK_ENV: "hook-m"}, self.db_path
        )


@pytest.fixture
def env(monkeypatch, tmp_path):
    state = Env(str(tmp_path / "test.db"))
    monkeypatch.setattr(app, "FEEDS", [ACADEMIC, DORM])
    monkeypatch.setattr(app.rss, "fetch_entries", state.fetch_entries)
    monkeypatch.setattr(app.webhook, "send_entry", state.send_entry)
    monkeypatch.setattr(app.meals, "process", lambda conn, url, now: 0)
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
    for name in REQUIRED_ENVS:
        monkeypatch.delenv(name, raising=False)

    assert app.main() == 2
    err = capsys.readouterr().err
    assert all(name in err for name in REQUIRED_ENVS)


def test_main_rejects_invalid_interval(monkeypatch, capsys):
    for name in REQUIRED_ENVS:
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


def test_excluded_entries_are_recorded_but_not_sent(env, monkeypatch):
    filtered = DORM._replace(exclude_title=r"^\[인문\]")
    monkeypatch.setattr(app, "FEEDS", [filtered])
    env.run()
    env.feeds[DORM.url] = [
        {**make_entry("d3"), "title": "[자연] 공지"},
        {**make_entry("d2"), "title": "[인문] 공지"},
        make_entry("d1"),
    ]

    assert env.run() == 0
    assert env.sent == [("hook-d", "d3")]

    monkeypatch.setattr(app, "FEEDS", [DORM])
    env.run()
    assert env.sent == []


@pytest.mark.parametrize(
    ("title", "excluded"),
    [
        ("[인문] 소방 시설 점검 안내", True),
        ("[인문 ] 2026년 승강기 정밀 검사 안내", True),
        ("\ufeff[인문] 2026년 2학기 모집 안내", True),
        ("[자연] 27년 1월 일정 안내", False),
        ("[자연} 플리마켓 안내", False),
        ("[공통] 벌레 물림 주의 안내", False),
        ("[인문/자연] 설연휴 점호 실시", False),
        ("2023-1학기 중간고사 간식행사", False),
    ],
)
def test_dorm_filter_excludes_only_humanities_campus(title, excluded):
    dorm = next(feed for feed in FEEDS if feed.key == "dorm")

    assert bool(re.search(dorm.exclude_title, title)) is excluded
