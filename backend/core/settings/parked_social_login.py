"""
PARKED: nothing imports this file, so social login is off.

To finish social login later:
1. Install django-allauth and dj-rest-auth.
2. Add their apps and the settings below.
3. Finish accounts/adapters.py and accounts/views/social_auth.py. The adapter
   must connect to an existing account ONLY if the provider verified the email.
   As written it does not check, which would let someone take over an account.
"""
from .base import DEBUG, get_env

# dj-rest-auth Settings
REST_AUTH = {
    "LOGIN_SERIALIZER": "accounts.serializers.user.LoginSerializer",
    "REGISTER_SERIALIZER": "accounts.serializers.user.RegistrationSerializer",
    "USER_DETAILS_SERIALIZER": "accounts.serializers.user.UserSerializer",
    "USE_JWT": True,
    "JWT_AUTH_COOKIE": "access_token",
    "JWT_AUTH_REFRESH_COOKIE": "refresh_token",
    "JWT_AUTH_REFRESH_COOKIE_PATH": "/",
    "JWT_AUTH_SECURE": not DEBUG,
    "JWT_AUTH_HTTPONLY": True,
    "JWT_AUTH_SAMESITE": "Lax",
    "JWT_AUTH_RETURN_EXPIRATION": True,
    "JWT_AUTH_COOKIE_USE_CSRF": not DEBUG,
    "JWT_AUTH_COOKIE_ENFORCE_CSRF_ON_UNAUTHENTICATED": not DEBUG,
}
# Django-allauth Settings
SITE_ID = 1
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_EMAIL_REQUIRED = True
ACCOUNT_USERNAME_REQUIRED = False
ACCOUNT_AUTHENTICATION_METHOD = "email"
ACCOUNT_EMAIL_VERIFICATION = "mandatory"
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_EMAIL_CONFIRMATION_EXPIRE_DAYS = get_env("EMAIL_CONFIRMATION_EXPIRE_DAYS", 3, cast=int)
# Rate limiting settings for allauth
ACCOUNT_RATE_LIMITS = {
    # 5 failed attempts in 300 seconds (5 minutes)
    "login_failed": "5/300",
    # 6 emails per hour
    "email": "6/3600",
    # 5 password reset attempts per hour
    "password_reset": "5/3600",
    # 3 password reset attempts from same IP per day
    "password_reset_ip": "3/86400",
}
# Social Authentication Settings
SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "SCOPE": [
            "profile",
            "email",
        ],
        "AUTH_PARAMS": {
            "access_type": "online",
        },
    },
    "facebook": {
        "METHOD": "oauth2",
        "SCOPE": ["email", "public_profile"],
        "AUTH_PARAMS": {"auth_type": "reauthenticate"},
        "INIT_PARAMS": {"cookie": True},
        "FIELDS": [
            "id",
            "email",
            "name",
            "first_name",
            "last_name",
            "picture",
        ],
        "EXCHANGE_TOKEN": True,
        "VERIFIED_EMAIL": False,
        "VERSION": "v13.0",
    },
}
