"""Work that starts by the clock. The celery_beat container runs it."""

from .features import FEATURES

CELERY_BEAT_SCHEDULE = {
    # Always on, so refunds finish even if payments is switched off.
    "retry-refunds": {"task": "payments.tasks.retry_refunds", "schedule": 60 * 60},
}

if FEATURES["events"]:
    CELERY_BEAT_SCHEDULE |= {
        "update-places": {"task": "events.tasks.update_places", "schedule": 5 * 60},
        "send-reminders": {"task": "events.tasks.send_reminders", "schedule": 10 * 60},
    }
