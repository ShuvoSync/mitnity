"""Other websites and services: the frontend, email, Celery, SMS and Stripe."""

from .base import get_env, get_env_list
from .cache import REDIS_BASE_URL

# The frontend
CORS_ALLOWED_ORIGINS = get_env_list("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = get_env_list("CSRF_TRUSTED_ORIGINS")

# The address of this API, used for links in emails
PUBLIC_URL = get_env("PUBLIC_URL", "http://localhost:8000").rstrip("/")
# The page behind the links in emails; the order code is added to it.
# Point it at the frontend once there is one.
ORDER_PAGE_URL = (get_env("ORDER_PAGE_URL") or f"{PUBLIC_URL}/go").rstrip("/")

# Email
EMAIL_BACKEND = get_env(
    "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)
EMAIL_HOST = get_env("EMAIL_HOST")
EMAIL_PORT = get_env("EMAIL_PORT", 587, cast=int)
EMAIL_USE_TLS = get_env("EMAIL_USE_TLS", True, cast=bool)
EMAIL_HOST_USER = get_env("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = get_env("EMAIL_HOST_PASSWORD")
DEFAULT_FROM_EMAIL = get_env("DEFAULT_FROM_EMAIL", "noreply@example.com")

# Celery
CELERY_BROKER_URL = f"{REDIS_BASE_URL}/0"
# Fail fast instead of hanging a request when Redis is down
CELERY_TASK_PUBLISH_RETRY = False

# Twilio (SMS)
TWILIO_ACCOUNT_SID = get_env("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = get_env("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = get_env("TWILIO_PHONE_NUMBER")

# Stripe (paid tickets)
STRIPE_SECRET_KEY = get_env("STRIPE_SECRET_KEY")
STRIPE_WEBHOOK_SECRET = get_env("STRIPE_WEBHOOK_SECRET")

# API docs
SPECTACULAR_SETTINGS = {
    "TITLE": "Mitnity API",
    "DESCRIPTION": "API documentation for Mitnity",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "ENUM_NAME_OVERRIDES": {
        "EventStatusEnum": "events.models.Event.Status",
        "OrderStatusEnum": "events.models.Order.Status",
        "TicketStatusEnum": "events.models.Registration.Status",
        "VerificationStatusEnum": "verification.choices.VerificationStatus",
    },
}
