from django.db import models

class VerificationMethod(models.TextChoices):
    EMAIL = "email", "Email"
    SMS = "sms", "SMS"


class VerificationPurpose(models.TextChoices):
    ACCOUNT_VERIFY = "account_verify", "Account Verification"
    PASSWORD_RESET = "password_reset", "Password Reset"
    FORGOT_PASSWORD = "forgot_password", "Forgot Password"
    EMAIL_CHANGE = "email_change", "Email Change"
    PHONE_CHANGE = "phone_change", "Phone Change"
    ADD_EMAIL = "add_email", "Add Email"
    ADD_PHONE = "add_phone", "Add Phone"
    REMOVE_EMAIL = "remove_email", "Remove Email"
    REMOVE_PHONE = "remove_phone", "Remove Phone"

    @classmethod
    def get_allowed_methods(cls, purpose):
        """Get allowed verification methods for a purpose"""
        # Define method restrictions directly in the enum
        # This makes it clear which methods are allowed for each purpose
        METHOD_RESTRICTIONS = {
            cls.ACCOUNT_VERIFY: [VerificationMethod.EMAIL, VerificationMethod.SMS],
            cls.PASSWORD_RESET: [VerificationMethod.EMAIL, VerificationMethod.SMS],
            cls.FORGOT_PASSWORD: [VerificationMethod.EMAIL, VerificationMethod.SMS],
            cls.EMAIL_CHANGE: [VerificationMethod.EMAIL],
            cls.PHONE_CHANGE: [VerificationMethod.SMS],
            cls.ADD_EMAIL: [VerificationMethod.EMAIL],
            cls.ADD_PHONE: [VerificationMethod.SMS],
            cls.REMOVE_EMAIL: [VerificationMethod.SMS],
            cls.REMOVE_PHONE: [VerificationMethod.EMAIL],
        }
        return METHOD_RESTRICTIONS.get(purpose, [m for m in VerificationMethod])


class VerificationStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    SUCCESS = 'success', 'Success'
    CANCELLED = 'cancelled', 'Cancelled'
    LOCKED = 'locked', 'Locked'
    EXPIRED = 'expired', 'Expired'