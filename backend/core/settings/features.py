"""
On/off switches. Change one in .env, for example FEATURE_EVENTS=False.
A switched-off feature has no URLs, so nobody can reach it.
To add one: put it here, then add its URLs to core/urls.py.
"""
from .base import get_env
FEATURES = {
    "events": get_env("FEATURE_EVENTS", "True", cast=bool),
    # Needs the STRIPE_ values in .env. Do not switch it off while guests are
    # paying: Stripe could then not tell us about their payments.
    "payments": get_env("FEATURE_PAYMENTS", "False", cast=bool),
}
