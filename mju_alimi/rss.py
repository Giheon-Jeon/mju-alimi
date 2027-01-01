from urllib.parse import urljoin

import feedparser
import requests


def fetch_entries(feed_url: str, timeout: int = 10) -> list[dict]:
    """RSS 피드를 가져와 항목 목록을 반환한다. 링크는 절대 경로로 변환한다."""
    response = requests.get(feed_url, timeout=timeout)
    response.raise_for_status()
    parsed = feedparser.parse(response.content)

    entries = []
    for entry in parsed.entries:
        if not entry.get("link"):
            # 글이 없거나 RSS를 지원하지 않는 게시판은 링크 없는 안내 문구를 항목으로 보낸다.
            continue
        link = urljoin(feed_url, entry["link"])
        entries.append(
            {
                "guid": entry.get("id") or entry.get("guid") or link,
                "title": entry.get("title", ""),
                "link": link,
                "published": entry.get("published", ""),
            }
        )
    return entries
