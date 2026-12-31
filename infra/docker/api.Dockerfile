FROM python:3.15-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY apps/api/requirements.txt /app/apps/api/requirements.txt
RUN pip install --no-cache-dir -r /app/apps/api/requirements.txt

COPY apps /app/apps
COPY ml /app/ml
COPY zk /app/zk

RUN mkdir -p /app/data/ciphertext

EXPOSE 8000

CMD ["sh", "-c", "python -m apps.api.app.scripts.seed_if_empty && uvicorn apps.api.app.main:app --host 0.0.0.0 --port 8000"]
