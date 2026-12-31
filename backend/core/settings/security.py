"""Login, permissions, request limits, HTTPS and logging."""

from datetime import timedelta

from .base import DEBUG, get_env

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = ["accounts.backends.EmailOrPhoneBackend"]

# For passwords set in the admin. The API uses accounts/utils/validators.py.
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{name}"}
    for name in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]
# Django Rest Framework Security Settings
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.ScopedRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": get_env("THROTTLE_ANON", "60/min"),
        "user": get_env("THROTTLE_USER", "120/min"),
        # Used by views that set throttle_scope
        "auth": get_env("THROTTLE_AUTH", "10/min"),
        "join": get_env("THROTTLE_JOIN", "10/min"),
    },
    # Proxies (Caddy, load balancer) in front of Django. With 0 the
    # X-Forwarded-For header is ignored, because anyone can fake it.
    "NUM_PROXIES": get_env("NUM_PROXIES", 0, cast=int),
    # Otherwise ?format= would choose a file format instead of reaching our views
    "URL_FORMAT_OVERRIDE": None,
    "EXCEPTION_HANDLER": "core.errors.exception_handler",
    "DEFAULT_RENDERER_CLASSES": ("rest_framework.renderers.JSONRenderer",),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}
# JWT Settings
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=get_env("JWT_ACCESS_TOKEN_LIFETIME", 30, cast=int)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=get_env("JWT_REFRESH_TOKEN_LIFETIME", 7, cast=int)),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "AUTH_HEADER_NAME": "HTTP_AUTHORIZATION",
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}
# Production Security Settings
if not DEBUG:
    SECURE_HSTS_SECONDS = 31536000  # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# Uploads
DATA_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
# Logging: every line shows the module and the request ID.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"request_id": {"()": "core.request_id.RequestIDFilter"}},
    "formatters": {
        "app": {
            "format": "{asctime} {levelname} [{name}] [{request_id}] {message}",
            "style": "{",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "filters": ["request_id"],
            "formatter": "app",
        },
    },
    "root": {"handlers": ["console"], "level": get_env("LOG_LEVEL", "INFO")},
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": get_env("DJANGO_LOG_LEVEL", "INFO"),
            "propagate": False,
        },
    },
}
