"""What other apps may ask of accounts. They call these, not the models."""

from django.db import transaction

from accounts.models import EventQuota


def lock_event_limit(user):
    """How many active events this user may have.

    Call inside a transaction: the row stays locked until it ends, so two
    requests at the same moment cannot both take the last slot.
    """
    EventQuota.objects.get_or_create(user=user)
    return EventQuota.objects.select_for_update().get(user=user).standard_event_limit


def count_new_event(user):
    """Statistics only. The limit counts active events."""
    EventQuota.objects.get(user=user).increment_standard()


def uncount_event(user):
    quota = EventQuota.objects.filter(user=user).first()
    if quota:
        quota.decrement_standard()


@transaction.atomic
def delete_account(user):
    """Remove everything personal and close the account for good.

    The empty user row stays, because old events and payment records point to
    it. The email and phone become free for a new account.
    """
    from events.services import forget_owner

    # Same lock as create_event, so no event can appear while we check.
    lock_event_limit(user)
    forget_owner(user)
    profile = getattr(user, "profile", None)
    if profile:
        picture = profile.profile_picture
        if picture:
            storage, name = picture.storage, picture.name
            transaction.on_commit(lambda: storage.delete(name))
        profile.delete()
    user.verifications.all().delete()
    user.email = None
    user.phone = None
    user.is_active = False
    user.is_verified = False
    user.is_staff = False
    user.is_superuser = False
    user.last_login = None
    user.groups.clear()
    user.user_permissions.clear()
    user.set_new_password(None)  # Also ends every login, and saves
