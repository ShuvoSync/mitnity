from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.utils import timezone
from phonenumber_field.modelfields import PhoneNumberField
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from accounts.choices import (
    CountryChoices,
    GenderChoices,
)
from django.core.validators import MinValueValidator, MaxValueValidator
from .utils.validators import normalize_phone
from .utils.constants import DEFAULT_NOTIFICATION_PREFS
import copy
import uuid
def get_default_notification_prefs():
    return copy.deepcopy(DEFAULT_NOTIFICATION_PREFS)
# Create your models here.
class UserManager(BaseUserManager):
    def find(self, email=None, phone=None):
        """Find a user by email (any letter case) or phone, or return None."""
        if email:
            return self.filter(email__iexact=email).first()
        if phone:
            return self.filter(phone=phone).first()
        return None
    def create_user(self, email=None, phone=None, password=None, **extra_fields):
        country = extra_fields.get("country", "BD")
        if not email and not phone:
            raise ValueError(_("Either Email or Phone must be set"))
        if phone and email:
            raise ValueError(_("Only one of Email or Phone should be provided"))
        if email:
            email = self.normalize_email(email).lower()
        if phone:
            phone = normalize_phone(phone, country)
        user = self.model(email=email, phone=phone, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    def create_superuser(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_("Superuser must have an email"))
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_verified", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Superuser must have is_staff=True."))
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(_("Superuser must have is_superuser=True."))
        return self.create_user(email=email, password=password, **extra_fields)
class User(AbstractBaseUser, PermissionsMixin):
    username = None
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    country = models.CharField(
        _("country"),
        max_length=2,
        choices=CountryChoices.choices,
        default=CountryChoices.BD,
    )
    email = models.EmailField(
        _("email address"),
        unique=True,
        blank=True,
        null=True,
        help_text=_("Required if phone is not provided"),
    )
    phone = PhoneNumberField(
        _("phone number"),
        blank=True,
        null=True,
        unique=True,
        region=None,
        help_text=_("Format: +8801712345678"),
    )
    # Status Flags
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_verified = models.BooleanField(_("verified"), default=False)
    has_agency = models.BooleanField(default=False)
    is_pro = models.BooleanField(default=False)
    is_social_account = models.BooleanField(default=False)
    has_password = models.BooleanField(default=True)
    # Timestamps
    date_joined = models.DateTimeField(default=timezone.now)
    last_login = models.DateTimeField(null=True, blank=True)
    objects = UserManager()
    USERNAME_FIELD = "email"
    class Meta:
        verbose_name = _("user")
        verbose_name_plural = _("users")
        ordering = ["-date_joined"]
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["phone"]),
            models.Index(fields=["country"]),
        ]
    def __str__(self):
        return self.email or str(self.phone)
    def get_username(self):
        return self.email or str(self.phone)
    def set_new_password(self, raw_password):
        """Change the password and end every existing login."""
        from rest_framework_simplejwt.token_blacklist.models import (
            BlacklistedToken,
            OutstandingToken,
        )
        self.set_password(raw_password)
        self.save()
        for token in OutstandingToken.objects.filter(user=self):
            BlacklistedToken.objects.get_or_create(token=token)
    def clean(self):
        if not self.email and not self.phone:
            raise ValidationError(_("Either email or phone must be set"))
class UserProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="profile", verbose_name=_("user")
    )
    # Personal Info
    first_name = models.CharField(_("first name"), max_length=30, blank=True)
    last_name = models.CharField(_("last name"), max_length=30, blank=True)
    bio = models.TextField(_("bio"), blank=True)
    gender = models.CharField(
        _("gender"),
        max_length=10,
        choices=GenderChoices.choices,
        blank=True,
        null=True,
        default=None,
    )
    age = models.PositiveIntegerField(
        _("age"),
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(120)],
        default=1,
        help_text=_("Age in years"),
    )
    # Media
    profile_picture = models.ImageField(
        _("profile picture"), upload_to="profiles/%Y/%m/", blank=True, null=True
    )
    # Communication
    receive_marketing = models.BooleanField(_("receive marketing"), default=True)
    notification_prefs = models.JSONField(
        default=get_default_notification_prefs, blank=True
    )
    class Meta:
        verbose_name = _("user profile")
        verbose_name_plural = _("user profiles")
    def __str__(self):
        name = f"{self.first_name} {self.last_name}".strip()
        return name or str(self.user)
    def _get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()    
class EventQuota(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="quota", verbose_name=_("user")
    )
    # Limits
    standard_event_limit = models.PositiveIntegerField(default=3)
    custom_domain_event_limit = models.PositiveIntegerField(default=0)
    # Tracking
    total_standard_created = models.PositiveIntegerField(default=0)
    total_custom_created = models.PositiveIntegerField(default=0)
    last_standard_created = models.DateTimeField(null=True, blank=True)
    last_custom_created = models.DateTimeField(null=True, blank=True)
    total_event_joined = models.PositiveIntegerField(default=0)
    class Meta:
        verbose_name = _("event quota")
        verbose_name_plural = _("event quotas")
    def __str__(self):
        return f"Quota for {self.user}"
    def clean(self):
        if self.standard_event_limit < 0 or self.custom_domain_event_limit < 0:
            raise ValidationError(_("Quota limits cannot be negative"))
    # Increment
    def increment_standard(self):
        self.refresh_from_db()
        self.total_standard_created = models.F("total_standard_created") + 1
        self.last_standard_created = timezone.now()
        self.save(update_fields=["total_standard_created", "last_standard_created"])
    def increment_custom(self):
        self.refresh_from_db()
        self.total_custom_created = models.F("total_custom_created") + 1
        self.last_custom_created = timezone.now()
        self.save(update_fields=["total_custom_created", "last_custom_created"])
    # Decrement
    def decrement_standard(self):
        self.refresh_from_db()
        if self.total_standard_created > 0:
            self.total_standard_created = models.F("total_standard_created") - 1
            self.save(update_fields=["total_standard_created"])
    def decrement_custom(self):
        self.refresh_from_db()
        if self.total_custom_created > 0:
            self.total_custom_created = models.F("total_custom_created") - 1
            self.save(update_fields=["total_custom_created"])
