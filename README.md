<img src="docs/images/banner.svg" alt="mju-alimi: 학교 공지를 놓치지 않도록, 새 글만 디스코드로" width="100%">

<p align="center">
  <a href="https://discord.gg/pUm9E6mmsc"><img src="https://img.shields.io/badge/%EB%94%94%EC%8A%A4%EC%BD%94%EB%93%9C%EC%97%90%EC%84%9C%20%EA%B3%B5%EC%A7%80%20%EB%B0%9B%EA%B8%B0-5865F2?style=for-the-badge&logo=discord&logoColor=white" alt="디스코드에서 공지 받기" height="40"></a>
  <br>
  <sub>버튼을 눌러 서버에 참여하면 새 공지를 바로 받아볼 수 있습니다.</sub>
</p>

<p align="center">
  <a href="https://github.com/Giheon-Jeon/mju-alimi/actions/workflows/ci.yml"><img src="https://github.com/Giheon-Jeon/mju-alimi/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white" alt="Docker Compose">
  <img src="https://img.shields.io/badge/Ubuntu-24.04-E95420?logo=ubuntu&logoColor=white" alt="Ubuntu 24.04">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-4c566a" alt="MIT License"></a>
</p>

<p align="center">
  <a href="#디스코드-서버">디스코드 서버</a> ·
  <a href="#구성">구성</a> ·
  <a href="#동작-방식">동작 방식</a> ·
  <a href="#설계-결정">설계 결정</a> ·
  <a href="#문제와-해결">문제와 해결</a> ·
  <a href="#보안">보안</a> ·
  <a href="#실행-방법">실행 방법</a>
</p>

명지대학교 공지 게시판 여섯 곳을 10분마다 확인해 새 글만 디스코드 채널로 보내고, 평일 아침 7시 30분쯤 학식 메뉴를 올립니다.
직접 쓰려고 만들었고, 클라우드 VM에서 상시 운영하면서 배포와 모니터링까지 자동화했습니다.

> [!NOTE]
> 명지대학교의 공식 서비스가 아닌, 개인이 만든 비공식 도구입니다.

