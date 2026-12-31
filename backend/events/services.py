"""
All event rules. Views only read the request and call these functions.

    Organizer: create_event, update_event, publish, cancel_event, delete_event,
               add_helper
    At the door (organizer and helpers): check_in
    Guest:     join, join_waitlist, cancel_registration
    Payments:  lock_event, hold_for_payment, confirm_paid, send_ticket
    Timed:     update_places, send_reminders (started by events/tasks.py)

Two rules keep this safe when many people act at once:
    - lock the event first, before any guest or payment row
    - send emails only after the transaction has ended
"""

import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone
from django.utils.text import slugify

from accounts.services import release_event_slot, use_event_slot
from core.queue import queue_task
from events.exceptions import (
    AlreadyCheckedInError,
    EventClosedError,
    EventError,
    EventFullError,
    EventLimitError,
    EventNotFullError,
    InvalidTicketError,
    TicketNotSentError,
)
from events.models import Event, EventHelper, Registration, new_ticket_code
from events.tasks import (
    send_cancellation_email,
    send_change_email,
    send_payment_email,
    send_reminder_email,
    send_ticket_email,
    send_waitlist_email,
)

logger = logging.getLogger(__name__)
Status = Registration.Status

RESEND_AFTER = timedelta(minutes=5)
REMIND_BEFORE = timedelta(hours=24)
MAX_HELPERS = 20
# How long a place is kept while we wait for the money
PAY_TIME = timedelta(hours=1)
PAY_TIME_FROM_WAITLIST = timedelta(hours=24)
PAY_TIME_FROM_WAITLIST_LATE = timedelta(hours=2)  # event is less than 2 days away
# Guests are emailed when one of these changes
IMPORTANT_FIELDS = ("starts_at", "ends_at", "timezone", "venue")


# Who may see an event


def events_managed_by(user):
    """Events the user owns. The rule for everything except the door."""
    return Event.objects.filter(owner=user)


def events_helped_by(user):
    """Events where the user's own, proven email was added as a helper."""
    if not user.email or not user.is_verified:
        return Event.objects.none()
    return Event.objects.filter(
        pk__in=EventHelper.objects.filter(email=user.email).values("event")
    )


def events_open_at_door_to(user):
    """Owner or helper: may see the guest list and check guests in."""
    return Event.objects.filter(
        Q(pk__in=events_managed_by(user).values("pk"))
        | Q(pk__in=events_helped_by(user).values("pk"))
    )


# Shared steps


def lock_event(event_id):
    return Event.objects.select_for_update().get(pk=event_id)


def _places_taken(event):
    """Guests with a ticket, plus places kept for someone who is paying."""
    return event.registrations.filter(
        Q(status=Status.JOINED)
        | Q(status=Status.PENDING, reserved_until__gt=timezone.now())
    ).count()


def _has_free_place(event):
    return event.capacity is None or _places_taken(event) < event.capacity


def _is_full(event):
    """Also full while people wait: a free place belongs to them first."""
    if event.capacity is None:
        return False
    return (
        not _has_free_place(event)
        or event.registrations.filter(status=Status.WAITING).exists()
    )


def _check_open(event):
    if event.status != Event.Status.PUBLISHED or event.has_ended:
        raise EventClosedError()
    if event.is_paid and not settings.FEATURES["payments"]:
        raise EventClosedError("Paid tickets are not available right now.")


def _give_place(registration, pay_time):
    """A free event gives the ticket now. A paid one keeps a place for a while."""
    now = timezone.now()
    if registration.event.is_paid:
        registration.status = Status.PENDING
        registration.reserved_until = now + pay_time
    else:
        registration.status = Status.JOINED
        registration.reserved_until = None
    registration.ticket_sent_at = now
    registration.reminder_sent_at = None


