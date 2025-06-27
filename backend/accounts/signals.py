# accounts/signals.py

from django.dispatch import Signal, receiver

# Signal triggered when verification is completed
verification_completed = Signal()


@receiver(verification_completed)
def handle_verification_complete(sender, instance, **kwargs):
    """Post-verification actions (optional per purpose)"""
    user = instance.user
    purpose = instance.purpose

    if purpose == VerificationPurpose.ACCOUNT_VERIFY:
        user.is_verified = True
        user.save()

    elif purpose == VerificationPurpose.ADD_EMAIL:
        # Maybe mark email as active or switch default
        pass

    elif purpose == VerificationPurpose.FORGOT_PASSWORD:
        # Maybe log the reset or notify admin
        pass

    # Add other purpose handling here
