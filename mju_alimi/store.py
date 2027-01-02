import sqlite3


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sent_entries (
            guid TEXT PRIMARY KEY,
            link TEXT NOT NULL,
            sent_at TEXT NOT NULL DEFAULT (datetime('now')),
            feed TEXT NOT NULL DEFAULT 'academic'
        )
        """
    )
    columns = {row[1] for row in conn.execute("PRAGMA table_info(sent_entries)")}
    if "feed" not in columns:
        # 멀티 피드 이전의 DB에는 학사공지 기록만 있다.
        conn.execute("ALTER TABLE sent_entries ADD COLUMN feed TEXT NOT NULL DEFAULT 'academic'")
    conn.commit()
    return conn


def is_first_run(conn: sqlite3.Connection, feed: str) -> bool:
    row = conn.execute("SELECT COUNT(*) FROM sent_entries WHERE feed = ?", (feed,)).fetchone()
    return row[0] == 0


def filter_new_entries(conn: sqlite3.Connection, entries: list[dict]) -> list[dict]:
    """DB에 없는 새 글만 골라 오래된 순서로 반환한다.

    entries는 RSS가 주는 순서(최신 글이 먼저)로 들어온다고 가정하고 뒤집는다.
    """
    seen_guids = {row[0] for row in conn.execute("SELECT guid FROM sent_entries")}
    new_entries = [entry for entry in entries if entry["guid"] not in seen_guids]
    return list(reversed(new_entries))


def is_sent(conn: sqlite3.Connection, guid: str) -> bool:
    return conn.execute("SELECT 1 FROM sent_entries WHERE guid = ?", (guid,)).fetchone() is not None


def mark_as_sent(conn: sqlite3.Connection, feed: str, entry: dict) -> None:
    mark_all_as_seen(conn, feed, [entry])


def mark_all_as_seen(conn: sqlite3.Connection, feed: str, entries: list[dict]) -> None:
    """전송 없이 모든 글을 기록만 한다. 피드의 첫 실행 때 쓴다."""
    conn.executemany(
        "INSERT OR IGNORE INTO sent_entries (guid, link, feed) VALUES (?, ?, ?)",
        [(entry["guid"], entry["link"], feed) for entry in entries],
    )
    conn.commit()
