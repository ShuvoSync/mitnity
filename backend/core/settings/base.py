"""The basics: apps, middleware, database, language and files.

Other settings are next to this file. See core/settings/__init__.py.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

load_dotenv()


def get_env(key, default=None, cast=str):
    """Read a setting from .env."""
    value = os.environ.get(key, default)
    if value is None:
        return default
    if cast is bool:
        return str(value).lower() in ("true", "1", "yes", "y", "on")
    return cast(value)


def get_env_list(key, default=""):
    """For values with commas between them."""
    return [item.strip() for item in get_env(key, default).split(",") if item.strip()]


BASE_DIR = Path(__file__).resolve().parent.parent

# Never switch this on for the live server.
DEBUG = get_env("DJANGO_DEBUG", False, cast=bool)

SECRET_KEY = get_env("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Set DJANGO_SECRET_KEY when DEBUG is off.")
    SECRET_KEY = "django-insecure-fallback-key-for-dev-only"

# With DEBUG off you must list your real domains in .env
ALLOWED_HOSTS = get_env_list("ALLOWED_HOSTS", "*" if DEBUG else "")

# The API docs are public only while developing
API_DOCS_ENABLED = get_env("API_DOCS_ENABLED", DEBUG, cast=bool)

DEFAULT_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

LOCAL_APPS = [
    "accounts",
    "events",
    "communication",
    "payments",
    "verification",
]

THIRD_PARTY_APPS = [
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "phonenumber_field",
    "drf_spectacular",
]

INSTALLED_APPS = DEFAULT_APPS + LOCAL_APPS + THIRD_PARTY_APPS

MIDDLEWARE = [
    "core.request_id.RequestIDMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "core.urls"
WSGI_APPLICATION = "core.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": get_env("POSTGRES_DB"),
        "USER": get_env("POSTGRES_USER"),
        "PASSWORD": get_env("POSTGRES_PASSWORD"),
        "HOST": get_env("POSTGRES_HOST"),
        "PORT": get_env("POSTGRES_PORT"),
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Dhaka"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Lets people type 01712345678 without +880
PHONENUMBER_DEFAULT_REGION = "BD"
