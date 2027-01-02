import re
import sqlite3
import sys
from datetime import date, datetime, time, timedelta, timezone
from html.parser import HTMLParser
from typing import NamedTuple

import requests

from mju_alimi import store, webhook

KST = timezone(timedelta(hours=9))
WEBHOOK_ENV = "DISCORD_WEBHOOK_URL_MEAL"
FEED_KEY = "meal"

SEND_FROM = time(7, 30)
RETRY_UNTIL = time(8, 0)  # 이때까지는 못 읽은 식당이 있으면 보내지 않고 다시 시도한다.
SEND_UNTIL = time(10, 0)  # 늦게 켜졌을 때 지난 아침 메뉴를 보내지 않는다.

MEAL_NAMES = {"점심": "중식", "저녁": "석식"}
FIELD_LIMIT = 1024


class Cafeteria(NamedTuple):
    campus: str
    name: str
    url: str


class Menu(NamedTuple):
    hours: str
    meals: list[tuple[str, list[str]]]  # (끼니, 메뉴 목록)


CAFETERIAS = [
    Cafeteria("자연캠퍼스", "명진당", "https://www.mju.ac.kr/mjukr/485/subview.do"),
    Cafeteria("자연캠퍼스", "학생회관", "https://www.mju.ac.kr/mjukr/486/subview.do"),
    Cafeteria("자연캠퍼스", "생활관식당", "https://www.mju.ac.kr/mjukr/487/subview.do"),
    Cafeteria("자연캠퍼스", "교직원식당", "https://www.mju.ac.kr/mjukr/488/subview.do"),
    Cafeteria("인문캠퍼스", "학생회관", "https://www.mju.ac.kr/mjukr/8595/subview.do"),
]


class _TableParser(HTMLParser):
    """식단표의 tbody를 행 단위로 읽는다. 행은 (태그, 글자) 목록이고 br은 줄바꿈으로 바꾼다."""

    def __init__(self):
        super().__init__()
        self.rows = []
        self._in_body = False
        self._in_cell = False

    def handle_starttag(self, tag, attrs):
        if tag == "tbody":
            self._in_body = True
        elif self._in_body and tag == "tr":
            self.rows.append([])
        elif self._in_body and tag in ("th", "td") and self.rows:
            self.rows[-1].append((tag, ""))
            self._in_cell = True
        elif self._in_cell and tag == "br":
            self.handle_data("\n")

    def handle_endtag(self, tag):
        if tag in ("th", "td"):
            self._in_cell = False
        elif tag == "tbody":
            self._in_body = False

    def handle_data(self, data):
        if self._in_cell:
            tag, text = self.rows[-1][-1]
            self.rows[-1][-1] = (tag, text + data)


def _split_items(text: str) -> list[str]:
    items = []
    for line in text.split("\n"):
        line = " ".join(line.split()).rstrip(",")
        if not line or line == "-":
            continue
        # "&계란후라이", "(일본식 덮밥)"처럼 윗줄에 이어지는 내용은 합친다.
        if items and line[0] in "&(":
            items[-1] += f" {line}"
        else:
            items.append(line)
    return items


def _parse_hours(html: str) -> str:
    match = re.search(r"<dt>\s*운영시간\s*</dt>\s*<dd>(.*?)</dd>", html, re.S)
    text = re.sub(r"\((?:Weekdays|주말)[^)]*\)|\[평일[^\]]*\]|^\s*평일", "", match[1] if match else "")
    return " ".join(text.split())


