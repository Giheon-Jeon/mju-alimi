from typing import NamedTuple


class Feed(NamedTuple):
    key: str  # DB에서 피드를 구분하는 값. 바꾸면 첫 실행으로 처리된다.
    name: str
    url: str
    webhook_env: str
    exclude_title: str | None = None  # 이 정규식에 맞는 제목의 글은 전송하지 않는다.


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
        key="scholarship",
        name="장학공지",
        url="https://www.mju.ac.kr/bbs/mjukr/145/rssList.do?row=50",
        webhook_env="DISCORD_WEBHOOK_URL_SCHOLARSHIP",
    ),
    Feed(
        key="general",
        name="일반공지",
        url="https://www.mju.ac.kr/bbs/mjukr/141/rssList.do?row=50",
        webhook_env="DISCORD_WEBHOOK_URL_GENERAL",
    ),
    Feed(
        key="activity",
        name="학생활동공지",
        url="https://www.mju.ac.kr/bbs/mjukr/853/rssList.do?row=50",
        webhook_env="DISCORD_WEBHOOK_URL_ACTIVITY",
    ),
    Feed(
        key="dorm",
        name="생활관 공지",
        url="https://dorm.mju.ac.kr/bbs/dorm/929/rssList.do?row=50",
        webhook_env="DISCORD_WEBHOOK_URL_DORM",
        # 인문캠퍼스 전용 글만 뺀다. [공통], [인문/자연]과 말머리가 없는 글은 받는다.
        # 실제 제목에 "[인문 ]"이나 맨 앞 BOM 문자가 섞여 있어 함께 처리한다.
        exclude_title=r"^[\s\ufeff]*\[\s*인문\s*\]",
    ),
]
