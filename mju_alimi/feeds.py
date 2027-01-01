from typing import NamedTuple


class Feed(NamedTuple):
    key: str  # DB에서 피드를 구분하는 값. 바꾸면 첫 실행으로 처리된다.
    name: str
    url: str
    webhook_env: str


FEEDS = [
    Feed(
        key="academic",
        name="학사공지",
        url="https://www.mju.ac.kr/bbs/mjukr/143/rssList.do?row=50",
        webhook_env="DISCORD_WEBHOOK_URL",
    ),
    Feed(
        key="academic-guide",
        name="학사안내문",
        url="https://www.mju.ac.kr/bbs/mjukr/1725/rssList.do?row=50",
        webhook_env="DISCORD_WEBHOOK_URL",
    ),
    Feed(
        key="dorm",
        name="생활관 공지",
        url="https://dorm.mju.ac.kr/bbs/dorm/929/rssList.do?row=50",
        webhook_env="DISCORD_WEBHOOK_URL_DORM",
    ),
]
