"""
Everything about places, orders and tickets.

    Guest:     place_order, get_order, orders_of, confirm_order, cancel_order,
               cancel_ticket
    Payments:  confirm_paid, send_order_email
    Timed:     update_places, send_reminders (started by events/tasks.py)

The life of an order:

    NEW        We emailed a link. No place is taken, because anyone can type
               any email address. Deleted after a day if nobody opens the link.
    PAYING     The link was used and the order costs money. The places are kept
               for a short time.
    WAITING    On the waiting list.
    CONFIRMED  Free, or paid. Now the tickets exist.
    CANCELLED  Given up, or not paid in time.

Rules that keep this safe when many people act at once:
    - lock the event first, before any order, ticket or payment row
    - first _tidy() the event, so that waiting guests come before new ones
    - send emails only after the transaction has ended
"""

import logging
from collections import Counter
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F, Q, Sum
from django.utils import timezone

from core.queue import queue_task
from events.exceptions import (
    AlreadyCheckedInError,
    EventClosedError,
    EventError,
    EventFullError,
    EventNotFullError,
    InvalidOrderError,
    InvalidTicketError,
    TicketNotSentError,
    TooManyTicketsError,
)
from events.models import Event, Order, OrderItem, Registration
from events.tasks import (
    send_confirm_email,
    send_offer_email,
    send_reminder_email,
    send_tickets_email,
    send_waitlist_email,
)

logger = logging.getLogger(__name__)
Status = Order.Status
Ticket = Registration.Status

MAX_TICKETS = 10  # per email address and event
MAX_PAYMENT_TRIES = 3  # payment pages per order
RESEND_AFTER = timedelta(minutes=5)
REMIND_BEFORE = timedelta(hours=24)
LINK_WORKS_FOR = timedelta(hours=24)
# How long places are kept. Longer than Stripe's page works (31 minutes), so
# that a last-second payment still counts.
PAY_TIME = timedelta(minutes=40)
PAY_TIME_FROM_WAITLIST = timedelta(hours=24)
PAY_TIME_FROM_WAITLIST_LATE = timedelta(hours=2)  # event is less than 2 days away


# Places


def lock_event(event_id):
    return Event.objects.select_for_update().get(pk=event_id)


def places_taken(event):
    """Per ticket type: tickets, plus places kept for someone who is paying."""
    taken = Counter(
        event.registrations.filter(status=Ticket.JOINED).values_list(
            "ticket_type_id", flat=True
        )
    )
    kept = OrderItem.objects.filter(
        order__event=event,
        order__status=Status.PAYING,
        order__reserved_until__gt=timezone.now(),
    )
    for row in kept.values("ticket_type_id").annotate(n=Sum("quantity")):
        taken[row["ticket_type_id"]] += row["n"]
    return taken


def fits(event, wanted, taken=None):
    """wanted: {ticket_type: quantity}"""
    taken = places_taken(event) if taken is None else taken
    if (
        event.capacity is not None
        and sum(taken.values()) + sum(wanted.values()) > event.capacity
    ):
        return False
    return all(
        kind.places is None or taken[kind.pk] + quantity <= kind.places
        for kind, quantity in wanted.items()
    )


def _wanted(order):
    items = order.items.select_related("ticket_type")
    return {item.ticket_type: item.quantity for item in items}


def _check_open(event):
    if event.status != Event.Status.PUBLISHED or event.has_ended:
        raise EventClosedError()


def _check_payable(total):
    if total and not settings.FEATURES["payments"]:
        raise EventClosedError("Paid tickets are not available right now.")