def parse_menu(html: str, day: date) -> Menu:
    """식단 페이지에서 하루치 메뉴를 읽는다. 식단표가 없으면 ValueError를 낸다."""
    parser = _TableParser()
    parser.feed(html)

    meals = []
    found_date = False
    current = name = None
    for row in parser.rows:
        for tag, text in row:
            if tag == "th" and (match := re.search(r"(\d{1,2})\.(\d{1,2})", text)):
                current = (int(match[1]), int(match[2]))
                found_date = True
        cells = [text for tag, text in row if tag == "td"]
        # 칸은 끼니, 제목, 내용, 기타 순서다. 한 끼니에 메뉴가 여럿이면 다음 행에는 끼니 칸이 없고,
        # 메뉴가 없으면 안내 문구가 나머지 칸을 합쳐 차지한다.
        if len(cells) == 4:
            name = cells.pop(0).strip()
        if len(cells) != 3 or current != (day.month, day.day):
            continue
        items = _split_items(f"{cells[0]}\n{cells[1]}")
        if items:
            meals.append((MEAL_NAMES.get(name, name), items))
    if not found_date:
        raise ValueError("식단표를 찾을 수 없습니다.")
    return Menu(_parse_hours(html), meals)


def fetch_menu(cafeteria: Cafeteria, day: date, timeout: int = 10) -> Menu:
    response = requests.get(cafeteria.url, timeout=timeout)
    response.raise_for_status()
    return parse_menu(response.content.decode("utf-8", "replace"), day)


def has_food(menu: Menu) -> bool:
    """공휴일에는 "신정"처럼 이름 하나만 적혀 있어, 두 가지 이상 적힌 끼니가 있어야 메뉴로 본다."""
    return any(len(items) > 1 for _, items in menu.meals)


def _escape(text: str) -> str:
    return re.sub(r"([\\*_~`|<>\[\]])", r"\\\1", text)


def _format_menu(cafeteria: Cafeteria, menu: Menu | None) -> str:
    link = f"[식단표]({cafeteria.url})"
    if menu is None:
        return f"메뉴를 불러오지 못했습니다. {link}"
    if not menu.meals:
        return "등록된 메뉴 없음"
    lines = [f"**{name}** {_escape(', '.join(items))}" for name, items in menu.meals]
    footer = f"{_escape(menu.hours)} · {link}" if menu.hours else link
    return "\n".join(lines)[: FIELD_LIMIT - len(footer) - 1] + f"\n{footer}"


def build_payload(day: date, menus: dict[Cafeteria, Menu | None]) -> dict:
    embeds = {}
    for cafeteria, menu in menus.items():
        embed = embeds.setdefault(cafeteria.campus, {"title": cafeteria.campus, "fields": []})
        embed["fields"].append({"name": cafeteria.name, "value": _format_menu(cafeteria, menu)})
    weekday = "월화수목금토일"[day.weekday()]
    return {
        "content": f"## 🍚 {day.month}월 {day.day}일 ({weekday}) 오늘의 학식",
        "embeds": list(embeds.values()),
        "allowed_mentions": {"parse": []},
    }


def process(conn: sqlite3.Connection, webhook_url: str, now: datetime) -> int:
    """평일 아침에 그날 메뉴를 한 번 전송하고 실패 수를 반환한다. now는 한국 시간이다."""
    day = now.date()
    guid = f"{FEED_KEY}:{day}"
    if day.weekday() >= 5 or not SEND_FROM <= now.time() < SEND_UNTIL or store.is_sent(conn, guid):
        return 0

    menus = {}
    failed = 0
    for cafeteria in CAFETERIAS:
        try:
            menus[cafeteria] = fetch_menu(cafeteria, day)
        except (requests.RequestException, ValueError) as error:
            failed += 1
            menus[cafeteria] = None
            print(f"[학식] {cafeteria.campus} {cafeteria.name} 수집 실패: {error}", file=sys.stderr)
    if failed and now.time() < RETRY_UNTIL:
        return failed
    if not any(menu and has_food(menu) for menu in menus.values()):
        print("[학식] 오늘 등록된 메뉴가 없어 전송하지 않았습니다.")
        return failed

    try:
        webhook.send(webhook_url, build_payload(day, menus))
    except webhook.WebhookError as error:
        print(f"[학식] 전송 실패 ({error})", file=sys.stderr)
        return failed + 1
    store.mark_as_sent(conn, FEED_KEY, {"guid": guid, "link": ""})
    print("[학식] 오늘의 메뉴를 전송했습니다.")
    return failed
