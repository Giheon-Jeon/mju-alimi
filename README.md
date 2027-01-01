# mju-alimi

[![CI](https://github.com/Giheon-Jeon/mju-alimi/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Giheon-Jeon/mju-alimi/actions/workflows/ci.yml)

명지대학교 학사·생활관 공지 RSS를 구독해 새 글을 디스코드 웹훅으로 전송하는 개인 프로젝트입니다.

> 이 프로젝트는 명지대학교의 공식 서비스가 아니며, 학교와 무관한 개인이 만든 비공식 알림 도구입니다.

## 개요

- 명지대학교 공지사항 RSS를 주기적으로 수집합니다.
- 이전에 보낸 적 없는 새 글만 오래된 순서로 디스코드 채널에 전송합니다.
- 전송에 성공한 글만 기록하며, 실패한 글은 다음 실행에서 다시 시도합니다.

## 구독하는 피드

| 피드 | 게시판 | 웹훅 환경 변수 |
| --- | --- | --- |
| 학사공지 | [mjukr/143](https://www.mju.ac.kr/mjukr/257/subview.do) | `DISCORD_WEBHOOK_URL` |
| 학사안내문 | [mjukr/1725](https://www.mju.ac.kr/mjukr/12029/subview.do) | `DISCORD_WEBHOOK_URL` |
| 생활관 공지 | [dorm/929](https://dorm.mju.ac.kr/dorm/6729/subview.do) | `DISCORD_WEBHOOK_URL_DORM` |

피드는 `mju_alimi/feeds.py`에서 추가합니다. 새로 추가한 피드도 첫 실행에서는 기록만 하고 전송하지 않습니다.

생활관 공지는 인문캠퍼스 전용(`[인문]`) 글을 빼고 보냅니다. `[자연]`, `[공통]`과 말머리가 없는 글은 보냅니다.

## 환경 변수

| 변수 | 설명 |
| --- | --- |
| `DISCORD_WEBHOOK_URL` | 학사 채널의 디스코드 웹훅 URL |
| `DISCORD_WEBHOOK_URL_DORM` | 기숙사 채널의 디스코드 웹훅 URL |
| `HEALTHCHECK_URL` | (선택) 정상 신호를 보낼 [Healthchecks.io](https://healthchecks.io) ping URL |
| `DB_PATH` | 전송 기록을 저장할 SQLite DB 경로 (Docker 이미지 기본값: `/data/mju-alimi.db`) |
| `INTERVAL_SECONDS` | 실행 간격(초). 없거나 `0`이면 한 번만 실행하고 종료 (Compose 설정값: `600`) |

## 모니터링

`HEALTHCHECK_URL`을 설정하면 모든 피드를 실패 없이 처리할 때마다 정상 신호를 보냅니다. 서버나 봇이 멈추거나 수집·전송이 계속 실패하면 신호가 끊기고, Healthchecks.io가 이를 감지해 알립니다.

## Docker로 실행

`.env.example`을 `.env`로 복사해 웹훅 URL을 채운 뒤 실행합니다. 10분마다 새 글을 확인하며, Docker가 다시 시작되면 자동으로 함께 시작합니다.

```powershell
Copy-Item .env.example .env
notepad .env
docker compose up -d --build
```

| 명령 | 설명 |
| --- | --- |
| `docker compose logs -f -t` | 로그 보기 |
| `docker compose down` | 중지 (전송 기록은 유지) |

전송 기록은 `mju-alimi-data` 볼륨에 남습니다. 볼륨을 지우면 다음 실행이 첫 실행으로 처리되어 그때 피드에 있는 글은 전송되지 않습니다.

## 자동 배포

main에 푸시하면 GitHub Actions가 검사를 모두 통과한 코드로 이미지를 만들어 `ghcr.io/giheon-jeon/mju-alimi`에 올립니다. 서버는 systemd 타이머로 5분마다 새 이미지를 확인해 적용합니다. 서버가 가져가는 방식이라 배포용 포트를 열거나 SSH 키를 GitHub에 맡기지 않습니다.

서버에서 한 번만 설치합니다. 저장소는 `/home/ubuntu/mju-alimi`에 있어야 합니다.

```bash
sudo cp deploy/mju-alimi-update.* /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now mju-alimi-update.timer
```

- `compose.yaml`이 바뀌면 서버에서 `git pull`을 해야 적용됩니다.
- 이전 버전으로 되돌리려면 서버의 `.env`에 `IMAGE_TAG=<커밋 해시 전체>`를 추가합니다. 지우면 다시 최신 버전을 따라갑니다.
- 봇을 멈춰 두려면 타이머부터 꺼야 합니다: `sudo systemctl stop mju-alimi-update.timer`
