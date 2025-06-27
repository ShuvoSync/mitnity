from django.utils.translation import gettext_lazy as _

DEFAULT_NOTIFICATION_PREFS = {
    "email": {"event_updates": True, "promotions": True, "security": True},
    "sms": {"event_reminders": False, "urgent": True},
    "push": {"messages": True, "ticket_updates": True},
}

VERIFICATION_EXPIRY_MINUTES = 10  # Verification code expiry time in minutes
