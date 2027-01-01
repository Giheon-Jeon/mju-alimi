import pytest
import requests

from mju_alimi import rss

FEED_URL = "https://www.mju.ac.kr/bbs/mjukr/143/rssList.do?row=50"

SAMPLE_FEED_XML = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
<title>Test Feed</title>
<link>https://www.mju.ac.kr/bbs/mjukr/143/rssList.do</link>
<item>
<title>공지 1 (상대 경로 링크)</title>
<link>/bbs/mjukr/143/123456/artclView.do</link>
<guid>123456</guid>
<pubDate>Mon, 01 Jan 2027 00:00:00 +0900</pubDate>
</item>
<item>
<title>공지 2 (절대 경로 링크)</title>
<link>https://www.mju.ac.kr/bbs/mjukr/143/123457/artclView.do</link>
<guid>123457</guid>
<pubDate>Tue, 02 Jan 2027 00:00:00 +0900</pubDate>
</item>
</channel>
</rss>
""".encode("utf-8")


class FakeResponse:
    def __init__(self, content: bytes):
        self.content = content

    def raise_for_status(self):
        pass


def test_fetch_entries_converts_relative_link_to_absolute(monkeypatch):
    def fake_get(url, timeout):
        assert url == FEED_URL
        return FakeResponse(SAMPLE_FEED_XML)

    monkeypatch.setattr(rss.requests, "get", fake_get)

    entries = rss.fetch_entries(FEED_URL)

    assert len(entries) == 2
    assert entries[0]["link"] == "https://www.mju.ac.kr/bbs/mjukr/143/123456/artclView.do"
    assert entries[1]["link"] == "https://www.mju.ac.kr/bbs/mjukr/143/123457/artclView.do"


def test_fetch_entries_parses_title_and_guid(monkeypatch):
    monkeypatch.setattr(rss.requests, "get", lambda url, timeout: FakeResponse(SAMPLE_FEED_XML))

    entries = rss.fetch_entries(FEED_URL)

    assert entries[0]["title"] == "공지 1 (상대 경로 링크)"
    assert entries[0]["guid"] == "123456"
    assert entries[1]["guid"] == "123457"


def test_fetch_entries_raises_on_http_error(monkeypatch):
    class FailingResponse(FakeResponse):
        def raise_for_status(self):
            raise requests.HTTPError("boom")

    def fake_get(url, timeout):
        return FailingResponse(b"")

    monkeypatch.setattr(rss.requests, "get", fake_get)

    with pytest.raises(requests.HTTPError):
        rss.fetch_entries(FEED_URL)


@pytest.mark.parametrize("message", ["No exist data in target board.", "This board unsupportable RSS function."])
def test_fetch_entries_ignores_placeholder_without_link(monkeypatch, message):
    xml = f"""<rss version="2.0"><channel><item>
<title><![CDATA[{message}]]></title>
<link><![CDATA[]]></link>
<pubDate><![CDATA[]]></pubDate>
</item></channel></rss>""".encode("utf-8")
    monkeypatch.setattr(rss.requests, "get", lambda url, timeout: FakeResponse(xml))

    assert rss.fetch_entries(FEED_URL) == []
