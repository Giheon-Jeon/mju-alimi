FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DB_PATH=/data/mju-alimi.db

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY mju_alimi/ mju_alimi/

# root가 아닌 사용자로 실행한다. 볼륨은 /data의 소유자를 이어받는다.
RUN useradd --system --uid 10001 --no-create-home app \
    && mkdir /data \
    && chown app /data
USER app

VOLUME /data

CMD ["python", "-m", "mju_alimi"]
