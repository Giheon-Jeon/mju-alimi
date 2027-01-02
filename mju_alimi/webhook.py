import time

import requests

EMBED_TITLE_LIMIT = 256
MAX_ATTEMPTS = 3


class WebhookError(Exception):
    """웹훅 전송 실패. 로그에 남을 수 있으므로 메시지에 웹훅 URL을 넣지 않는다."""


def build_payload(entry: dict, feed_name: str) -> dict:
    embed = {
        "author": {"name": feed_name},
        "title": entry["title"][:EMBED_TITLE_LIMIT] or "(제목 없음)",
        "url": entry["link"],
    }
    if entry.get("published"):
        embed["footer"] = {"text": entry["published"]}
    return {"embeds": [embed], "allowed_mentions": {"parse": []}}


def send_entry(webhook_url: str, entry: dict, feed_name: str) -> None:
    send(webhook_url, build_payload(entry, feed_name))


def send(webhook_url: str, payload: dict, timeout: int = 10) -> None:
    """메시지 하나를 전송한다. 429 응답이면 안내된 시간만큼 기다렸다가 다시 시도한다."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.post(webhook_url, json=payload, timeout=timeout)
        except requests.RequestException as error:
            # requests 예외 메시지에는 URL이 들어 있어 종류만 남긴다.
            raise WebhookError(type(error).__name__) from None

        if response.ok:
            return
        if response.status_code != 429 or attempt == MAX_ATTEMPTS:
            raise WebhookError(f"HTTP {response.status_code}")
        time.sleep(float(response.headers.get("Retry-After", 1)))
