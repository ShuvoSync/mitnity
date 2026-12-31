"""
All payment rules.

    start_checkout()   the guest wants to pay for an order
    handle_webhook()   Stripe says that money arrived. Only this gives tickets
    add_refund()       } used by events when a ticket or event is cancelled
    send_refunds()     }
"""

import logging
from datetime import timedelta

import stripe
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Sum
from django.utils import timezone

from core.queue import queue_task
from events import orders
from events.tasks import send_refund_email
from payments import stripe_api
from payments.exceptions import PaymentUnavailableError
from payments.models import Payment, Refund
from payments.tasks import send_refund

logger = logging.getLogger(__name__)
Status = Payment.Status

PAGE_MINUTES = 31  # Stripe allows no less than 30.


def open_page(order):
    """The payment that the guest can still finish, or None."""
    return (
        order.payments.filter(
            status=Status.PENDING,
            expires_at__gt=timezone.now() + timedelta(minutes=2),
        )
        .exclude(checkout_url="")
        .first()
    )


def start_checkout(order):
    """Returns the address of the payment page.

    Call after orders.confirm_order(), which keeps the places for longer than
    the page works.
    """
    payment = open_page(order)
    if payment:
        return payment.checkout_url
    payment = Payment.objects.create(
        order=order,
        amount=order.total,
        currency=order.event.currency,
        expires_at=timezone.now() + timedelta(minutes=PAGE_MINUTES),
    )
    try:
        payment.checkout_url = stripe_api.create_checkout(
            payment, return_url=f"{settings.ORDER_PAGE_URL}/{order.code}/"
        )
    except (stripe.StripeError, PaymentUnavailableError):
        logger.exception("Could not start payment %s", payment.id)
        payment.status = Status.FAILED
        payment.save(update_fields=["status", "updated_at"])
        raise PaymentUnavailableError()
    payment.save(update_fields=["checkout_url", "updated_at"])
    return payment.checkout_url


def handle_webhook(body, signature):
    paid = stripe_api.read_paid_webhook(body, signature)
    if paid is None:
        return
    payment_id, payment_intent = paid
    try:
        found = Payment.objects.select_related("order").get(id=payment_id)
    except (Payment.DoesNotExist, ValidationError):
        logger.error("Stripe reported an unknown payment: %s", payment_id)
        return
    refunds = []
    with transaction.atomic():
        event = orders.lock_event(found.order.event_id)
        payment = Payment.objects.select_for_update().get(pk=found.pk)
        if payment.paid_at:
            return  # Stripe may send the same message more than once.
        payment.status = Status.PAID
        payment.payment_intent = payment_intent
        payment.paid_at = timezone.now()
        payment.save()
        has_places = orders.confirm_paid(event, payment.order_id)
        if not has_places:
            refunds = [Refund.objects.create(payment=payment, amount=payment.amount)]
    logger.info("Payment %s received, tickets given: %s", payment.id, has_places)
    if has_places:
        orders.send_order_email(orders.Order.objects.get(pk=payment.order_id))
    else:
        send_refunds(refunds)
        queue_task(send_refund_email, order_id=str(payment.order_id))


def add_refund(order, amount):
    """Plan to give back this much. Never more than was paid.

    Call inside a transaction, then pass the result to send_refunds().
    """
    if not amount:
        return []
    payments = Payment.objects.select_for_update().filter(
        order=order, status=Status.PAID
    )
    for payment in payments:
        returned = payment.refunds.aggregate(sum=Sum("amount"))["sum"] or 0
        if payment.amount - returned >= amount:
            return [Refund.objects.create(payment=payment, amount=amount)]
    logger.error("No payment to refund %s for order %s", amount, order.pk)
    return []


def send_refunds(refunds):
    # If the queue is down, retry_refunds picks them up within the hour.
    for refund in refunds:
        queue_task(send_refund, refund_id=str(refund.pk))


@transaction.atomic
def refund(refund_id):
    # Locked while we talk to Stripe, so that it cannot be sent twice at once.
    refund = (
        Refund.objects.select_for_update(of=("self",))
        .select_related("payment")
        .get(pk=refund_id)
    )
    if refund.status == Refund.Status.DONE:
        return
    stripe_api.refund(refund)
    refund.status = Refund.Status.DONE
    refund.done_at = timezone.now()
    refund.save(update_fields=["status", "done_at"])
    logger.info("Refund %s sent", refund_id)


def retry_refunds():
    late = list(
        Refund.objects.filter(
            status=Refund.Status.PENDING,
            created_at__lt=timezone.now() - timedelta(minutes=30),
        )
    )
    if late:
        logger.error("%s refunds are late, trying again", len(late))
    send_refunds(late)


def sales(event):
    """What the organizer sold. Fees of the payment company are not included."""
    paid = Payment.objects.filter(order__event=event, status=Status.PAID)
    back = Refund.objects.filter(payment__order__event=event)
    received = paid.aggregate(sum=Sum("amount"))["sum"] or 0
    refunded = back.aggregate(sum=Sum("amount"))["sum"] or 0
    tickets = event.registrations.filter(status="joined").values(
        "ticket_type__name", "price"
    )
    return {
        "currency": event.currency,
        "received_amount": received,
        "refunded_amount": refunded,
        "net_amount": received - refunded,
        "tickets": [
            {"name": row["ticket_type__name"], "price": row["price"], "valid": row["n"]}
            for row in tickets.annotate(n=Count("id")).order_by("-price")
        ],
    }
