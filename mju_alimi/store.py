import sqlite3


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sent_entries (
            guid TEXT PRIMARY KEY,
            link TEXT NOT NULL,
            sent_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )
    conn.commit()
    return conn


def is_first_run(conn: sqlite3.Connection) -> bool:
    row = conn.execute("SELECT COUNT(*) FROM sent_entries").fetchone()
    return row[0] == 0


def filter_new_entries(conn: sqlite3.Connection, entries: list[dict]) -> list[dict]:
    """DB에 없는 새 글만 골라 오래된 순서로 반환한다.

    entries는 RSS가 주는 순서(최신 글이 먼저)로 들어온다고 가정하고 뒤집는다.
    """
    seen_guids = {row[0] for row in conn.execute("SELECT guid FROM sent_entries")}
    new_entries = [entry for entry in entries if entry["guid"] not in seen_guids]
    return list(reversed(new_entries))


def mark_as_sent(conn: sqlite3.Connection, entry: dict) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO sent_entries (guid, link) VALUES (?, ?)",
        (entry["guid"], entry["link"]),
    )
    conn.commit()


def mark_all_as_seen(conn: sqlite3.Connection, entries: list[dict]) -> None:
    """첫 실행 때 전송 없이 모든 글을 기록만 한다."""
    conn.executemany(
        "INSERT OR IGNORE INTO sent_entries (guid, link) VALUES (?, ?)",
        [(entry["guid"], entry["link"]) for entry in entries],
    )
    conn.commit()
