"""
The only place that creates, sends and checks verification codes.

    start()   create a verification and send its code
    resend()  send a fresh code for an existing verification
    confirm() check a code and apply its effect
"""
import hashlib
import hmac
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts.models import User
from communication.tasks import send_verification_email, send_verification_sms
from verification.choices import (
    VerificationMethod,
    VerificationPurpose,
    VerificationStatus,
)
from verification.exceptions import (
    InvalidCodeError,
    RateLimitError,
    TooManyAttemptsError,
    VerificationError,
)
from verification.models import Verification

logger = logging.getLogger(__name__)
RESET_SALT = "mitnity.password-reset"


def _setting(name):
    return settings.VERIFICATION_SETTINGS[name]


def _hash(verification_id, code):
    message = f"{verification_id}:{code}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), message, hashlib.sha256).hexdigest()


def _set_new_code(verification):
    code = f"{secrets.randbelow(10**6):06d}"
    now = timezone.now()
    verification.code_hash = _hash(verification.id, code)
    verification.attempts = 0
    verification.last_sent_at = now
    verification.expires_at = now + timedelta(minutes=_setting("EXPIRY_MINUTES"))
    return code


def _deliver(verification, code):
    """Queue the message. Returns False if the queue is unreachable."""
    if verification.user_id is None:
        return True  # No such account: behave the same, send nothing.
    task = (
        send_verification_email
        if verification.verification_method == VerificationMethod.EMAIL
        else send_verification_sms
    )
    try:
        task.delay(
            to=verification.identifier,
            code=code,
            purpose=verification.get_purpose_display(),
            minutes=_setting("EXPIRY_MINUTES"),
        )
        return True
    except Exception:
        logger.exception("Could not queue verification %s", verification.id)
        return False


def start(*, user, method, purpose, identifier, request=None):
    """Returns (verification, code_sent)."""
    identifier = str(identifier)
    recent = Verification.objects.filter(
        identifier=identifier,
        purpose=purpose,
        created_at__gte=timezone.now() - timedelta(hours=1),
    )
    if recent.count() >= _setting("MAX_PER_HOUR"):
        raise RateLimitError()
    verification = Verification(
        user=user,
        verification_method=method,
        purpose=purpose,
        identifier=identifier,
        ip_address=request.META.get("REMOTE_ADDR") or None if request else None,
        user_agent=request.META.get("HTTP_USER_AGENT", "") if request else "",
    )
    code = _set_new_code(verification)
    with transaction.atomic():
        if user:
            # Only the newest code for a purpose works.
            Verification.objects.filter(
                user=user, purpose=purpose, status=VerificationStatus.PENDING
            ).update(status=VerificationStatus.CANCELLED)
        verification.save()
    return verification, _deliver(verification, code)


def _get_locked(verification_id, purposes, actor):
    try:
        verification = Verification.objects.select_for_update().get(id=verification_id)
    except Verification.DoesNotExist:
        raise InvalidCodeError()
    if purposes and verification.purpose not in purposes:
        raise InvalidCodeError()
    if verification.purpose in (
        VerificationPurpose.EMAIL_CHANGE,
        VerificationPurpose.PHONE_CHANGE,
    ) and (actor is None or actor.pk != verification.user_id):
        raise InvalidCodeError()
    if verification.status != VerificationStatus.PENDING:
        raise InvalidCodeError()
    return verification


def resend(verification_id, *, purposes=None, actor=None):
    """Returns (verification, code_sent)."""
    with transaction.atomic():
        verification = _get_locked(verification_id, purposes, actor)
        if verification.send_count >= _setting("MAX_SENDS"):
            raise RateLimitError()
        waited = (timezone.now() - verification.last_sent_at).total_seconds()
        if waited < _setting("RESEND_COOLDOWN"):
            left = int(_setting("RESEND_COOLDOWN") - waited) + 1
            raise RateLimitError(f"Please wait {left} seconds before asking again.")
        code = _set_new_code(verification)
        verification.send_count += 1
        verification.save()
    return verification, _deliver(verification, code)


def confirm(verification_id, code, *, purposes=None, actor=None):
    """Check a code. On success the effect (verify, change email...) is applied."""
    error = None
    with transaction.atomic():
        verification = _get_locked(verification_id, purposes, actor)
        if verification.is_expired:
            raise InvalidCodeError()
        if verification.attempts >= _setting("MAX_ATTEMPTS"):
            raise TooManyAttemptsError()
        matches = hmac.compare_digest(
            verification.code_hash, _hash(verification.id, code)
        )
        if matches and verification.user_id:
            _apply(verification)
            verification.status = VerificationStatus.SUCCESS
            verification.verified_at = timezone.now()
            verification.save(update_fields=["status", "verified_at"])
        else:
            verification.attempts += 1
            verification.save(update_fields=["attempts"])
            error = InvalidCodeError()
    # Raised outside the transaction, otherwise the attempt would be rolled back.
    if error:
        raise error
    return verification


def _apply(verification):
    user = verification.user
    if verification.purpose == VerificationPurpose.ACCOUNT_VERIFY:
        user.is_verified = True
        user.save(update_fields=["is_verified"])
    elif verification.purpose in (
        VerificationPurpose.EMAIL_CHANGE,
        VerificationPurpose.PHONE_CHANGE,
    ):
        field = (
            "email"
            if verification.purpose == VerificationPurpose.EMAIL_CHANGE
            else "phone"
        )
        setattr(user, field, verification.identifier)
        try:
            with transaction.atomic():
                user.save(update_fields=[field])
        except IntegrityError:
            raise VerificationError(f"This {field} is already in use.")


def make_reset_token(verification):
    return signing.dumps(str(verification.id), salt=RESET_SALT)


def reset_password(token, new_password):
    """Set a new password using the token returned after a correct reset code."""
    max_age = _setting("EXPIRY_MINUTES") * 60
    try:
        verification_id = signing.loads(token, salt=RESET_SALT, max_age=max_age)
    except signing.BadSignature:
        raise VerificationError("This reset link is invalid or has expired.")
    with transaction.atomic():
        verification = (
            Verification.objects.select_for_update()
            .filter(
                id=verification_id,
                purpose=VerificationPurpose.FORGOT_PASSWORD,
                status=VerificationStatus.SUCCESS,
                consumed_at=None,
            )
            .first()
        )
        if verification is None:
            raise VerificationError("This reset link is invalid or has expired.")
        user = User.objects.select_for_update().get(pk=verification.user_id)
        # The code also proved that they own this email or phone.
        if verification.identifier in (user.email, str(user.phone)):
            user.is_verified = True
        user.set_new_password(new_password)
        verification.consumed_at = timezone.now()
        verification.save(update_fields=["consumed_at"])
    return user
