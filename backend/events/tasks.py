from email.mime.image import MIMEImage

from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from core.queue import RETRY
from events.models import Order
from events.tickets import qr_png


def _get(order_id, status=None):
    """None if the order has moved on, so that no outdated email is sent."""
    order = Order.objects.select_related("event").filter(id=order_id).first()
    if order and status and order.status != status:
        return None
    return order


def _send(order, template, subject, *, with_tickets=False):
    if order is None:
        return
    event = order.event
    tickets = []
    if with_tickets:
        tickets = list(order.tickets.filter(status="joined").select_related("ticket_type"))
        if not tickets:
            return
    context = {
        "order": order,
        "event": event,
        "items": order.items.select_related("ticket_type"),
        "tickets": tickets,
        "link": f"{settings.ORDER_PAGE_URL}/{order.code}/",
        "pay_before": event.in_local_time(order.reserved_until),
    }
    message = EmailMultiAlternatives(
        subject=f"{subject}: {event.title}",
        body=render_to_string(f"events/{template}.txt", context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[order.email],
    )
    message.attach_alternative(
        render_to_string(f"events/{template}.html", context), "text/html"
    )
    # "related": the pictures belong to the HTML, which shows them as cid:ticket-1
    message.mixed_subtype = "related"
    for number, ticket in enumerate(tickets, start=1):
        picture = MIMEImage(qr_png(ticket.ticket_code), "png")
        picture.add_header("Content-ID", f"<ticket-{number}>")
        picture.add_header("Content-Disposition", "inline", filename=f"ticket-{number}.png")
        message.attach(picture)
    message.send()


# Tasks receive only an ID, so no personal data or codes sit in the queue.


@shared_task(**RETRY)
def send_confirm_email(order_id):
    _send(_get(order_id, Order.Status.NEW), "confirm", "Confirm your tickets")


@shared_task(**RETRY)
def send_offer_email(order_id):
    _send(_get(order_id, Order.Status.PAYING), "offer", "A place is free")


@shared_task(**RETRY)
def send_waitlist_email(order_id):
    _send(
        _get(order_id, Order.Status.WAITING), "waitlist", "You are on the waiting list"
    )


@shared_task(**RETRY)
def send_tickets_email(order_id):
    _send(
        _get(order_id, Order.Status.CONFIRMED),
        "tickets",
        "Your tickets",
        with_tickets=True,
    )


@shared_task(**RETRY)
def send_reminder_email(order_id):
    _send(
        _get(order_id, Order.Status.CONFIRMED), "reminder", "Reminder", with_tickets=True
    )


@shared_task(**RETRY)
def send_change_email(order_id):
    _send(_get(order_id, Order.Status.CONFIRMED), "changed", "New details")


@shared_task(**RETRY)
def send_cancellation_email(order_id):
    _send(_get(order_id), "cancelled", "Cancelled")


@shared_task(**RETRY)
def send_refund_email(order_id):
    """For money that arrived when no place could be given."""
    _send(_get(order_id), "refunded", "Your payment will be refunded")


# Started by the clock, see core/settings/schedule.py


@shared_task(ignore_result=True)
def update_places():
    from events import orders

    orders.update_places()


@shared_task(ignore_result=True)
def send_reminders():
    from events import orders

    orders.send_reminders()
