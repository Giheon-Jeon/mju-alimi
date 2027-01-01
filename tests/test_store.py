import sqlite3

from mju_alimi import store

ENTRIES = [
    {"guid": "3", "title": "공지 3 (최신)", "link": "https://example.com/3"},
    {"guid": "2", "title": "공지 2", "link": "https://example.com/2"},
    {"guid": "1", "title": "공지 1 (가장 오래됨)", "link": "https://example.com/1"},
]


def make_conn(tmp_path):
    db_path = tmp_path / "test.db"
    return store.init_db(str(db_path))


def test_is_first_run_true_on_empty_db(tmp_path):
    conn = make_conn(tmp_path)
    assert store.is_first_run(conn, "academic") is True


def test_is_first_run_false_after_marking(tmp_path):
    conn = make_conn(tmp_path)
    store.mark_as_sent(conn, "academic", ENTRIES[0])
    assert store.is_first_run(conn, "academic") is False


def test_filter_new_entries_excludes_seen_and_returns_oldest_first(tmp_path):
    conn = make_conn(tmp_path)
    store.mark_as_sent(conn, "academic", ENTRIES[0])  # guid "3" 이미 본 것으로 처리

    new_entries = store.filter_new_entries(conn, ENTRIES)

    assert [e["guid"] for e in new_entries] == ["1", "2"]


def test_mark_all_as_seen_leaves_no_new_entries(tmp_path):
    conn = make_conn(tmp_path)
    store.mark_all_as_seen(conn, "academic", ENTRIES)

    new_entries = store.filter_new_entries(conn, ENTRIES)

    assert new_entries == []
    assert store.is_first_run(conn, "academic") is False


def test_mark_as_sent_is_idempotent(tmp_path):
    conn = make_conn(tmp_path)
    store.mark_as_sent(conn, "academic", ENTRIES[0])
    store.mark_as_sent(conn, "academic", ENTRIES[0])

    count = conn.execute("SELECT COUNT(*) FROM sent_entries").fetchone()[0]
    assert count == 1


def test_first_run_is_tracked_per_feed(tmp_path):
    conn = make_conn(tmp_path)
    store.mark_all_as_seen(conn, "academic", ENTRIES)

    assert store.is_first_run(conn, "academic") is False
    assert store.is_first_run(conn, "dorm") is True


def test_init_db_migrates_single_feed_db(tmp_path):
    db_path = str(tmp_path / "old.db")
    old = sqlite3.connect(db_path)
    old.execute("CREATE TABLE sent_entries (guid TEXT PRIMARY KEY, link TEXT NOT NULL, sent_at TEXT)")
    old.execute("INSERT INTO sent_entries (guid, link) VALUES ('3', 'https://example.com/3')")
    old.commit()
    old.close()

    conn = store.init_db(db_path)

    assert store.is_first_run(conn, "academic") is False
    assert store.is_first_run(conn, "dorm") is True
    assert [e["guid"] for e in store.filter_new_entries(conn, ENTRIES)] == ["1", "2"]
