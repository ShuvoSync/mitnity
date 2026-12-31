# One image for the API, the celery worker and celery beat.
FROM docker.io/library/python:3.13.4-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# System packages that some Python packages need
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
        postgresql-client \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

COPY backend /app/backend/

# Production runs as this user instead of root (see docker-compose.prod.yml).
# It may write only to these folders.
RUN useradd --system --uid 10001 app \
    && mkdir -p /app/backend/core/media /app/backend/core/staticfiles /app/run \
    && chown -R app /app/backend/core/media /app/backend/core/staticfiles /app/run

EXPOSE 8000

# docker-compose.yml replaces this with Django's own server for development.
CMD ["gunicorn", "--chdir", "backend", "core.wsgi:application", "--bind", "0.0.0.0:8000"]