| 게시판 | 디스코드 채널 | 비고 |
| --- | --- | --- |
| [학사공지](https://www.mju.ac.kr/mjukr/257/subview.do) | `#공지-학사` | |
| [학사안내문](https://www.mju.ac.kr/mjukr/12029/subview.do) | `#공지-학사` | |
| [장학공지](https://www.mju.ac.kr/mjukr/259/subview.do) | `#공지-장학` | |
| [일반공지](https://www.mju.ac.kr/mjukr/255/subview.do) | `#공지-일반` | |
| [학생활동공지](https://www.mju.ac.kr/mjukr/5364/subview.do) | `#공지-학생활동` | |
| [생활관 공지](https://dorm.mju.ac.kr/dorm/6729/subview.do) | `#공지-기숙사` | 인문캠퍼스 전용 글 제외 |
| 학식 식단표 (자연 4곳, 인문 1곳) | `#오늘의-학식` | 메뉴가 없는 날은 보내지 않음 |

## 디스코드 서버

| 카테고리 | 채널 | 용도 | 멤버 권한 |
| --- | --- | --- | :---: |
| 📌 **안내** | `채널-규칙` | 서버 이용 규칙 | 읽기 |
| | `채널-소개` | 채널별 안내 | 읽기 |
| | `유용한-링크` | 자주 쓰는 학교 사이트 모음 | 읽기 |
| 📢 **공지** | `공지-학사` | 학사공지, 학사안내문 자동 알림 | 읽기 |
| | `공지-장학` | 장학공지 자동 알림 | 읽기 |
| | `공지-일반` | 일반공지 자동 알림 (진로, 모집 등) | 읽기 |
| | `공지-학생활동` | 학생활동공지 자동 알림 (공모전, 모집 등) | 읽기 |
| | `공지-기숙사` | 생활관 공지 자동 알림 | 읽기 |
| | `오늘의-학식` | 평일 아침 식당 5곳의 메뉴 | 읽기 |
| 💬 **대화** | `자유채팅방` | 자유로운 대화 | 쓰기 |
| | `정보-공유` | 공모전, 대외활동, 자료 공유 | 쓰기 |
| | `수업-질문` | 수업, 수강신청 질문 (포럼) | 쓰기 |
| | `기숙사-질문` | 생활관 질문 (포럼) | 쓰기 |
| | `건의-오류제보` | 알림 오류, 추가할 공지 제안 (포럼) | 쓰기 |
| | `자유대화방` | 음성 대화 | 음성 |
| 🔧 **관리** | `봇-상태` | 봇 장애, 복구 알림 | 비공개 |

처음 들어오면 학번(입학 연도)과 단과대를 골라 역할을 받고, 생활관 공지를 받을지 선택합니다.

## 구성

<img src="docs/images/architecture.svg" alt="시스템 구성도. VM의 봇이 RSS를 수집해 디스코드로 보내고, Healthchecks.io가 봇을 감시하며, GitHub Actions가 만든 이미지를 VM이 받아 간다." width="100%">

| 영역 | 사용 기술 |
| --- | --- |
| 애플리케이션 | Python, requests, feedparser, SQLite |
| 컨테이너 | Docker, Docker Compose |
| CI/CD | GitHub Actions, GHCR, systemd timer |
| 보안 검사 | Gitleaks, Trivy |
| 인프라 | Oracle Cloud (Ubuntu 24.04, 1 GB RAM) |
| 모니터링 | Healthchecks.io |

## 동작 방식

```mermaid
flowchart LR
    A[RSS 수집] --> B{글이 있나?}
    B -- 없음 --> X[실패 처리]
    B -- 있음 --> C{첫 실행?}
    C -- 예 --> D[기록만]
    C -- 아니요 --> E[새 글 선별<br/>오래된 순]
    E --> F{전송 성공?}
    F -- 예 --> G[DB에 기록]
    F -- 아니요 --> H[기록하지 않음<br/>다음 주기에 재시도]
```

- 게시판 하나가 실패해도 나머지는 계속 처리합니다.
- 새 게시판을 추가해도 첫 실행은 기록만 하므로 지난 글이 쏟아지지 않습니다.
- 학식은 평일 오전 7시 30분부터 하루 한 번 보냅니다. 읽지 못한 식당이 있으면 8시까지 다시 시도합니다.
- 모든 게시판과 학식을 실패 없이 처리했을 때만 감시 서비스에 정상 신호를 보냅니다.

## 설계 결정

| 결정 | 이유 |
| --- | --- |
| **전송에 성공한 뒤 기록** | 먼저 기록하면 전송에 실패한 글이 영영 사라집니다. 드물게 중복되더라도 누락되지 않는 쪽을 택했습니다. |
| **VM이 이미지를 가져가는 배포** | GitHub에서 VM으로 접속하려면 SSH를 외부에 열고 키를 맡겨야 합니다. VM이 5분마다 확인하게 해 인바운드 규칙을 늘리지 않았습니다. |
| **CI에서 이미지 빌드** | 메모리 1 GB인 VM의 빌드 부담을 없애고, 검사를 통과한 코드만 배포합니다. |
| **외부에서 감시** | 같은 VM에 모니터링을 두면 VM이 멈출 때 함께 멈춥니다. 신호가 끊기는 것을 바깥에서 감지합니다. |
| **SQLite** | 프로세스 하나가 글 번호를 기록하는 용도라 별도 DB 서버가 필요 없습니다. 볼륨에 두어 컨테이너를 교체해도 유지됩니다. |

## 문제와 해결

**게시판이 사라져도 모니터링은 정상으로 표시됨**<br>
없는 게시판 주소로 시험하니 오류가 아니라 글이 0건인 응답이 왔습니다. 공지가 끊겨도 알 수 없는 상태라, 빈 피드를 실패로 처리하고 정상 신호를 보내지 않도록 바꿨습니다.

**Gitleaks가 디스코드 웹훅 URL을 잡지 못함**<br>
가짜 URL로 확인해 보니 기본 규칙에 걸리지 않았습니다. 이 저장소에서 가장 위험한 유출이므로 [전용 규칙](.gitleaks.toml)을 추가했습니다.

**게시판 말머리가 일정하지 않음**<br>
생활관 공지 287건을 살펴보니 `[인문 ]`, `[자연}`, 보이지 않는 BOM 문자가 섞여 있었습니다. `[자연]`만 받으면 공통 공지와 오타가 난 글을 놓치므로, 인문캠퍼스 전용 글만 제외하는 방식으로 만들었습니다.

**예외 메시지에 비밀 값이 포함됨**<br>
requests의 예외 메시지에는 요청 URL이 들어가 웹훅 주소가 로그에 남을 수 있습니다. 전송 오류는 예외 종류와 상태 코드만 기록합니다.

## 보안

| 대상 | 조치 |
| --- | --- |
| 네트워크 | 인바운드는 관리자 IP의 SSH만 허용, 비밀번호 로그인 차단 |
| 컨테이너 | 비root 사용자, 읽기 전용 파일 시스템, 모든 capability 제거 |
| 비밀 값 | `.env`로 분리, 전체 커밋 이력을 Gitleaks로 검사 |
| 공급망 | GitHub Actions와 검사 도구를 해시로 고정, Trivy로 이미지 취약점 검사 |
| 디스코드 | `allowed_mentions`를 비워 공지 제목으로 인한 멘션 차단 |

## 실행 방법

Docker와 채널별 [디스코드 웹훅 URL](https://support.discord.com/hc/ko/articles/228383668)이 필요합니다.

```bash
git clone https://github.com/Giheon-Jeon/mju-alimi.git
cd mju-alimi
cp .env.example .env    # 웹훅 URL 입력
docker compose up -d --build
docker compose logs -f
```

<details>
<summary><b>환경 변수</b></summary>

| 변수 | 필수 | 설명 |
| --- | :---: | --- |
| `DISCORD_WEBHOOK_URL` | O | 학사 채널 웹훅 URL |
| `DISCORD_WEBHOOK_URL_DORM` | O | 기숙사 채널 웹훅 URL |
| `DISCORD_WEBHOOK_URL_SCHOLARSHIP` | O | 장학 채널 웹훅 URL |
| `DISCORD_WEBHOOK_URL_GENERAL` | O | 일반공지 채널 웹훅 URL |
| `DISCORD_WEBHOOK_URL_ACTIVITY` | O | 학생활동공지 채널 웹훅 URL |
| `DISCORD_WEBHOOK_URL_MEAL` | O | 학식 채널 웹훅 URL |
| `HEALTHCHECK_URL` | | Healthchecks.io ping URL |
| `DB_PATH` | O | SQLite 경로. 이미지 기본값 `/data/mju-alimi.db` |
| `INTERVAL_SECONDS` | | 실행 간격(초). 없으면 한 번만 실행. Compose 설정값 `600` |

</details>

<details>
<summary><b>개발과 테스트</b></summary>

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt
.\.venv\Scripts\python -m pytest
```

게시판은 [`mju_alimi/feeds.py`](mju_alimi/feeds.py)에서 추가합니다.

</details>

<details>
<summary><b>서버 자동 배포 설정</b></summary>

저장소를 `/home/ubuntu/mju-alimi`에 두고 `.env`를 채운 뒤 한 번만 실행합니다.

```bash
sudo cp deploy/mju-alimi-update.* /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now mju-alimi-update.timer
```

- `compose.yaml`이 바뀌면 서버에서 `git pull`을 해야 적용됩니다.
- 이전 버전으로 되돌리려면 `.env`에 `IMAGE_TAG=<커밋 해시 전체>`를 추가합니다.
- 봇을 멈춰 두려면 타이머부터 끕니다: `sudo systemctl stop mju-alimi-update.timer`

</details>

<details>
<summary><b>폴더 구조</b></summary>

```text
mju_alimi/
  __main__.py    실행 진입점, 주기 실행
  feeds.py       게시판 목록과 필터
  rss.py         RSS 수집과 파싱
  meals.py       학식 식단표 수집과 아침 알림
  store.py       전송 기록 (SQLite)
  webhook.py     디스코드 전송, 속도 제한 처리
  monitor.py     상태 신호
tests/           단위 테스트
deploy/          systemd 서비스와 타이머
.github/         CI/CD 워크플로
```

</details>

## 로드맵

- [x] 여러 게시판 수집과 필터
- [x] 클라우드 배포, 방화벽, 모니터링
- [x] 자동 배포
- [ ] Terraform으로 인프라 코드화
- [ ] WireGuard로 관리 접속 전환
- [ ] 디스코드 슬래시 명령어 (Nginx, HTTPS)

## 라이선스

[MIT](LICENSE)
