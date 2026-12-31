"""Redis: the cache, admin logins and request limits. Also used by Celery."""

from .base import get_env

REDIS_HOST = get_env("REDIS_HOST", "redis")
REDIS_PORT = get_env("REDIS_PORT", "6379")
REDIS_PASSWORD = get_env("REDIS_PASSWORD", "redis")

# Database 0 is the Celery queue, database 1 is the cache.
_login = f":{REDIS_PASSWORD}@" if REDIS_PASSWORD else ""
REDIS_BASE_URL = f"redis://{_login}{REDIS_HOST}:{REDIS_PORT}"

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": f"{REDIS_BASE_URL}/1",
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "SOCKET_CONNECT_TIMEOUT": get_env("REDIS_CONNECT_TIMEOUT", 5, cast=int),
            "SOCKET_TIMEOUT": get_env("REDIS_SOCKET_TIMEOUT", 5, cast=int),
            "CONNECTION_POOL_KWARGS": {
                "max_connections": get_env("REDIS_MAX_CONNECTIONS", 100, cast=int),
                "retry_on_timeout": True,
            },
        },
        "KEY_PREFIX": get_env("REDIS_KEY_PREFIX", "mitnity:"),
        "TIMEOUT": get_env("REDIS_TIMEOUT", 7 * 24 * 60 * 60, cast=int),
    },
}

SESSION_ENGINE = "django.contrib.sessions.backends.cache"

# Codes sent by email and SMS
VERIFICATION_SETTINGS = {
    "EXPIRY_MINUTES": get_env("VERIFICATION_EXPIRY_MINUTES", 10, cast=int),
    # Wrong guesses allowed per code
    "MAX_ATTEMPTS": get_env("VERIFICATION_MAX_ATTEMPTS", 5, cast=int),
    # Seconds between two sends, and total sends per verification
    "RESEND_COOLDOWN": get_env("VERIFICATION_RESEND_COOLDOWN", 60, cast=int),
    "MAX_SENDS": get_env("VERIFICATION_MAX_SENDS", 5, cast=int),
    # New verifications per email or phone per hour
    "MAX_PER_HOUR": get_env("VERIFICATION_MAX_PER_HOUR", 5, cast=int),
}