def _send_place(registration):
    """Email the ticket or the payment link. Call after the transaction."""
    task = (
        send_payment_email
        if registration.status == Status.PENDING
        else send_ticket_email
    )
    if queue_task(task, registration_id=str(registration.id)):
        return True
    # Lets the guest, or update_places(), try again.
    Registration.objects.filter(pk=registration.pk).update(ticket_sent_at=None)
    return False


def _offer_free_places(event):
    """Give free places to the waiting list, oldest first.

    Call with the event locked, then pass the result to _send_place().
    """
    try:
        _check_open(event)
    except EventClosedError:
        return []
    waiting = event.registrations.filter(status=Status.WAITING).order_by(
        "waiting_since", "created_at"
    )
    if event.capacity is not None:
        waiting = waiting[: max(event.capacity - _places_taken(event), 0)]
    soon = event.starts_at - timezone.now() < timedelta(days=2)
    pay_time = PAY_TIME_FROM_WAITLIST_LATE if soon else PAY_TIME_FROM_WAITLIST
    offered = list(waiting)
    for registration in offered:
        registration.event = event
        _give_place(registration, pay_time)
        registration.save()
    return offered


# Organizer


@transaction.atomic
def create_event(owner, **data):
    if not use_event_slot(owner):
        raise EventLimitError()
    slug = f"{slugify(data['title'])[:120] or 'event'}-{secrets.token_hex(4)}"
    event = Event.objects.create(owner=owner, slug=slug, **data)
    logger.info("Event %s created", event.id)
    return event


def update_event(event, **data):
    with transaction.atomic():
        event = lock_event(event.pk)
        if event.status == Event.Status.CANCELLED:
            raise EventError("A cancelled event cannot be changed.")
        capacity = data.get("capacity")
        if capacity is not None and capacity < _places_taken(event):
            raise EventError("More guests than this have already joined.")
        old = {field: getattr(event, field) for field in data}
        changed = {field for field, value in data.items() if old[field] != value}
        if (
            changed & {"price", "currency"}
            and event.registrations.exclude(status=Status.CANCELLED).exists()
        ):
            raise EventError("The price cannot change after guests have joined.")
        for field in changed:
            setattr(event, field, data[field])
        event.save()

        guests = []
        if event.status == Event.Status.PUBLISHED and not event.has_ended:
            joined = event.registrations.filter(status=Status.JOINED)
            if changed & set(IMPORTANT_FIELDS):
                guests = list(joined.values_list("id", flat=True))
            if "starts_at" in changed:
                joined.update(reminder_sent_at=None)
        offered = _offer_free_places(event)
    for guest_id in guests:
        queue_task(send_change_email, registration_id=str(guest_id))
    for registration in offered:
        _send_place(registration)
    return event


@transaction.atomic
def publish(event):
    event = lock_event(event.pk)
    if event.status != Event.Status.DRAFT:
        raise EventError("Only a draft can be published.")
    if event.has_ended:
        raise EventError("This event has already ended.")
    if event.is_paid and not settings.FEATURES["payments"]:
        raise EventError("Paid tickets are not available right now.")
    event.status = Event.Status.PUBLISHED
    event.save(update_fields=["status", "updated_at"])
    logger.info("Event %s published", event.id)
    return event


def cancel_event(event):
    """Close the event, tell everyone and give all money back."""
    from payments.services import mark_for_refund, send_refunds

    with transaction.atomic():
        event = lock_event(event.pk)
        if event.status != Event.Status.PUBLISHED or event.has_ended:
            raise EventError(
                "Only a published event that has not ended can be cancelled."
            )
        event.status = Event.Status.CANCELLED
        event.save(update_fields=["status", "updated_at"])
        guests = list(
            event.registrations.exclude(status=Status.CANCELLED).values_list(
                "id", flat=True
            )
        )
        refunds = mark_for_refund(guests)
    logger.info("Event %s cancelled, telling %s guests", event.id, len(guests))
    send_refunds(refunds)
    for guest_id in guests:
        queue_task(send_cancellation_email, registration_id=str(guest_id))
    return event


