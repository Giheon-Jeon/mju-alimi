import sys

import requests


def ping(url: str, timeout: int = 10) -> None:
    """외부 감시 서비스에 정상 신호를 보낸다. 실패해도 공지 전송에는 영향을 주지 않는다."""
    try:
        requests.get(url, timeout=timeout).raise_for_status()
    except requests.RequestException as error:
        # 예외 메시지에는 URL이 들어 있어 종류만 남긴다.
        print(f"상태 신호 전송 실패 ({type(error).__name__})", file=sys.stderr)
