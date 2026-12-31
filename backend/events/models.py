import secrets
import uuid
import zoneinfo
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


def new_ticket_code():
    return secrets.token_urlsafe(24)


def validate_timezone(value):
    if value not in zoneinfo.available_timezones():
        raise ValidationError("Unknown time zone.")


class Currency(models.TextChoices):
    """Only currencies with two decimals; payments counts in cents."""
    AED = "AED", "UAE dirham"
    BDT = "BDT", "Bangladeshi taka"
    CAD = "CAD", "Canadian dollar"
    EUR = "EUR", "Euro"
    GBP = "GBP", "British pound"
    INR = "INR", "Indian rupee"
    PKR = "PKR", "Pakistani rupee"
    USD = "USD", "US dollar"


class Event(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        CANCELLED = "cancelled", "Cancelled"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="events"
    )
    title = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, editable=False)
    description = models.TextField(max_length=10000, blank=True)
    venue = models.CharField(max_length=255, blank=True)
    cover_image = models.ImageField(upload_to="events/%Y/%m/", null=True, blank=True)
    timezone = models.CharField(
        max_length=64, default="Asia/Dhaka", validators=[validate_timezone]
    )
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    capacity = models.PositiveIntegerField(
        null=True, blank=True, help_text="Empty means no limit"
    )
    price = models.DecimalField(
        max_digits=8, decimal_places=2, default=0, help_text="0 means free"
    )
    currency = models.CharField(max_length=3, choices=Currency.choices, blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.DRAFT
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-starts_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(ends_at__gt=F("starts_at")), name="event_ends_after_start"
            ),
            models.CheckConstraint(
                condition=Q(price=0) | (Q(price__gt=0) & ~Q(currency="")),
                name="paid_event_has_currency",
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def has_ended(self):
        return timezone.now() >= self.ends_at

    @property
    def is_paid(self):
        return self.price > 0

    @property
    def local_start(self):
        return self.in_local_time(self.starts_at)

    def in_local_time(self, time):
        return time and time.astimezone(zoneinfo.ZoneInfo(self.timezone))


class EventHelper(models.Model):
    """Someone who may check guests in. Works for the account with this email."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="helpers")
    email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["event", "email"], name="one_helper_per_email"
            )
        ]

    def __str__(self):
        return f"{self.email} - {self.event}"


class Registration(models.Model):
    """One guest at one event. The ticket code is what the QR code contains."""
    class Status(models.TextChoices):
        JOINED = "joined", "Joined"
        PENDING = "pending", "Waiting for payment"
        WAITING = "waiting", "On the waiting list"
        CANCELLED = "cancelled", "Cancelled"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(
        Event, on_delete=models.CASCADE, related_name="registrations"
    )
    name = models.CharField(max_length=100)
    email = models.EmailField()
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.JOINED
    )
    ticket_code = models.CharField(
        max_length=64, unique=True, default=new_ticket_code, editable=False
    )
    # When the last ticket or payment link was emailed
    ticket_sent_at = models.DateTimeField(null=True, blank=True)
    # An unpaid place is kept until this time
    reserved_until = models.DateTimeField(null=True, blank=True)
    waiting_since = models.DateTimeField(null=True, blank=True)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["event", "email"], name="one_registration_per_email"
            )
        ]

    def __str__(self):
        return f"{self.name} - {self.event}"

    @property
    def has_place(self):
        if self.status == self.Status.PENDING:
            return self.reserved_until > timezone.now()
        return self.status == self.Status.JOINED
