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


def new_order_code():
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

    class Category(models.TextChoices):
        ARTS = "arts", "Arts and culture"
        BUSINESS = "business", "Business"
        COMMUNITY = "community", "Community"
        EDUCATION = "education", "Education"
        FAMILY = "family", "Family"
        FOOD = "food", "Food and drink"
        HEALTH = "health", "Health and wellness"
        MUSIC = "music", "Music"
        RELIGION = "religion", "Religion"
        SPORTS = "sports", "Sports"
        TECH = "tech", "Technology"
        OTHER = "other", "Other"

    class Format(models.TextChoices):
        IN_PERSON = "in_person", "In person"
        ONLINE = "online", "Online"

    class Visibility(models.TextChoices):
        UNLISTED = "unlisted", "Only people with the link"
        PUBLIC = "public", "Shown in search"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="events"
    )
    title = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, editable=False)
    description = models.TextField(max_length=10000, blank=True)
    category = models.CharField(
        max_length=10, choices=Category.choices, default=Category.OTHER
    )
    format = models.CharField(
        max_length=10, choices=Format.choices, default=Format.IN_PERSON
    )
    visibility = models.CharField(
        max_length=10, choices=Visibility.choices, default=Visibility.UNLISTED
    )
    venue = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    # Only guests with a ticket may see this
    online_url = models.URLField(max_length=500, blank=True)
    cover_image = models.ImageField(upload_to="events/%Y/%m/", null=True, blank=True)
    timezone = models.CharField(
        max_length=64, default="Asia/Dhaka", validators=[validate_timezone]
    )
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    capacity = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="For all ticket types together. Empty means no limit",
    )
    currency = models.CharField(max_length=3, choices=Currency.choices, blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.DRAFT
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-starts_at"]
        indexes = [models.Index(fields=["status", "visibility", "starts_at"])]
        constraints = [
            models.CheckConstraint(
                condition=Q(ends_at__gt=F("starts_at")), name="event_ends_after_start"
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def has_ended(self):
        return timezone.now() >= self.ends_at

    @property
    def local_start(self):
        return self.in_local_time(self.starts_at)

    def in_local_time(self, time):
        """For showing only. Without a time zone in it, because templates would
        otherwise change it to the time zone of the server."""
        zone = zoneinfo.ZoneInfo(self.timezone)
        return time and time.astimezone(zone).replace(tzinfo=None)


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


class TicketType(models.Model):
    """For example Regular, VIP or Early Bird."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(
        Event, on_delete=models.CASCADE, related_name="ticket_types"
    )
    name = models.CharField(max_length=60)
    description = models.CharField(max_length=300, blank=True)
    price = models.DecimalField(
        max_digits=8, decimal_places=2, default=0, help_text="0 means free"
    )
    places = models.PositiveIntegerField(
        null=True, blank=True, help_text="Empty means no limit"
    )
    sales_start = models.DateTimeField(null=True, blank=True)
    sales_end = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["price", "created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["event", "name"], name="one_ticket_type_per_name"
            )
        ]

    def __str__(self):
        return f"{self.name} - {self.event}"

    @property
    def on_sale(self) -> bool:
        now = timezone.now()
        started = self.sales_start is None or self.sales_start <= now
        return started and (self.sales_end is None or now < self.sales_end)


class Order(models.Model):
    """What one person asked for in one go: one or more tickets.

    The code is secret. It is only sent to the email address, so whoever has it
    has proven that the address is theirs.
    """

    class Status(models.TextChoices):
        NEW = "new", "Email not confirmed"  # keeps no place
        WAITING = "waiting", "On the waiting list"
        PAYING = "paying", "Waiting for payment"  # places kept until reserved_until
        CONFIRMED = "confirmed", "Confirmed"  # has tickets
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="orders")
    code = models.CharField(
        max_length=64, unique=True, default=new_order_code, editable=False
    )
    name = models.CharField(max_length=100)
    email = models.EmailField()
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.NEW
    )
    waitlist = models.BooleanField(
        default=False, help_text="Join the waiting list if there is no place"
    )
    requested_at = models.DateTimeField(default=timezone.now)
    waiting_since = models.DateTimeField(null=True, blank=True)
    reserved_until = models.DateTimeField(null=True, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    # Empty means that the last email still has to be sent
    email_sent_at = models.DateTimeField(null=True, blank=True)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["event", "status"])]
        constraints = [
            models.UniqueConstraint(
                fields=["event", "email"],
                condition=Q(status="new"),
                name="one_new_order_per_email",
            )
        ]

    def __str__(self):
        return f"{self.name} - {self.event} ({self.status})"

    @property
    def total(self):
        return sum((item.unit_price * item.quantity for item in self.items.all()), 0)

    @property
    def is_paid(self):
        return self.total > 0


class OrderItem(models.Model):
    """The price is copied, so a later change does not affect this order."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    ticket_type = models.ForeignKey(
        TicketType, on_delete=models.RESTRICT, related_name="order_items"
    )
    quantity = models.PositiveSmallIntegerField()
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["order", "ticket_type"], name="one_item_per_ticket_type"
            )
        ]

    def __str__(self):
        return f"{self.quantity} x {self.ticket_type.name}"


class Registration(models.Model):
    """One ticket. It exists only after the order is confirmed (and paid)."""

    class Status(models.TextChoices):
        JOINED = "joined", "Joined"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(
        Event, on_delete=models.CASCADE, related_name="registrations"
    )
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="tickets")
    ticket_type = models.ForeignKey(
        TicketType, on_delete=models.RESTRICT, related_name="tickets"
    )
    name = models.CharField(max_length=100)
    email = models.EmailField()
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.JOINED
    )
    # This is what the QR code contains
    ticket_code = models.CharField(
        max_length=64, unique=True, default=new_ticket_code, editable=False
    )
    checked_in_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["event", "status"])]

    def __str__(self):
        return f"{self.name} - {self.event}"
