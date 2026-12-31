"""
All event rules. Views only read the request and call these functions.

    Organizer: create_event, update_event, publish, cancel_event, delete_event,
               check_in
    Guest:     join, cancel_registration
"""
import logging
import secrets
from datetime import timedelta

from django.db import transaction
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
    InvalidTicketError,
    TicketNotSentError,
)
from events.models import Event, Registration, new_ticket_code
from events.tasks import send_cancellation_email, send_ticket_email

logger = logging.getLogger(__name__)
RESEND_AFTER = timedelta(minutes=5)


def events_managed_by(user):
    """The one access rule. Team members can be added here later."""
    return Event.objects.filter(owner=user)


def _lock(event):
    return Event.objects.select_for_update().get(pk=event.pk)


def _guest_count(event):
    return event.registrations.filter(status=Registration.Status.JOINED).count()


# Organizer


@transaction.atomic
def create_event(owner, **data):
    if not use_event_slot(owner):
        raise EventLimitError()
    slug = f"{slugify(data['title'])[:120] or 'event'}-{secrets.token_hex(4)}"
    event = Event.objects.create(owner=owner, slug=slug, **data)
    logger.info("Event %s created", event.id)
    return event


@transaction.atomic
def update_event(event, **data):
    event = _lock(event)
    if event.status == Event.Status.CANCELLED:
        raise EventError("A cancelled event cannot be changed.")
    capacity = data.get("capacity")
    if capacity is not None and capacity < _guest_count(event):
        raise EventError("More guests than this have already joined.")
    for field, value in data.items():
        setattr(event, field, value)
    event.save()
    return event


@transaction.atomic
def publish(event):
    event = _lock(event)
    if event.status != Event.Status.DRAFT:
        raise EventError("Only a draft can be published.")
    if event.has_ended:
        raise EventError("This event has already ended.")
    event.status = Event.Status.PUBLISHED
    event.save(update_fields=["status", "updated_at"])
    logger.info("Event %s published", event.id)
    return event


def cancel_event(event):
    with transaction.atomic():
        event = _lock(event)
        if event.status != Event.Status.PUBLISHED or event.has_ended:
            raise EventError("Only a published event that has not ended can be cancelled.")
        event.status = Event.Status.CANCELLED
        event.save(update_fields=["status", "updated_at"])
        guests = list(
            event.registrations.filter(
                status=Registration.Status.JOINED
            ).values_list("id", flat=True)
        )
    logger.info("Event %s cancelled, telling %s guests", event.id, len(guests))
    for guest_id in guests:
        queue_task(send_cancellation_email, registration_id=str(guest_id))
    return event


@transaction.atomic
def delete_event(event):
    event = _lock(event)
    if event.status != Event.Status.DRAFT:
        raise EventError("Only a draft can be deleted. Cancel this event instead.")
    release_event_slot(event.owner)
    event.delete()


@transaction.atomic
def check_in(event, ticket_code):
    registration = (
        Registration.objects.select_for_update()
        .filter(
            event=event,
            ticket_code=ticket_code,
            status=Registration.Status.JOINED,
        )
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


def join(event, *, name, email):
    """
    Add a guest and email the ticket.

    The caller learns nothing about whether the email had already joined, and
    the ticket goes only to that inbox, so nobody can take another's ticket.
    """
    with transaction.atomic():
        event = _lock(event)
        if event.status != Event.Status.PUBLISHED or event.has_ended:
            raise EventClosedError()
        registration = event.registrations.filter(email=email).first()
        joined = registration and registration.status == Registration.Status.JOINED
        if not joined:
            if event.capacity is not None and _guest_count(event) >= event.capacity:
                raise EventFullError()
            if registration is None:
                registration = Registration(event=event, email=email)
            else:
                # Joining again after cancelling: the old ticket stays invalid.
                registration.ticket_code = new_ticket_code()
            registration.name = name
            registration.status = Registration.Status.JOINED
        sent_at = registration.ticket_sent_at
        if sent_at and timezone.now() - sent_at < RESEND_AFTER:
            if joined:
                return registration
        registration.ticket_sent_at = timezone.now()
        registration.save()
    if not queue_task(send_ticket_email, registration_id=str(registration.id)):
        # Let the guest try again straight away.
        Registration.objects.filter(pk=registration.pk).update(ticket_sent_at=None)
        raise TicketNotSentError()
    return registration


@transaction.atomic
def cancel_registration(ticket_code):
    registration = (
        Registration.objects.select_for_update()
        .filter(ticket_code=ticket_code, status=Registration.Status.JOINED)
        .first()
    )
    if registration is None:
        raise InvalidTicketError()
    if registration.checked_in_at:
        raise AlreadyCheckedInError()
    registration.status = Registration.Status.CANCELLED
    registration.save(update_fields=["status"])
    return registration
