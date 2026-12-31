from rest_framework import status
from rest_framework.exceptions import APIException


class VerificationError(APIException):
    """DRF turns this into a JSON response, so views do not need try/except."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Verification failed."
    default_code = "verification_error"


class InvalidCodeError(VerificationError):
    default_detail = "Invalid or expired code."
    default_code = "invalid_code"


class TooManyAttemptsError(VerificationError):
    default_detail = "Too many wrong attempts. Please request a new code."
    default_code = "too_many_attempts"


class RateLimitError(VerificationError):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = "Too many codes requested. Please try again later."
    default_code = "rate_limited"