def tidy(event):
    """Free places that were not paid for and offer them to the waiting list.

    Oldest first. A group that does not fit is skipped, so that places do not
    stay empty. Call with the event locked, then pass the result to
    send_all() after the transaction.
    """
    now = timezone.now()
    event.orders.filter(status=Status.PAYING, reserved_until__lte=now).update(
        status=Status.CANCELLED
    )
    if event.status != Event.Status.PUBLISHED or event.has_ended:
        return []
    waiting = event.orders.filter(status=Status.WAITING).order_by("waiting_since")
    if not waiting.exists():
        return []
    late = event.starts_at - now < timedelta(days=2)
    pay_time = PAY_TIME_FROM_WAITLIST_LATE if late else PAY_TIME_FROM_WAITLIST
    offered = []
    taken = places_taken(event)
    for order in waiting:
        if order.is_paid and not settings.FEATURES["payments"]:
            continue
        wanted = _wanted(order)
        if not fits(event, wanted, taken):
            continue
        order.event = event
        _take_places(order, pay_time)
        order.email_sent_at = now
        order.save()
        for kind, quantity in wanted.items():
            taken[kind.pk] += quantity
        offered.append(order)
    return offered


def _take_places(order, pay_time):
    """Only call this when the order fits. The caller saves the order."""
    if order.is_paid:
        order.status = Status.PAYING
        order.reserved_until = timezone.now() + pay_time
    else:
        _make_tickets(order)


def _make_tickets(order):
    order.status = Status.CONFIRMED
    order.confirmed_at = timezone.now()
    order.reserved_until = None
    Registration.objects.bulk_create(
        Registration(
            event=order.event,
            order=order,
            ticket_type_id=item.ticket_type_id,
            name=order.name,
            email=order.email,
            price=item.unit_price,
        )
        for item in order.items.all()
        for _ in range(item.quantity)
    )


# Emails

EMAILS = {
    Status.NEW: send_confirm_email,
    Status.PAYING: send_offer_email,
    Status.WAITING: send_waitlist_email,
    Status.CONFIRMED: send_tickets_email,
}


def send_order_email(order):
    """The email that belongs to the current status. Call after the transaction."""
    if queue_task(EMAILS[order.status], order_id=str(order.id)):
        return True
    # Lets the guest, or update_places(), try again.
    Order.objects.filter(pk=order.pk).update(email_sent_at=None)
    return False


def send_all(orders):
    for order in orders:
        send_order_email(order)


# Guest


def _choose(event, items):
    """Turns the request into {ticket_type: quantity}. No items means one
    ticket, which only works if there is one type to choose from."""
    kinds = {kind.pk: kind for kind in event.ticket_types.all() if kind.on_sale}
    if not kinds:
        raise EventClosedError("No tickets are on sale right now.")
    if not items:
        if len(kinds) > 1:
            raise EventError("Choose a ticket type.", "choose_ticket_type")
        return {next(iter(kinds.values())): 1}
    wanted = {}
    for item in items:
        kind = kinds.get(item["ticket_type"])
        if kind is None:
            raise EventClosedError("This ticket type is not on sale.")
        wanted[kind] = wanted.get(kind, 0) + item["quantity"]
    if sum(wanted.values()) > MAX_TICKETS:
        raise TooManyTicketsError()
    return wanted


def place_order(event, *, name, email, items=None, waitlist=False):
    """
    Remember what the guest wants and email a link to confirm it.

    The caller learns nothing about whether the email already has tickets, and
    no place is taken until someone who can read that inbox opens the link.
    """
    now = timezone.now()
    with transaction.atomic():
        event = lock_event(event.pk)
        _check_open(event)
        wanted = _choose(event, items)
        _check_payable(sum(kind.price * n for kind, n in wanted.items()))
        offered = tidy(event)
        has_room = fits(event, wanted)
        if not has_room and not waitlist:
            raise EventFullError()
        if has_room and waitlist:
            raise EventNotFullError()
        # One open request per email. Asking again changes it, and the link
        # that was already sent shows the new choice.
        order = event.orders.filter(email=email, status=Status.NEW).first()
        if order is None or now - order.requested_at > LINK_WORKS_FOR:
            if order:
                order.delete()
            order = Order(event=event, email=email)
        order.name = name
        order.waitlist = waitlist
        order.requested_at = now
        sent_at = order.email_sent_at
        send = not sent_at or now - sent_at >= RESEND_AFTER
        if send:
            order.email_sent_at = now
        order.save()
        order.items.all().delete()
        OrderItem.objects.bulk_create(
            OrderItem(
                order=order, ticket_type=kind, quantity=n, unit_price=kind.price
            )
            for kind, n in wanted.items()
        )
    send_all(offered)
    if send and not send_order_email(order):
        raise TicketNotSentError()
    return order