@transaction.atomic
def delete_event(event):
    event = lock_event(event.pk)
    if event.status != Event.Status.DRAFT:
        raise EventError("Only a draft can be deleted. Cancel this event instead.")
    release_event_slot(event.owner)
    event.delete()


@transaction.atomic
def add_helper(event, email):
    """Says nothing about whether an account with this email exists."""
    event = lock_event(event.pk)
    helper = event.helpers.filter(email=email).first()
    if helper:
        return helper
    if event.helpers.count() >= MAX_HELPERS:
        raise EventError(f"An event can have at most {MAX_HELPERS} helpers.")
    return EventHelper.objects.create(event=event, email=email)


# At the door


@transaction.atomic
def check_in(event, *, ticket_code=None, guest_id=None):
    """By QR code, or by guest ID for someone found by name on the list."""
    who = {"ticket_code": ticket_code} if ticket_code else {"id": guest_id}
    registration = (
        Registration.objects.select_for_update()
        .filter(event=event, status=Status.JOINED, **who)
        .first()
    )
    if registration is None:
        raise InvalidTicketError()
    if event.status != Event.Status.PUBLISHED:
        raise EventClosedError()
    if registration.checked_in_at:
        raise AlreadyCheckedInError()
    registration.checked_in_at = timezone.now()
    registration.save(update_fields=["checked_in_at"])
    return registration


# Guest


def _start_again(event, registration, name, email):
    """A new row, or the guest's old row with a new code."""
    if registration is None:
        registration = Registration(event=event, email=email)
    else:
        # The old ticket or payment link stays invalid.
        registration.ticket_code = new_ticket_code()
    registration.event = event
    registration.name = name
    return registration


def join(event, *, name, email):
    """
    Add a guest and email the ticket, or the payment link for a paid event.

    The caller learns nothing about whether the email had already joined, and
    the ticket goes only to that inbox, so nobody can take another's ticket.
    """
    with transaction.atomic():
        event = lock_event(event.pk)
        _check_open(event)
        registration = event.registrations.filter(email=email).first()
        if registration and registration.has_place:
            sent_at = registration.ticket_sent_at
            if sent_at and timezone.now() - sent_at < RESEND_AFTER:
                return registration
            registration.ticket_sent_at = timezone.now()
        else:
            if _is_full(event):
                raise EventFullError()
            registration = _start_again(event, registration, name, email)
            _give_place(registration, PAY_TIME)
        registration.save()
    if not _send_place(registration):
        raise TicketNotSentError()
    return registration


def join_waitlist(event, *, name, email):
    """Wait for a place. Like join(), it does not reveal who has joined."""
    with transaction.atomic():
        event = lock_event(event.pk)
        _check_open(event)
        if not _is_full(event):
            raise EventNotFullError()
        registration = event.registrations.filter(email=email).first()
        if registration and (
            registration.has_place or registration.status == Status.WAITING
        ):
            return registration
        registration = _start_again(event, registration, name, email)
        registration.status = Status.WAITING
        registration.waiting_since = timezone.now()
        registration.reserved_until = None
        registration.save()
    # If this email fails they are still on the list, so it is not an error.
    queue_task(send_waitlist_email, registration_id=str(registration.id))
    return registration


def cancel_registration(ticket_code):
    """Give up a ticket, a kept place or a waiting list spot.

    Money goes back in full, and the next person waiting gets the place.
    """
    from payments.services import mark_for_refund, send_refunds

    found = Registration.objects.filter(ticket_code=ticket_code).first()
    if found is None:
        raise InvalidTicketError()
    with transaction.atomic():
        event = lock_event(found.event_id)
        registration = (
            Registration.objects.select_for_update()
            .filter(ticket_code=ticket_code)
            .exclude(status=Status.CANCELLED)
            .first()
        )
        if registration is None:
            raise InvalidTicketError()
        if registration.checked_in_at:
            raise AlreadyCheckedInError()
        if (
            event.is_paid
            and registration.status == Status.JOINED
            and timezone.now() >= event.starts_at
        ):
            raise EventClosedError(
                "This event has started, so the ticket cannot be refunded."
            )
        registration.status = Status.CANCELLED
        registration.save(update_fields=["status"])
        refunds = mark_for_refund([registration.pk])
        offered = _offer_free_places(event)
    send_refunds(refunds)
    for other in offered:
        _send_place(other)
    return registration


