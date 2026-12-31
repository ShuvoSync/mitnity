from django.db import models


class VerificationMethod(models.TextChoices):
    EMAIL = "email", "Email"
    SMS = "sms", "SMS"


class VerificationPurpose(models.TextChoices):
    ACCOUNT_VERIFY = "account_verify", "Account Verification"
    FORGOT_PASSWORD = "forgot_password", "Password Reset"
    EMAIL_CHANGE = "email_change", "Email Change"
    PHONE_CHANGE = "phone_change", "Phone Change"


class VerificationStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    SUCCESS = "success", "Success"
    CANCELLED = "cancelled", "Cancelled"
