"""
Who may see an event, and what the organizer and helpers can do.
Views only read the request and call these functions.
Orders, tickets, places and the waiting list are in events/orders.py.

    Organizer: create_event, update_event, publish, cancel_event, delete_event,
               add_helper, save_ticket_type, delete_ticket_type
    At the door (organizer and helpers): check_in
"""

import logging
import secrets

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.db.models.deletion import RestrictedError
from django.utils import timezone
from django.utils.text import slugify

from accounts.services import count_new_event, lock_event_limit, uncount_event
from core.queue import queue_task
from events import orders
from events.exceptions import (
    AlreadyCheckedInError,
    EventClosedError,
    EventError,
    EventLimitError,
    InvalidTicketError,
)
from events.models import Event, EventHelper, Order, Registration, TicketType
from events.orders import lock_event, places_taken
from events.prices import check_price
from events.tasks import send_cancellation_email, send_change_email

logger = logging.getLogger(__name__)

MAX_HELPERS = 20
MAX_TICKET_TYPES = 20
# Guests are emailed when one of these changes
IMPORTANT_FIELDS = ("starts_at", "ends_at", "timezone", "venue", "city", "online_url")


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


def events_in_search():
    """Only what the organizer chose to show to everyone."""
    return Event.objects.filter(
        status=Event.Status.PUBLISHED,
        visibility=Event.Visibility.PUBLIC,
        ends_at__gt=timezone.now(),
    )


# Organizer


def _active_events(user):
    """Drafts, and published events that have not ended."""
    return events_managed_by(user).filter(
        Q(status=Event.Status.DRAFT)
        | Q(status=Event.Status.PUBLISHED, ends_at__gt=timezone.now())
    )


@transaction.atomic
def create_event(owner, **data):
    # Lock first, then count. The other way round, two requests could both see
    # a free slot.
    limit = lock_event_limit(owner)
    if _active_events(owner).count() >= limit:
        raise EventLimitError()
    slug = f"{slugify(data['title'])[:120] or 'event'}-{secrets.token_hex(4)}"
    event = Event.objects.create(owner=owner, slug=slug, **data)
    TicketType.objects.create(event=event, name="Regular")
    count_new_event(owner)
    logger.info("Event %s created", event.id)
    return event


def update_event(event, **data):
    with transaction.atomic():
        event = lock_event(event.pk)
        if event.status == Event.Status.CANCELLED:
            raise EventError("A cancelled event cannot be changed.")
        changed = {
            field for field, value in data.items() if getattr(event, field) != value
        }
        if (
            event.status == Event.Status.PUBLISHED
            and event.has_ended
            and changed & {"starts_at", "ends_at"}
        ):
            raise EventError("This event has ended. Create a new one instead.")
        capacity = data.get("capacity")
        if capacity is not None and capacity < sum(places_taken(event).values()):
            raise EventError("More guests than this have already joined.")
        if "currency" in changed:
            if event.orders.exclude(status=Order.Status.CANCELLED).exists():
                raise EventError("The currency cannot change after guests have joined.")
            for kind in event.ticket_types.all():
                check_price(kind.price, data["currency"])
        for field in changed:
            setattr(event, field, data[field])
        event.save()

        tell = []
        if event.status == Event.Status.PUBLISHED and not event.has_ended:
            confirmed = event.orders.filter(status=Order.Status.CONFIRMED)
            if changed & set(IMPORTANT_FIELDS):
                tell = list(confirmed.values_list("id", flat=True))
            if "starts_at" in changed:
                confirmed.update(reminder_sent_at=None)
        offered = orders.tidy(event)
    for order_id in tell:
        queue_task(send_change_email, order_id=str(order_id))
    orders.send_all(offered)
    return event


