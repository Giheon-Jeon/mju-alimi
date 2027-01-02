import os
import re
import signal
import sqlite3
import sys
import threading
import traceback
from datetime import datetime

import requests

from mju_alimi import meals, monitor, rss, store, webhook
from mju_alimi.feeds import FEEDS, Feed


def process_feed(conn: sqlite3.Connection, feed: Feed, webhook_url: str) -> int:
    """피드 하나의 새 글을 전송하고 실패 수를 반환한다."""
    try:
        entries = rss.fetch_entries(feed.url)
    except requests.RequestException as error:
        print(f"[{feed.name}] 수집 실패: {error}", file=sys.stderr)
        return 1
    if not entries:
        # 게시판 주소가 바뀌면 오류 없이 빈 피드가 올 수 있다.
        print(f"[{feed.name}] 수집 실패: 피드에 글이 없습니다.", file=sys.stderr)
        return 1

    if store.is_first_run(conn, feed.key):
        store.mark_all_as_seen(conn, feed.key, entries)
        print(f"[{feed.name}] 첫 실행: {len(entries)}건을 기록만 하고 전송하지 않았습니다.")
        return 0

    new_entries = store.filter_new_entries(conn, entries)
    if feed.exclude_title:
        excluded = [entry for entry in new_entries if re.search(feed.exclude_title, entry["title"])]
        # 나중에 필터를 풀어도 지난 글이 한꺼번에 전송되지 않도록 기록해 둔다.
        store.mark_all_as_seen(conn, feed.key, excluded)
        new_entries = [entry for entry in new_entries if entry not in excluded]

    sent = failed = 0
    for entry in new_entries:
        try:
            webhook.send_entry(webhook_url, entry, feed.name)
        except webhook.WebhookError as error:
            failed += 1
            print(f"[{feed.name}] 전송 실패 ({error}): {entry['title']}", file=sys.stderr)
            continue
        store.mark_as_sent(conn, feed.key, entry)
        sent += 1
    print(f"[{feed.name}] 전송 {sent}건, 실패 {failed}건")
    return failed


def run(webhook_urls: dict[str, str], db_path: str) -> int:
    """모든 피드와 학식을 처리하고 실패 수의 합을 반환한다. 한 피드가 실패해도 나머지는 계속한다."""
    conn = store.init_db(db_path)
    try:
        failed = sum(process_feed(conn, feed, webhook_urls[feed.webhook_env]) for feed in FEEDS)
        return failed + meals.process(conn, webhook_urls[meals.WEBHOOK_ENV], datetime.now(meals.KST))
    finally:
        conn.close()


def run_and_report(webhook_urls: dict[str, str], db_path: str, healthcheck_url: str | None) -> int:
    """한 번 실행하고, 실패가 없을 때만 감시 서비스에 정상 신호를 보낸다."""
    failed = run(webhook_urls, db_path)
    if healthcheck_url and not failed:
        monitor.ping(healthcheck_url)
    return failed


def run_forever(
    webhook_urls: dict[str, str],
    db_path: str,
    healthcheck_url: str | None,
    interval: int,
    stop: threading.Event,
) -> None:
    """stop이 설정될 때까지 interval초마다 실행한다. 예상하지 못한 오류가 나도 다음 주기에 다시 시도한다."""
    while not stop.is_set():
        try:
            run_and_report(webhook_urls, db_path, healthcheck_url)
        except Exception:
            traceback.print_exc()
        stop.wait(interval)


def main() -> int:
    webhook_envs = list(dict.fromkeys([*(feed.webhook_env for feed in FEEDS), meals.WEBHOOK_ENV]))
    missing = [name for name in [*webhook_envs, "DB_PATH"] if not os.environ.get(name)]
    if missing:
        print(f"환경 변수가 필요합니다: {', '.join(missing)}", file=sys.stderr)
        return 2

    interval = os.environ.get("INTERVAL_SECONDS", "0")
    if not interval.isdecimal():
        print("INTERVAL_SECONDS는 0 이상의 정수여야 합니다.", file=sys.stderr)
        return 2

    webhook_urls = {name: os.environ[name] for name in webhook_envs}
    db_path = os.environ["DB_PATH"]
    healthcheck_url = os.environ.get("HEALTHCHECK_URL")
    if int(interval) > 0:
        # docker stop이 보내는 SIGTERM을 받으면 진행 중인 실행을 마치고 종료한다.
        stop = threading.Event()
        signal.signal(signal.SIGTERM, lambda signum, frame: stop.set())
        run_forever(webhook_urls, db_path, healthcheck_url, int(interval), stop)
        return 0

    failed = run_and_report(webhook_urls, db_path, healthcheck_url)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
