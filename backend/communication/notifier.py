from django.utils.translation import gettext_lazy as _
from django.conf import settings
from communication.email.tasks import send_verification_email
from communication.sms.tasks import send_verification_sms
from verification.choices import VerificationMethod
from verification.models import Verification
import logging
from redis.exceptions import ConnectionError

logger = logging.getLogger(__name__)


def send_verification(verification_id, code):
    """
    Send verification codes or notifications

    Args:
        verification_id: UUID of the verification instance
        code: The verification code to send

    Returns:
        dict: Status of the sending operation

    Raises:
        Verification.DoesNotExist: If verification not found
        ValueError: If invalid verification method
    """
    try:
        verification = Verification.objects.get(id=verification_id)

        # Get the identifier, fallback to user's contact
        identifier = verification.identifier
        if not identifier and verification.user:
            identifier = (
                verification.user.email
                if verification.verification_method == VerificationMethod.EMAIL
                else verification.user.phone
            )

        if not identifier:
            raise ValueError(
                f"No {verification.verification_method} address found for verification"
            )
        user = verification.user if verification.user else None
        if user:
            email = user.email if user.email else None
            phone = user.phone if user.phone else None

        context = {
            "code": code,
            # Only pass user id or email, not the user object itself
            "user_id": user.id if user else None,
            "user_email": email if email else None,
            "user_phone": phone if phone else None,
            "purpose": verification.get_purpose_display(),
        }

        # Log the attempt
        logger.info(
            f"Attempting to send verification code via {verification.verification_method}"
        )
        logger.info(f"Verification ID: {verification_id}")
        logger.info(f"Identifier: {identifier}")

        try:
            if verification.verification_method == VerificationMethod.EMAIL:
                send_verification_email.delay(
                    to=identifier, template="verification_code", context=context
                )
                logger.info(f"Verification email task queued for {identifier}")

            elif verification.verification_method == VerificationMethod.SMS:
                send_verification_sms.delay(
                    to=identifier, template="verification_code", context=context
                )
                logger.info(f"Verification SMS task queued for {identifier}")

            else:
                raise ValueError(
                    f"Invalid verification method: {verification.verification_method}"
                )

            return {
                "status": "success",
                "message": f"Verification {verification.verification_method} queued for sending",
            }

        except ConnectionError as e:
            logger.error(f"Redis connection error: {str(e)}")
            return {
                "status": "error",
                "message": "Failed to connect to message queue. Please try again later.",
            }
        except Exception as e:
            logger.error(f"Failed to queue verification task: {str(e)}")
            return {
                "status": "error",
                "message": "Failed to send verification code. Please try again later.",
            }

    except Verification.DoesNotExist:
        logger.error(f"Verification not found: {verification_id}")
        raise
    except ValueError as e:
        logger.error(str(e))
        raise
    except Exception as e:
        logger.error(f"Unexpected error in send_verification: {str(e)}")
        return {
            "status": "error",
            "message": "An unexpected error occurred. Please try again later.",
        }