def save_ticket_type(event, ticket_type=None, **data):
    """Create a ticket type, or change one. Old orders keep their price."""
    try:
        with transaction.atomic():
            event = lock_event(event.pk)
            if event.status == Event.Status.CANCELLED:
                raise EventError("A cancelled event cannot be changed.")
            if ticket_type is None:
                if event.ticket_types.count() >= MAX_TICKET_TYPES:
                    raise EventError(
                        f"An event can have at most {MAX_TICKET_TYPES} ticket types."
                    )
                ticket_type = TicketType(event=event)
            else:
                ticket_type = event.ticket_types.get(pk=ticket_type.pk)
            for field, value in data.items():
                setattr(ticket_type, field, value)
            check_price(ticket_type.price, event.currency)
            places = ticket_type.places
            if places is not None and places < places_taken(event)[ticket_type.pk]:
                raise EventError("More guests than this have already joined.")
            ticket_type.save()
            offered = orders.tidy(event)
    except IntegrityError:
        raise EventError("This event already has a ticket type with that name.")
    orders.send_all(offered)
    return ticket_type


@transaction.atomic
def delete_ticket_type(ticket_type):
    event = lock_event(ticket_type.event_id)
    if event.status != Event.Status.DRAFT and event.ticket_types.count() == 1:
        raise EventError("A published event needs at least one ticket type.")
    try:
        ticket_type.delete()
    except RestrictedError:
        raise EventError(
            "Someone already ordered this type. End its sale with sales_end instead."
        )


@transaction.atomic
def publish(event):
    event = lock_event(event.pk)
    if event.status != Event.Status.DRAFT:
        raise EventError("Only a draft can be published.")
    if event.has_ended:
        raise EventError("This event has already ended.")
    kinds = list(event.ticket_types.all())
    if not kinds:
        raise EventError("Add at least one ticket type first.")
    if any(kind.price for kind in kinds) and not settings.FEATURES["payments"]:
        raise EventError("Paid tickets are not available right now.")
    event.status = Event.Status.PUBLISHED
    event.save(update_fields=["status", "updated_at"])
    logger.info("Event %s published", event.id)
    return event


def cancel_event(event):
    """Close the event, tell everyone and give all money back."""
    from payments.services import add_refund, send_refunds

    with transaction.atomic():
        event = lock_event(event.pk)
        if event.status != Event.Status.PUBLISHED or event.has_ended:
            raise EventError(
                "Only a published event that has not ended can be cancelled."
            )
        event.status = Event.Status.CANCELLED
        event.save(update_fields=["status", "updated_at"])
        # NEW orders are left out: nobody proved that those emails are theirs.
        tell = list(
            event.orders.filter(
                status__in=[
                    Order.Status.CONFIRMED,
                    Order.Status.PAYING,
                    Order.Status.WAITING,
                ]
            )
        )
        refunds = []
        for order in tell:
            valid = order.tickets.filter(status=Registration.Status.JOINED)
            refunds += add_refund(order, valid.aggregate(sum=Sum("price"))["sum"])
    logger.info("Event %s cancelled, telling %s guests", event.id, len(tell))
    send_refunds(refunds)
    for order in tell:
        queue_task(send_cancellation_email, order_id=str(order.id))
    return event


@transaction.atomic
def delete_event(event):
    event = lock_event(event.pk)
    if event.status != Event.Status.DRAFT:
        raise EventError("Only a draft can be deleted. Cancel this event instead.")
    uncount_event(event.owner)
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


def forget_owner(user):
    """Used when an account is deleted. Call inside a transaction.

    Old events stay, because the guests' and payment records belong to them.
    """
    if _active_events(user).filter(status=Event.Status.PUBLISHED).exists():
        raise EventError("Cancel your published events first.", "active_events")
    events_managed_by(user).filter(status=Event.Status.DRAFT).delete()
    if user.email:
        EventHelper.objects.filter(email=user.email).delete()


# At the door


@transaction.atomic
def check_in(event, *, ticket_code=None, guest_id=None):
    """By QR code, or by guest ID for someone found by name on the list."""
    who = {"ticket_code": ticket_code} if ticket_code else {"id": guest_id}
    registration = (
        Registration.objects.select_for_update()
        .filter(event=event, status=Registration.Status.JOINED, **who)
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