# Used by payments


def hold_for_payment(ticket_code, minutes):
    """Keep the place at least this long. Returns the registration."""
    found = Registration.objects.filter(ticket_code=ticket_code).first()
    if found is None:
        raise InvalidTicketError()
    with transaction.atomic():
        event = lock_event(found.event_id)
        _check_open(event)
        registration = Registration.objects.select_for_update().get(pk=found.pk)
        if registration.ticket_code != ticket_code or not (
            registration.status == Status.PENDING and registration.has_place
        ):
            raise InvalidTicketError(
                "This payment link has expired or was already used."
            )
        registration.reserved_until = max(
            registration.reserved_until, timezone.now() + timedelta(minutes=minutes)
        )
        registration.save(update_fields=["reserved_until"])
        registration.event = event
    return registration


def confirm_paid(event, registration_id):
    """The money arrived. Returns False if it must be given back.

    Call with the event locked. A payment can arrive late, so the place may be
    gone, or the guest may have paid twice.
    """
    registration = Registration.objects.select_for_update().get(pk=registration_id)
    if event.status != Event.Status.PUBLISHED or event.has_ended:
        return False
    if registration.status == Status.JOINED:
        return False
    if not registration.has_place and not _has_free_place(event):
        return False
    registration.status = Status.JOINED
    registration.reserved_until = None
    registration.ticket_sent_at = timezone.now()
    registration.reminder_sent_at = None
    registration.save()
    return True


def send_ticket(registration_id):
    return _send_place(Registration.objects.get(pk=registration_id))


# Timed work


def update_places():
    """Free places that were not paid for, fill them, and resend failed emails."""
    now = timezone.now()
    open_events = Event.objects.filter(
        status=Event.Status.PUBLISHED, ends_at__gt=now
    )
    unpaid = Q(status=Status.PENDING, reserved_until__lte=now)
    to_check = Registration.objects.filter(
        unpaid | Q(status=Status.WAITING), event__in=open_events
    )
    for event_id in set(to_check.values_list("event_id", flat=True)):
        with transaction.atomic():
            event = lock_event(event_id)
            event.registrations.filter(unpaid).update(status=Status.CANCELLED)
            offered = _offer_free_places(event)
        for registration in offered:
            _send_place(registration)

    unsent = Registration.objects.filter(
        Q(status=Status.JOINED) | Q(status=Status.PENDING, reserved_until__gt=now),
        ticket_sent_at=None,
        event__in=open_events,
    )
    for registration in unsent:
        claimed = Registration.objects.filter(
            pk=registration.pk, ticket_sent_at=None
        ).update(ticket_sent_at=now)
        if claimed:
            _send_place(registration)


def send_reminders():
    """Remind guests one day before. Who joined later just got the ticket."""
    now = timezone.now()
    guests = Registration.objects.filter(
        status=Status.JOINED,
        checked_in_at=None,
        reminder_sent_at=None,
        ticket_sent_at__lt=F("event__starts_at") - REMIND_BEFORE,
        event__status=Event.Status.PUBLISHED,
        event__starts_at__gt=now,
        event__starts_at__lte=now + REMIND_BEFORE,
    )
    for guest_id in list(guests.values_list("id", flat=True)):
        one = Registration.objects.filter(pk=guest_id)
        # Claim it first, so that two workers cannot both send it.
        if not one.filter(reminder_sent_at=None).update(reminder_sent_at=now):
            continue
        if not queue_task(send_reminder_email, registration_id=str(guest_id)):
            one.update(reminder_sent_at=None)
