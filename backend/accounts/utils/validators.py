import re
from django.core.exceptions import ValidationError
from phonenumbers import (
    NumberParseException,
    PhoneNumberFormat,
    format_number,
    is_valid_number,
    parse,
)
from django.utils.translation import gettext_lazy as _
def normalize_phone(phone, country="BD"):
    """Return the phone in international format, or raise ValueError."""
    region = {"UK": "GB"}.get(country, country)
    try:
        parsed = parse(str(phone), region)
    except NumberParseException:
        raise ValueError("Enter a valid phone number.")
    if not is_valid_number(parsed):
        raise ValueError("Enter a valid phone number.")
    return format_number(parsed, PhoneNumberFormat.E164)
def is_valid_password(password):
    """
    Validate that the password:
    - Is at least 8 characters long
    - Contains at least 1 uppercase letter
    - Contains at least 1 number
    - Contains at least 1 special character
    """
    errors = []
    if len(password) < 8:
        errors.append(_("Password must be at least 8 characters long."))
    if not re.search(r"[A-Z]", password):
        errors.append(_("Password must contain at least one uppercase letter."))
    if not re.search(r"[0-9]", password):
        errors.append(_("Password must contain at least one number."))
    if not re.search(r"[!@#$%^&*()_+\-=[\]{};':\"\\|,.<>/?]", password):
        errors.append(_("Password must contain at least one special character."))
    if errors:
        raise ValidationError(errors)
