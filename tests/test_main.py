import pytest

from mju_alimi import __main__ as app


def make_entry(guid):
    return {"guid": guid, "title": f"공지 {guid}", "link": f"https://example.com/{guid}", "published": ""}


@pytest.fixture
def env(monkeypatch, tmp_path):
    """피드와 전송을 가짜로 바꾼다. failing에 넣은 guid는 전송에 실패한다."""

    class Env:
        feed = [make_entry("1")]
        sent = []
        failing = set()

        def run(self):
            self.sent = []
            return app.run("https://discord.example/hook", str(tmp_path / "test.db"))

    state = Env()
    state.failing = set()

    def send_entry(url, entry):
        if entry["guid"] in state.failing:
            raise app.webhook.WebhookError("HTTP 500")
        state.sent.append(entry["guid"])

    monkeypatch.setattr(app.rss, "fetch_entries", lambda url: state.feed)
    monkeypatch.setattr(app.webhook, "send_entry", send_entry)
    return state


def test_first_run_records_without_sending(env):
    assert env.run() == 0
    assert env.sent == []


def test_new_entries_are_sent_once_oldest_first(env):
    env.run()
    env.feed = [make_entry("3"), make_entry("2"), make_entry("1")]

    env.run()
    assert env.sent == ["2", "3"]

    env.run()
    assert env.sent == []


def test_failed_entry_is_retried_on_next_run(env):
    env.run()
    env.feed = [make_entry("3"), make_entry("2"), make_entry("1")]
    env.failing = {"2"}

    assert env.run() == 1
    assert env.sent == ["3"]

    env.failing = set()
    assert env.run() == 0
    assert env.sent == ["2"]


def test_main_requires_environment_variables(monkeypatch, capsys):
    monkeypatch.delenv("DISCORD_WEBHOOK_URL", raising=False)
    monkeypatch.delenv("DB_PATH", raising=False)

    assert app.main() == 2
    assert "DISCORD_WEBHOOK_URL, DB_PATH" in capsys.readouterr().err
