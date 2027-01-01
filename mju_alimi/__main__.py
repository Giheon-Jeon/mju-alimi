import os
import sys

from mju_alimi import rss, store, webhook

FEED_URL = "https://www.mju.ac.kr/bbs/mjukr/143/rssList.do?row=50"


def run(webhook_url: str, db_path: str) -> int:
    """새 글을 전송하고 실패한 글의 수를 반환한다."""
    entries = rss.fetch_entries(FEED_URL)
    conn = store.init_db(db_path)
    try:
        if store.is_first_run(conn):
            store.mark_all_as_seen(conn, entries)
            print(f"첫 실행: {len(entries)}건을 기록만 하고 전송하지 않았습니다.")
            return 0

        sent = failed = 0
        for entry in store.filter_new_entries(conn, entries):
            try:
                webhook.send_entry(webhook_url, entry)
            except webhook.WebhookError as error:
                failed += 1
                print(f"전송 실패 ({error}): {entry['title']}", file=sys.stderr)
                continue
            store.mark_as_sent(conn, entry)
            sent += 1
        print(f"전송 {sent}건, 실패 {failed}건")
        return failed
    finally:
        conn.close()


def main() -> int:
    missing = [name for name in ("DISCORD_WEBHOOK_URL", "DB_PATH") if not os.environ.get(name)]
    if missing:
        print(f"환경 변수가 필요합니다: {', '.join(missing)}", file=sys.stderr)
        return 2
    failed = run(os.environ["DISCORD_WEBHOOK_URL"], os.environ["DB_PATH"])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
