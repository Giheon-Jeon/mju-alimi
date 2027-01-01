import os
import sqlite3
import sys

import requests

from mju_alimi import rss, store, webhook
from mju_alimi.feeds import FEEDS, Feed


def process_feed(conn: sqlite3.Connection, feed: Feed, webhook_url: str) -> int:
    """피드 하나의 새 글을 전송하고 실패 수를 반환한다."""
    try:
        entries = rss.fetch_entries(feed.url)
    except requests.RequestException as error:
        print(f"[{feed.name}] 수집 실패: {error}", file=sys.stderr)
        return 1

    if store.is_first_run(conn, feed.key):
        store.mark_all_as_seen(conn, feed.key, entries)
        print(f"[{feed.name}] 첫 실행: {len(entries)}건을 기록만 하고 전송하지 않았습니다.")
        return 0

    sent = failed = 0
    for entry in store.filter_new_entries(conn, entries):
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
    """모든 피드를 처리하고 실패 수의 합을 반환한다. 한 피드가 실패해도 나머지는 계속한다."""
    conn = store.init_db(db_path)
    try:
        return sum(process_feed(conn, feed, webhook_urls[feed.webhook_env]) for feed in FEEDS)
    finally:
        conn.close()


def main() -> int:
    webhook_envs = list(dict.fromkeys(feed.webhook_env for feed in FEEDS))
    missing = [name for name in [*webhook_envs, "DB_PATH"] if not os.environ.get(name)]
    if missing:
        print(f"환경 변수가 필요합니다: {', '.join(missing)}", file=sys.stderr)
        return 2
    failed = run({name: os.environ[name] for name in webhook_envs}, os.environ["DB_PATH"])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
