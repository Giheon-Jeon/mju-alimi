from datetime import date, datetime

import pytest
import requests

from mju_alimi import meals, store

MONDAY = date(2027, 1, 4)

PAGE = """
<dl><dt>운영시간</dt><dd>평일(Weekdays) 조식 8:30~9:30, 중식 10:00~15:00(주말/공휴일 미운영, Closed)</dd></dl>
<table><thead><tr><th>요일</th></tr></thead><tbody>
<tr><th rowspan="3">01.04 <br> ( 월 )</th>
  <td rowspan="1">조식</td><td>-</td><td>돼지김치짜글이<br/><br/>&계란후라이<br/>배추김치*쌀밥\t<br/></td><td> - </td></tr>
<tr><td rowspan="2">점심</td><td>-</td><td><특선 메뉴><br/>[참치마요, <br/>볶음김치]</td><td>-</td></tr>
<tr><td>샐러드</td><td>닭가슴살</td><td>-</td></tr>
<tr><th rowspan="1">01.05 (화)</th><td>중식</td><td colspan="3">등록된 식단내용이(가) 없습니다.</td></tr>
<tr><th rowspan="1">01.06 (수)</th><td>중식</td><td>-</td><td>신정</td><td>-</td></tr>
</tbody></table>
"""


def test_parse_menu_reads_only_the_given_day():
    menu = meals.parse_menu(PAGE, MONDAY)

    assert menu.hours == "조식 8:30~9:30, 중식 10:00~15:00"
    assert menu.meals == [
        ("조식", ["돼지김치짜글이 &계란후라이", "배추김치*쌀밥"]),
        ("중식", ["<특선 메뉴>", "[참치마요", "볶음김치]"]),
        ("중식", ["샐러드", "닭가슴살"]),
    ]


def test_empty_day_and_holiday_have_no_food():
    empty = meals.parse_menu(PAGE, date(2027, 1, 5))
    holiday = meals.parse_menu(PAGE, date(2027, 1, 6))

    assert empty.meals == []
    assert holiday.meals == [("중식", ["신정"])]
    assert not meals.has_food(empty) and not meals.has_food(holiday)


def test_parse_menu_fails_when_table_is_missing():
    with pytest.raises(ValueError):
        meals.parse_menu("<html></html>", MONDAY)


def test_payload_groups_by_campus_and_escapes_markdown():
    menus = {cafeteria: meals.Menu("", []) for cafeteria in meals.CAFETERIAS}
    menus[meals.CAFETERIAS[0]] = meals.Menu("", [("중식", ["*NEW*", "가" * 2000])])

    payload = meals.build_payload(MONDAY, menus)

    assert "1월 4일 (월)" in payload["content"]
    assert [(e["title"], len(e["fields"])) for e in payload["embeds"]] == [("자연캠퍼스", 4), ("인문캠퍼스", 1)]
    value = payload["embeds"][0]["fields"][0]["value"]
    assert r"\*NEW\*" in value
    assert len(value) <= 1024
    assert payload["embeds"][1]["fields"][0]["value"] == "등록된 메뉴 없음"
    assert payload["allowed_mentions"] == {"parse": []}


class Env:
    def __init__(self, conn):
        self.conn = conn
        self.menu = meals.Menu("", [("중식", ["덮밥", "김치"])])
        self.broken = set()
        self.sent = []

    def fetch_menu(self, cafeteria, day):
        if cafeteria in self.broken:
            raise requests.ConnectionError("down")
        return self.menu

    def run(self, hour, minute, day=4):
        return meals.process(self.conn, "hook", datetime(2027, 1, day, hour, minute, tzinfo=meals.KST))


@pytest.fixture
def env(monkeypatch, tmp_path):
    state = Env(store.init_db(str(tmp_path / "test.db")))
    monkeypatch.setattr(meals, "fetch_menu", state.fetch_menu)
    monkeypatch.setattr(meals.webhook, "send", lambda url, payload: state.sent.append(payload))
    yield state
    state.conn.close()


def test_menu_is_sent_once_per_weekday_morning(env):
    for hour, minute in [(7, 29), (7, 30), (7, 40), (9, 59)]:
        assert env.run(hour, minute) == 0
    assert len(env.sent) == 1

    env.run(7, 30, day=5)
    assert len(env.sent) == 2


@pytest.mark.parametrize(("hour", "day"), [(10, 4), (8, 2), (8, 3)])
def test_menu_is_not_sent_late_or_on_weekend(env, hour, day):
    assert env.run(hour, 0, day=day) == 0
    assert env.sent == []


def test_menu_is_not_sent_when_nothing_is_registered(env):
    env.menu = meals.Menu("", [("중식", ["신정"])])
    assert env.run(7, 30) == 0
    assert env.sent == []


def test_broken_cafeteria_delays_menu_until_retry_deadline(env):
    env.broken = {meals.CAFETERIAS[0]}

    assert env.run(7, 30) == 1
    assert env.sent == []

    assert env.run(8, 0) == 1
    assert "불러오지 못했습니다" in env.sent[0]["embeds"][0]["fields"][0]["value"]


def test_failed_send_is_retried(env, monkeypatch):
    def fail(url, payload):
        raise meals.webhook.WebhookError("HTTP 500")

    with monkeypatch.context() as patch:
        patch.setattr(meals.webhook, "send", fail)
        assert env.run(7, 30) == 1

    assert env.run(7, 40) == 0
    assert len(env.sent) == 1
