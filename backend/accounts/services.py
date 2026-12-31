"""What other apps may ask of accounts. They call these, not the models."""
from accounts.models import EventQuota


def use_event_slot(user):
    """Count one new event. Returns False if the limit is reached.

    Call inside a transaction: the row stays locked until it ends, so two
    requests at the same moment cannot both take the last slot.
    """
    EventQuota.objects.get_or_create(user=user)
    quota = EventQuota.objects.select_for_update().get(user=user)
    if quota.total_standard_created >= quota.standard_event_limit:
        return False
    quota.increment_standard()
    return True


def release_event_slot(user):
    """Give a slot back. Call inside a transaction."""
    quota = EventQuota.objects.select_for_update().filter(user=user).first()
    if quota:
        quota.decrement_standard()
