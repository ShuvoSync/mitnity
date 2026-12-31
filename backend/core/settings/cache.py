from .base import get_env
# Redis Settings
REDIS_HOST = get_env("REDIS_HOST", "redis")
REDIS_PORT = get_env("REDIS_PORT", "6379")
REDIS_PASSWORD = get_env("REDIS_PASSWORD", "redis")
REDIS_TIMEOUT = get_env(
    "REDIS_TIMEOUT", 7 * 24 * 60 * 60, cast=int
)  # 7 days default timeout
REDIS_KEY_PREFIX = get_env("REDIS_KEY_PREFIX", "mitnity:")
# Build Redis URLs - Using simpler authentication format
REDIS_BASE_URL = (
    f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}"
    if REDIS_PASSWORD
    else f"redis://{REDIS_HOST}:{REDIS_PORT}"
)
REDIS_URL = f"{REDIS_BASE_URL}/1"
# Verification specific settings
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
# Common Redis options
REDIS_OPTIONS = {
    "CLIENT_CLASS": "django_redis.client.DefaultClient",
    "PARSER_CLASS": "redis.connection._HiredisParser",  # High-performance parser
    "SOCKET_CONNECT_TIMEOUT": get_env("REDIS_CONNECT_TIMEOUT", 5, cast=int),
    "SOCKET_TIMEOUT": get_env("REDIS_SOCKET_TIMEOUT", 5, cast=int),
    "RETRY_ON_TIMEOUT": True,
    "RETRY_ON_ERROR": True,
    "MAX_RETRIES": 3,
    "PASSWORD": REDIS_PASSWORD,
    "REDIS_CLIENT_CLASS": "redis.client.Redis",  # Specify Redis client class
    "CONNECTION_POOL_CLASS": "redis.connection.ConnectionPool",  # Connection pool
    "SERIALIZER": "django_redis.serializers.pickle.PickleSerializer",  # Use Pickle serializer for Python objects
    "PICKLE_VERSION": -1,  # Use highest available protocol
}
# Cache settings using Redis
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {
            **REDIS_OPTIONS,
            "CONNECTION_POOL_KWARGS": {
                "max_connections": get_env("REDIS_MAX_CONNECTIONS", 100, cast=int)
            },
            "MAX_CONNECTIONS": get_env("REDIS_POOL_MAX_CONNECTIONS", 1000, cast=int),
        },
        "KEY_PREFIX": REDIS_KEY_PREFIX,
        "TIMEOUT": REDIS_TIMEOUT,
    },
}
# Use Redis for sessions
SESSION_ENGINE = "django.contrib.sessions.backends.cache"
SESSION_CACHE_ALIAS = "default"
# Cache key for storing rate limit information
RATELIMIT_CACHE_PREFIX = f"{REDIS_KEY_PREFIX}ratelimit:"