def get_order(code):
    order = (
        Order.objects.select_related("event")
        .prefetch_related("items__ticket_type", "tickets__ticket_type")
        .filter(code=code)
        .first()
    )
    if order is None:
        raise InvalidOrderError()
    return order


def orders_of(user):
    """Orders made with the user's own, proven email. Latest event first.

    NEW orders are left out: anyone can type any email address.
    """
    if not user.email or not user.is_verified:
        return Order.objects.none()
    return (
        Order.objects.filter(
            email=user.email,
            status__in=[Status.CONFIRMED, Status.PAYING, Status.WAITING],
        )
        .select_related("event")
        .prefetch_related("items", "tickets")
        .order_by("-event__starts_at", "-created_at")
    )


def _check_limit(event, order):
    has = event.registrations.filter(email=order.email, status=Ticket.JOINED).count()
    open_orders = event.orders.filter(
        email=order.email, status__in=[Status.PAYING, Status.WAITING]
    )
    has += (
        OrderItem.objects.filter(order__in=open_orders).aggregate(n=Sum("quantity"))["n"]
        or 0
    )
    if has + sum(_wanted(order).values()) > MAX_TICKETS:
        raise TooManyTicketsError()


def confirm_order(code, *, waitlist=False):
    """The guest used the link. Safe to repeat.

    Afterwards the order is CONFIRMED (free), PAYING (send the guest to
    payments.services.start_checkout) or WAITING.
    """
    from payments.services import open_page

    found = get_order(code)
    with transaction.atomic():
        event = lock_event(found.event_id)
        offered = tidy(event)
        order = Order.objects.select_for_update().get(pk=found.pk)
        order.event = event
        before = order.status
        if order.status == Status.CANCELLED:
            raise InvalidOrderError("This order was cancelled or not paid in time.")
        if order.status in (Status.NEW, Status.PAYING):
            _check_open(event)
            _check_payable(order.total)
        if order.status == Status.PAYING:
            # Trying to pay again keeps the places a little longer, but not
            # for ever.
            if order.payments.count() >= MAX_PAYMENT_TRIES and not open_page(order):
                raise InvalidOrderError("You tried to pay too often. Please order again.")
            order.reserved_until = max(
                order.reserved_until, timezone.now() + PAY_TIME
            )
        if order.status == Status.NEW:
            if timezone.now() - order.requested_at > LINK_WORKS_FOR:
                raise InvalidOrderError()
            _check_limit(event, order)
            wanted = _wanted(order)
            if not all(kind.on_sale for kind in wanted):
                raise EventClosedError("This ticket type is no longer on sale.")
            if fits(event, wanted):
                _take_places(order, PAY_TIME)
            elif order.waitlist or waitlist:
                order.status = Status.WAITING
                order.waiting_since = timezone.now()
            else:
                raise EventFullError()
            order.email_sent_at = timezone.now()
        order.save()
    send_all(offered)
    # Someone who is paying is on the page already and needs no email.
    if order.status != before and order.status != Status.PAYING:
        send_order_email(order)
    return order


def _cancel_tickets(event, order, tickets):
    """Returns the refunds to send. Call with the event locked."""
    from payments.services import add_refund

    if event.status == Event.Status.CANCELLED:
        raise EventClosedError("This event was cancelled. Any money is on its way.")
    if any(ticket.checked_in_at for ticket in tickets):
        raise AlreadyCheckedInError()
    money = sum(ticket.price for ticket in tickets)
    if money and timezone.now() >= event.starts_at:
        raise EventClosedError(
            "This event has started, so the ticket cannot be refunded."
        )
    Registration.objects.filter(pk__in=[ticket.pk for ticket in tickets]).update(
        status=Ticket.CANCELLED
    )
    if not order.tickets.filter(status=Ticket.JOINED).exists():
        order.status = Status.CANCELLED
        order.save(update_fields=["status"])
    return add_refund(order, money)


