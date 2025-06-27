from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.apps import apps
from verification.choices import (
    VerificationMethod,
    VerificationPurpose,
    VerificationStatus,
)
from verification.exceptions import (
    VerificationError,
    VerificationExpiredError,
    VerificationLockedError,
    RateLimitError,
)
from verification.utils.code_manager import CodeManager
from verification.utils.limiter import RateLimiter
from verification.utils.security import SecurityManager
from communication.notifier import send_verification
import logging
from django.conf import settings
from django_redis.exceptions import ConnectionInterrupted

logger = logging.getLogger(__name__)


class VerificationManager:
    """
    Manager class for handling verification operations
    """

    @classmethod
    def get_expiry_minutes(cls, purpose):
        """Get expiry minutes for a specific verification purpose"""
        purpose_expiry = settings.VERIFICATION_SETTINGS.get(
            "EXPIRY_MINUTES_BY_PURPOSE", {}
        )
        return purpose_expiry.get(
            purpose, settings.VERIFICATION_SETTINGS.get("DEFAULT_EXPIRY_MINUTES", 10)
        )

    @classmethod
    def get_allowed_methods(cls, purpose):
        """Get allowed verification methods for a purpose"""
        return VerificationPurpose.get_allowed_methods(purpose)

    @classmethod
    def create_verification(cls, user, method, purpose, request=None, **kwargs):
        """
        Create a new verification instance with rate limiting

        Args:
            user: User instance (optional)
            method: VerificationMethod choice
            purpose: VerificationPurpose choice
            request: Optional HTTP request
            **kwargs: Additional fields (identifier, etc.)

        Returns:
            Verification instance

        Raises:
            ValidationError: If validation fails
            VerificationError: If verification creation fails
            RateLimitError: If rate limit is exceeded
        """
        # Get Verification model dynamically to avoid circular import
        Verification = apps.get_model("verification", "Verification")

        # Check if method is allowed for this purpose
        allowed_methods = cls.get_allowed_methods(purpose)
        if method not in allowed_methods:
            raise ValidationError(
                f"Method {method} not allowed for purpose {purpose}. Allowed methods: {', '.join(allowed_methods)}"
            )

        # Get identifier from kwargs first
        identifier = kwargs.pop("identifier", None)  # Remove identifier from kwargs

        # If no identifier provided, try to get from user object
        if not identifier and user:
            if method == VerificationMethod.EMAIL:
                identifier = user.email
            elif method == VerificationMethod.SMS:
                identifier = user.phone

        # Validate identifier based on method
        if not identifier:
            if method == VerificationMethod.EMAIL:
                raise ValidationError("Email address is required")
            elif method == VerificationMethod.SMS:
                raise ValidationError("Phone number is required")

        # Initialize extra_data
        extra_data = {
            "attempts": [],  # Will store attempt history
            "input_history": [
                {  # Store initial input data
                    "timestamp": timezone.now().isoformat(),
                    "data": kwargs,
                    "ip_address": request.META.get("REMOTE_ADDR") if request else None,
                    "user_agent": (
                        request.META.get("HTTP_USER_AGENT") if request else None
                    ),
                    "device_fingerprint": (
                        SecurityManager.get_device_fingerprint(request)
                        if request
                        else None
                    ),
                }
            ],
        }

        # Check rate limits only if user exists
        if user:
            is_allowed, message = RateLimiter.is_allowed(user, method, purpose)
            if not is_allowed:
                raise RateLimitError(message)

        # Check for existing active verification
        existing = cls.get_pending_verification(user, method, purpose)
        if existing and not existing.is_expired:
            # Update input history of existing verification
            if not existing.extra_data:
                existing.extra_data = {"attempts": [], "input_history": []}
            existing.extra_data["input_history"].append(extra_data["input_history"][0])
            existing.save(update_fields=["extra_data"])
            return existing

        try:
            with transaction.atomic():
                # Create verification with max attempts from settings
                verification = Verification(
                    user=user,  # Can be None for non-authenticated flows
                    verification_method=method,
                    purpose=purpose,
                    identifier=identifier,
                    max_attempts=settings.VERIFICATION_SETTINGS.get(
                        "MAX_ATTEMPTS_PER_VERIFICATION",
                        settings.VERIFICATION_SETTINGS.get("MAX_ATTEMPTS", 10),
                    ),
                    extra_data=extra_data,
                    **kwargs,
                )

                if request:
                    verification.ip_address = verification._get_client_ip(request)
                    verification.user_agent = request.META.get("HTTP_USER_AGENT", "")
                    verification.device_fingerprint = request.META.get(
                        "HTTP_DEVICE_FINGERPRINT", ""
                    )

                # Set expiry based on purpose
                expiry_minutes = cls.get_expiry_minutes(purpose)
                verification.expires_at = timezone.now() + timezone.timedelta(
                    minutes=expiry_minutes
                )

                verification.full_clean()
                verification.save()

                # Generate and store code
                verification_code = CodeManager.generate_code(
                    verification.id, verification_obj=verification
                )

                # Record the attempt for rate limiting if user exists
                if user:
                    RateLimiter.record_attempt(user, method, purpose)

                # Record the attempt for throttling using identifier
                # SecurityManager.record_attempt('verification', identifier, request)

                # Send verification immediately but don't fail if sending fails
            try:
                send_result = send_verification(
                    verification_id=verification.id, code=verification_code
                )
                if send_result and send_result.get("status") == "error":
                    logger.warning(
                        f"Verification created but sending failed: {send_result.get('message')}"
                    )
            except Exception as e:
                logger.error(f"Failed to send verification: {str(e)}")

            return verification

        except Exception as e:
            logger.error(f"Failed to create verification: {str(e)}")
            from django_redis.exceptions import ConnectionInterrupted

            if isinstance(e, ConnectionInterrupted):
                raise VerificationError(
                    "Redis connection error. Please try again later."
                )
            raise VerificationError("Failed to create verification")

    @classmethod
    def confirm_verification(cls, verification_id, code, request=None):
        """
        Confirm a verification code

        Args:
            verification_id: ID of verification to confirm
            code: Verification code to check
            request: Optional HTTP request

        Returns:
            Verified Verification instance

        Raises:
            VerificationError: If verification fails
            VerificationExpiredError: If verification is expired
            VerificationLockedError: If verification is locked
        """
        # Get Verification model dynamically to avoid circular import
        Verification = apps.get_model("verification", "Verification")

        with transaction.atomic():
            verification = Verification.objects.select_for_update().get(
                pk=verification_id
            )

            if verification.is_expired:
                verification.status = VerificationStatus.EXPIRED
                verification.save(update_fields=["status"])
                raise VerificationExpiredError()

            if verification.is_verified:
                raise VerificationError("Already verified")

            if not CodeManager.verify_code(verification.pk, code):
                verification.record_failed_attempt(request)
                raise VerificationError("Invalid code")

            # Mark as verified
            verification.is_verified = True
            verification.verified_at = timezone.now()
            verification.status = VerificationStatus.SUCCESS

            if request:
                verification.ip_address = verification._get_client_ip(request)
                verification.user_agent = request.META.get("HTTP_USER_AGENT", "")

            # Use update fields to optimize database update
            update_fields = ["is_verified", "verified_at", "status"]
            if request:
                update_fields.extend(["ip_address", "user_agent"])

            verification.save(update_fields=update_fields)

            # Clean up cache
            CodeManager.delete_code(verification.pk)

            return verification

    @classmethod
    def get_pending_verification(cls, user, method, purpose):
        """
        Get pending verification for user

        Args:
            user: User instance
            method: VerificationMethod choice
            purpose: VerificationPurpose choice

        Returns:
            Verification instance or None
        """
        # Get Verification model dynamically to avoid circular import
        Verification = apps.get_model("verification", "Verification")

        return (
            Verification.objects.filter(
                user=user,
                verification_method=method,
                purpose=purpose,
                is_verified=False,
                status=VerificationStatus.PENDING,
            )
            .order_by("-created_at")
            .first()
        )

    @classmethod
    def get_verified_verification(cls, user, method, purpose):
        """
        Get verified verification for user

        Args:
            user: User instance
            method: VerificationMethod choice
            purpose: VerificationPurpose choice

        Returns:
            Verification instance or None
        """
        # Get Verification model dynamically to avoid circular import
        Verification = apps.get_model("verification", "Verification")

        return (
            Verification.objects.filter(
                user=user,
                verification_method=method,
                purpose=purpose,
                is_verified=True,
                status=VerificationStatus.SUCCESS,
            )
            .order_by("-created_at")
            .first()
        )
