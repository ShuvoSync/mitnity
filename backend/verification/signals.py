from django.dispatch import Signal
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from verification.models import Verification
from verification.choices import VerificationStatus
from communication.notifier import send_verification
import logging

logger = logging.getLogger(__name__)

# Custom signals
verification_requested = Signal()  # Sent when verification is requested
verification_code_sent = Signal()  # Sent when code is sent
verification_completed = Signal()  # Sent when verification is completed
verification_failed = Signal()     # Sent when verification fails
verification_expired = Signal()    # Sent when verification expires

@receiver(post_save, sender=Verification)
def handle_verification_status_change(sender, instance, created, **kwargs):
    """Handle verification status changes"""
    if created:
        # New verification created - send code
        try:
            send_verification(instance)
            verification_code_sent.send(
                sender=sender,
                verification=instance
            )
        except Exception as e:
            logger.error(f"Failed to send verification code: {str(e)}")
            
        verification_requested.send(
            sender=sender,
            verification=instance
        )
        return

    # Get the old instance from the database
    try:
        old_instance = Verification.objects.get(pk=instance.pk)
        old_status = old_instance.status
    except Verification.DoesNotExist:
        old_status = None

    # Status changed to success
    if (old_status != VerificationStatus.SUCCESS and 
        instance.status == VerificationStatus.SUCCESS):
        verification_completed.send(
            sender=sender,
            verification=instance
        )

    # Status changed to expired
    elif (old_status != VerificationStatus.EXPIRED and 
          instance.status == VerificationStatus.EXPIRED):
        verification_expired.send(
            sender=sender,
            verification=instance
        )

    # Status changed to failed
    elif (old_status != VerificationStatus.FAILED and 
          instance.status == VerificationStatus.FAILED):
        verification_failed.send(
            sender=sender,
            verification=instance
        )

@receiver(verification_completed)
def handle_verification_completion(sender, verification, **kwargs):
    """Handle successful verification completion"""
    from verification.handlers import PostVerificationHandler
    
    try:
        # Handle post-verification actions
        PostVerificationHandler.handle(verification)
    except Exception as e:
        logger.error(f"Failed to handle verification completion: {str(e)}")

@receiver(verification_failed)
def handle_verification_failure(sender, verification, **kwargs):
    """Handle verification failure"""
    try:
        # Send failure notification
        send_verification({
            'type': 'verification_failed',
            'to': verification.identifier or verification.user.email,
            'context': {
                'user': verification.user,
                'purpose': verification.get_purpose_display(),
                'method': verification.get_verification_method_display()
            }
        })
    except Exception as e:
        logger.error(f"Failed to send failure notification: {str(e)}")

@receiver(verification_expired)
def handle_verification_expiry(sender, verification, **kwargs):
    """Handle verification expiry"""
    try:
        # Send expiry notification
        send_verification({
            'type': 'verification_expired',
            'to': verification.identifier or verification.user.email,
            'context': {
                'user': verification.user,
                'purpose': verification.get_purpose_display(),
                'method': verification.get_verification_method_display()
            }
        })
    except Exception as e:
        logger.error(f"Failed to send expiry notification: {str(e)}") 