def cancel_order(code):
    """Give up everything in the order. Money goes back in full."""
    from payments.services import send_refunds

    found = get_order(code)
    refunds = []
    with transaction.atomic():
        event = lock_event(found.event_id)
        order = Order.objects.select_for_update().get(pk=found.pk)
        if order.status == Status.CANCELLED:
            raise InvalidOrderError()
        if order.status == Status.CONFIRMED:
            tickets = list(
                order.tickets.select_for_update().filter(status=Ticket.JOINED)
            )
            refunds = _cancel_tickets(event, order, tickets)
        else:
            order.status = Status.CANCELLED
            order.save(update_fields=["status"])
        offered = tidy(event)
    send_refunds(refunds)
    send_all(offered)
    return order


def cancel_ticket(ticket_code):
    """Give up one ticket. The others in the order stay valid."""
    from payments.services import send_refunds

    found = Registration.objects.filter(ticket_code=ticket_code).first()
    if found is None:
        raise InvalidTicketError()
    with transaction.atomic():
        event = lock_event(found.event_id)
        ticket = Registration.objects.select_for_update().get(pk=found.pk)
        if ticket.status != Ticket.JOINED:
            raise InvalidTicketError()
        refunds = _cancel_tickets(event, ticket.order, [ticket])
        offered = tidy(event)
    send_refunds(refunds)
    send_all(offered)
    return ticket


# Used by payments


def confirm_paid(event, order_id):
    """The money arrived. Returns False if it must be given back.

    Call with the event locked. A payment can arrive late, so the places may be
    gone, or the guest may have paid twice.
    """
    order = Order.objects.select_for_update().get(pk=order_id)
    order.event = event
    if event.status != Event.Status.PUBLISHED or event.has_ended:
        return False
    if order.status not in (Status.PAYING, Status.CANCELLED):
        return False
    if order.tickets.exists():
        return False  # It was confirmed before and then cancelled.
    has_places = (
        order.status == Status.PAYING and order.reserved_until > timezone.now()
    )
    if not has_places and not fits(event, _wanted(order)):
        return False
    _make_tickets(order)
    order.email_sent_at = timezone.now()
    order.save()
    return True


# Timed work


def update_places():
    """Keep the waiting lists moving, resend failed emails, delete old requests."""
    now = timezone.now()
    open_events = Event.objects.filter(status=Event.Status.PUBLISHED, ends_at__gt=now)
    to_check = Order.objects.filter(
        Q(status=Status.PAYING, reserved_until__lte=now) | Q(status=Status.WAITING),
        event__in=open_events,
    )
    for event_id in set(to_check.values_list("event_id", flat=True)):
        with transaction.atomic():
            offered = tidy(lock_event(event_id))
        send_all(offered)

    unsent = Order.objects.filter(
        Q(status=Status.CONFIRMED) | Q(status=Status.PAYING, reserved_until__gt=now),
        email_sent_at=None,
        event__in=open_events,
    )
    for order in unsent:
        claimed = Order.objects.filter(pk=order.pk, email_sent_at=None).update(
            email_sent_at=now
        )
        if claimed:
            send_order_email(order)

    # Nobody proved that these addresses are theirs, so do not keep them.
    Order.objects.filter(
        status=Status.NEW, requested_at__lt=now - LINK_WORKS_FOR
    ).delete()


def send_reminders():
    """Remind guests one day before. Who ordered later just got the tickets."""
    now = timezone.now()
    orders = Order.objects.filter(
        status=Status.CONFIRMED,
        reminder_sent_at=None,
        confirmed_at__lt=F("event__starts_at") - REMIND_BEFORE,
        event__status=Event.Status.PUBLISHED,
        event__starts_at__gt=now,
        event__starts_at__lte=now + REMIND_BEFORE,
    )
    for order_id in list(orders.values_list("id", flat=True)):
        one = Order.objects.filter(pk=order_id)
        # Claim it first, so that two workers cannot both send it.
        if not one.filter(reminder_sent_at=None).update(reminder_sent_at=now):
            continue
        if not queue_task(send_reminder_email, order_id=str(order_id)):
            one.update(reminder_sent_at=None)
