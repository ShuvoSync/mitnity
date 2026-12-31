import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from verification.choices import (
    VerificationMethod,
    VerificationPurpose,
    VerificationStatus,
)


class Verification(models.Model):
    """
    One request to prove control of an email address or phone number.
    All rules live in verification.services; only a hash of the code is stored.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # Empty when a password reset was requested for an account that does not
    # exist. Such a row can never be verified; it only hides that fact.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="verifications",
        null=True,
        blank=True,
    )
    verification_method = models.CharField(
        max_length=10, choices=VerificationMethod.choices
    )
    purpose = models.CharField(max_length=20, choices=VerificationPurpose.choices)
    identifier = models.CharField(
        max_length=255, help_text="Email or phone the code is sent to"
    )
    status = models.CharField(
        max_length=10,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )
    code_hash = models.CharField(max_length=64)
    attempts = models.PositiveSmallIntegerField(default=0)
    send_count = models.PositiveSmallIntegerField(default=1)
    last_sent_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    verified_at = models.DateTimeField(null=True, blank=True)
    # Set when a password reset has been used, so it cannot be used twice.
    consumed_at = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["identifier", "purpose", "created_at"])]

    def __str__(self):
        return f"{self.identifier} - {self.get_purpose_display()} ({self.status})"

    @property
    def is_verified(self):
        return self.status == VerificationStatus.SUCCESS

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at
