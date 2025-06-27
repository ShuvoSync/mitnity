from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
import uuid
from verification.choices import VerificationStatus, VerificationMethod, VerificationPurpose




# Create your models here.
class Verification(models.Model):
    """
    Verification model for tracking verification requests.
    Actual code handling is done by CodeManager.
    Historical attempt data is stored here for analytics and security monitoring.
    """
    # Primary key as UUID for security
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Optional user field for non-authenticated verifications
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name="verifications",
        db_index=True,
        null=True,  # Allow null for non-authenticated verifications
        blank=True
    )
    
    # Required fields
    verification_method = models.CharField(
        max_length=10, 
        choices=VerificationMethod.choices,
        db_index=True
    )
    purpose = models.CharField(
        max_length=20,
        choices=VerificationPurpose.choices,
        default=VerificationPurpose.ACCOUNT_VERIFY,
        db_index=True
    )
    identifier = models.CharField(
        max_length=255,
        help_text="Email/phone used for verification",
        db_index=True
    )
    status = models.CharField(
        max_length=10,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
        db_index=True
    )

    # Status fields
    is_verified = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    # Historical attempt tracking (for analytics and security)
    total_attempts = models.PositiveIntegerField(
        default=0,
        help_text="Total number of verification attempts made"
    )
    max_attempts = models.PositiveIntegerField(
        default=10,  # Can be overridden in settings
        help_text="Maximum number of verification attempts allowed"
    )
    last_attempt_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of the last verification attempt"
    )
    codes_generated = models.PositiveIntegerField(
        default=0,
        help_text="Number of different codes generated due to time window expiry"
    )
    extra_data = models.JSONField(
        default=dict,
        help_text="Stores all verification data including attempts, input data, etc."
    )

    # Security tracking fields
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    device_fingerprint = models.CharField(max_length=64, null=True, blank=True, help_text="SHA256 hash of device identifiers")

    # Extra data for non-authenticated verifications
    extra_data = models.JSONField(
        null=True,
        blank=True,
        help_text="Additional data needed for verification (e.g., temporary password hash)"
    )

    class Meta:
        ordering = ['-created_at']

    def record_attempt_data(self, code, data=None, request=None):
        """
        Record detailed attempt data including input, IP, etc.
        """
        # Initialize extra_data structure if needed
        if not self.extra_data:
            self.extra_data = {
                'attempts': [],
                'input_history': []
            }
        
        # Record attempt data
        attempt_data = {
            'timestamp': timezone.now().isoformat(),
            'code': code,
            'data': data or {},
            'successful': False
        }

        # Add request-specific data if available
        if request:
            attempt_data.update({
                'ip_address': self._get_client_ip(request),
                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                'headers': dict(request.META)
            })

        # Add to attempts list in extra_data
        self.extra_data['attempts'].append(attempt_data)

        # Update total attempts
        self.total_attempts += 1
        self.last_attempt_at = timezone.now()

        # Check if max attempts reached
        if self.total_attempts >= self.max_attempts:
            self.status = VerificationStatus.FAILED

        # Determine which fields to update
        update_fields = ['extra_data', 'total_attempts', 'last_attempt_at']
        if not self.has_attempts_left:
            update_fields.append('status')

        self.save(update_fields=update_fields)
        return attempt_data

    def mark_attempt_successful(self):
        """Mark the last attempt as successful"""
        if self.extra_data and 'attempts' in self.extra_data:
            attempts = self.extra_data['attempts']
            if attempts:
                attempts[-1]['successful'] = True
                self.save(update_fields=['extra_data'])

    @property
    def is_expired(self):
        """Check if verification is expired"""
        return timezone.now() > self.expires_at

    @property
    def is_active(self):
        """Check if verification is active"""
        return (
            not self.is_verified and
            not self.is_expired and
            self.status == VerificationStatus.PENDING
        )

    @property
    def has_attempts_left(self):
        """Check if verification has attempts left"""
        return self.total_attempts < self.max_attempts

    @property
    def attempts_left(self):
        """Get number of attempts left"""
        return max(0, self.max_attempts - self.total_attempts)

    def get_attempt_summary(self):
        """Get summary of verification attempts"""
        if not self.extra_data or 'attempts' not in self.extra_data:
            return {}
            
        attempts = self.extra_data['attempts']
        return {
            'total_attempts': self.total_attempts,
            'successful_attempts': sum(1 for a in attempts if a.get('successful')),
            'last_attempt': attempts[-1] if attempts else None,
            'unique_ips': len(set(a.get('ip_address') for a in attempts if a.get('ip_address'))),
            'input_history': self.extra_data.get('input_history', [])
        }

    def clean(self):
        """Validate model fields"""
        if self.verification_method == VerificationMethod.EMAIL:
            if not self.identifier:
                raise ValidationError("Email address is required")
            if self.user and self.purpose in [VerificationPurpose.EMAIL_CHANGE, VerificationPurpose.ADD_EMAIL]:
                if self.user.__class__.objects.filter(email=self.identifier).exclude(id=self.user.id).exists():
                    raise ValidationError("This email is already in use")
                
        elif self.verification_method == VerificationMethod.SMS:
            if not self.identifier:
                raise ValidationError("Phone number is required")
            if self.user and self.purpose in [VerificationPurpose.PHONE_CHANGE, VerificationPurpose.ADD_PHONE]:
                if self.user.__class__.objects.filter(phone=self.identifier).exclude(id=self.user.id).exists():
                    raise ValidationError("This phone number is already in use")

        # Purpose-specific validations
        if self.purpose == VerificationPurpose.FORGOT_PASSWORD:
            if self.user is not None:
                raise ValidationError("Forgot password verification should not have a user assigned")
        elif self.purpose == VerificationPurpose.ACCOUNT_VERIFY:
            if self.user is None:
                raise ValidationError("Account verification requires a user")
        elif self.expires_at < timezone.now():
            raise ValidationError("Verification has expired")
        

    def _get_client_ip(self, request):
        """Get client IP from request"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0]
        return request.META.get('REMOTE_ADDR')

    def __str__(self):
        return f"{self.identifier} - {self.get_purpose_display()} ({self.status})"
