"""Waits until other containers are ready to work.

    python backend/wait.py db redis          wait for the database and Redis
    python backend/wait.py api               wait for the API (and so for migrations)
    python backend/wait.py --once api@localhost    only look once, for health checks

Compose can wait as well (service_healthy), but Podman needs systemd for that,
which is missing on some computers. This works everywhere.
"""

import os
import sys
import time
import urllib.request

SECONDS = 180


def db():
    import psycopg2

    psycopg2.connect(
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        connect_timeout=3,
    ).close()


def redis():
    import redis as library

    library.Redis(
        host=os.environ.get("REDIS_HOST", "redis"),
        port=int(os.environ.get("REDIS_PORT", "6379")),
        password=os.environ.get("REDIS_PASSWORD", "redis") or None,
        socket_connect_timeout=3,
    ).ping()


def api(host="backend"):
    request = urllib.request.Request(
        f"http://{host}:8000/health/",
        headers={
            # Django only answers for its own domain and over HTTPS.
            "Host": os.environ.get("ALLOWED_HOSTS", "localhost").split(",")[0].strip(),
            "X-Forwarded-Proto": "https",
        },
    )
    urllib.request.urlopen(request, timeout=5).close()


CHECKS = {
    "db": db,
    "redis": redis,
    "api": api,
    "api@localhost": lambda: api("127.0.0.1"),
}


def main():
    names = sys.argv[1:]
    once = "--once" in names
    end = time.monotonic() + (0 if once else SECONDS)
    for name in names:
        if name == "--once":
            continue
        while True:
            try:
                CHECKS[name]()
                break
            except Exception as error:
                if time.monotonic() >= end:
                    sys.exit(f"{name} is not ready: {type(error).__name__}: {error}")
                time.sleep(1)


if __name__ == "__main__":
    main()
