import os
from dotenv import load_dotenv
from .base import get_env
from .cache import REDIS_BASE_URL, REDIS_PASSWORD, REDIS_HOST, REDIS_PORT
# Load environment variables
load_dotenv()
# CORS Settings
CORS_ALLOWED_ORIGINS = [o.strip() for o in get_env("CORS_ALLOWED_ORIGINS", "").split(",") if o.strip()]
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = [o.strip() for o in get_env("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
# Email Configuration
EMAIL_BACKEND = get_env(
    "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)
EMAIL_HOST = get_env("EMAIL_HOST")
EMAIL_PORT = get_env("EMAIL_PORT", 587, cast=int)
EMAIL_USE_TLS = get_env("EMAIL_USE_TLS", "True") == "True"
EMAIL_HOST_USER = get_env("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = get_env("EMAIL_HOST_PASSWORD")
DEFAULT_FROM_EMAIL = get_env("DEFAULT_FROM_EMAIL", "noreply@example.com")
# Celery Configuration
CELERY_BROKER_URL = f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/0"
CELERY_RESULT_BACKEND = f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/0"
CELERY_BROKER_TRANSPORT_OPTIONS = {
    "password": REDIS_PASSWORD,
}
CELERY_RESULT_BACKEND_TRANSPORT_OPTIONS = CELERY_BROKER_TRANSPORT_OPTIONS
# Fail fast instead of hanging a request when Redis is down
CELERY_TASK_PUBLISH_RETRY = False
# Twilio (for SMS)
TWILIO_ACCOUNT_SID = get_env("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = get_env("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = get_env("TWILIO_PHONE_NUMBER")
# The address of this API, used for links in emails
PUBLIC_URL = get_env("PUBLIC_URL", "http://localhost:8000").rstrip("/")
# Stripe (for paid tickets)
STRIPE_SECRET_KEY = get_env("STRIPE_SECRET_KEY")
STRIPE_WEBHOOK_SECRET = get_env("STRIPE_WEBHOOK_SECRET")
# The page behind the links in emails; the order code is added to it.
# Point it at the frontend once there is one.
ORDER_PAGE_URL = (get_env("ORDER_PAGE_URL") or f"{PUBLIC_URL}/go").rstrip("/")
# DRF Spectacular Settings
SPECTACULAR_SETTINGS = {
    "TITLE": "Mitnity API",
    "DESCRIPTION": "API documentation for Mitnity",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}
