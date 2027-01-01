# mju-alimi

명지대학교 공지사항 RSS를 구독해 새 글을 디스코드 웹훅으로 전송하는 개인 프로젝트입니다.

> 이 프로젝트는 명지대학교의 공식 서비스가 아니며, 학교와 무관한 개인이 만든 비공식 알림 도구입니다.

## 개요

- 명지대학교 공지사항 RSS를 주기적으로 수집합니다.
- 이전에 보낸 적 없는 새 글만 오래된 순서로 디스코드 채널에 전송합니다.
- 전송에 성공한 글만 기록하며, 실패한 글은 다음 실행에서 다시 시도합니다.

## 환경 변수

| 변수 | 설명 |
| --- | --- |
| `DISCORD_WEBHOOK_URL` | 알림을 보낼 디스코드 웹훅 URL |
| `DB_PATH` | 전송 기록을 저장할 SQLite DB 경로 (Docker 이미지 기본값: `/data/mju-alimi.db`) |

## Docker로 실행

한 번 실행할 때마다 새 글을 확인하고 종료합니다. 전송 기록은 `mju-alimi-data` 볼륨에 남습니다.

```powershell
docker build -t mju-alimi .
docker run --rm -e DISCORD_WEBHOOK_URL -v mju-alimi-data:/data mju-alimi
```

`-e DISCORD_WEBHOOK_URL`은 현재 셸에 설정된 환경 변수 값을 컨테이너에 전달합니다. 볼륨을 지우면 다음 실행이 첫 실행으로 처리되어 그때 피드에 있는 글은 전송되지 않습니다.
