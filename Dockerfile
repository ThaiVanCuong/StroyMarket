FROM python:3.11-slim-bookworm@sha256:239247b4474bd06f64928957080b8b3f0e6b889288c1d1c9cbe77ad489628254

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_PATH=/data/stroy.sqlite3

WORKDIR /app

COPY requirements-docker.txt .

RUN pip install --no-cache-dir -r requirements-docker.txt

COPY app/ app/
COPY migrations/ migrations/
COPY scripts/ scripts/

RUN groupadd --gid 10001 stroy && \
    useradd --uid 10001 --gid 10001 \
    --no-create-home stroy && \
    mkdir -p /data && \
    touch /data/.keep && \
    chown -R stroy:stroy /data

USER 10001:10001

EXPOSE 8000

CMD ["sh", "-c", "python -m scripts.init_db && exec gunicorn --bind 0.0.0.0:8000 --workers 2 --access-logfile - --error-logfile - 'app:create_app()'"]