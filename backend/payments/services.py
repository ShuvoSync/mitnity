"""
All payment rules.

    start_checkout()   the guest opened the payment link
    handle_webhook()   Stripe says that money arrived. Only this gives a ticket
    mark_for_refund()  } used by events when a ticket or event is cancelled
    send_refunds()     }
"""

import logging
from datetime import timedelta

import stripe
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Sum
from django.utils import timezone

from core.queue import queue_task
from events import services as events
from events.tasks import send_refund_email
from payments import stripe_api
from payments.exceptions import PaymentUnavailableError
from payments.models import Payment
from payments.tasks import refund_payment

logger = logging.getLogger(__name__)
Status = Payment.Status

# Stripe allows no less than 30 minutes. The place is kept a little longer than
# the payment page works, so that a last-second payment still counts.
PAGE_MINUTES = 31
HOLD_MINUTES = 40


def start_checkout(ticket_code):
    """Returns the address of the payment page."""
    registration = events.hold_for_payment(ticket_code, HOLD_MINUTES)
    now = timezone.now()
    payment = registration.payments.filter(
        status=Status.PENDING, expires_at__gt=now + timedelta(minutes=2)
    ).exclude(checkout_url="").first()
    if payment:
        return payment.checkout_url
    payment = Payment.objects.create(
        registration=registration,
        amount=registration.event.price,
        currency=registration.event.currency,
        expires_at=now + timedelta(minutes=PAGE_MINUTES),
    )
    try:
        payment.checkout_url = stripe_api.create_checkout(
            payment, title=registration.event.title, email=registration.email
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
        found = Payment.objects.select_related("registration").get(id=payment_id)
    except (Payment.DoesNotExist, ValidationError):
        logger.error("Stripe reported an unknown payment: %s", payment_id)
        return
    with transaction.atomic():
        event = events.lock_event(found.registration.event_id)
        payment = Payment.objects.select_for_update().get(pk=found.pk)
        if payment.paid_at:
            return  # Stripe may send the same message more than once.
        has_place = events.confirm_paid(event, payment.registration_id)
        payment.status = Status.PAID if has_place else Status.REFUNDING
        payment.payment_intent = payment_intent
        payment.paid_at = timezone.now()
        payment.save()
    logger.info("Payment %s received, place given: %s", payment.id, has_place)
    if has_place:
        events.send_ticket(payment.registration_id)
    else:
        send_refunds([payment.id])
        queue_task(send_refund_email, registration_id=str(payment.registration_id))


def mark_for_refund(registration_ids):
    """Call inside a transaction, then pass the result to send_refunds()."""
    payments = Payment.objects.select_for_update().filter(
        registration__in=registration_ids, status=Status.PAID
    )
    ids = [payment.id for payment in payments]
    Payment.objects.filter(id__in=ids).update(
        status=Status.REFUNDING, updated_at=timezone.now()
    )
    return ids


def send_refunds(payment_ids):
    # If the queue is down, retry_refunds picks them up within the hour.
    for payment_id in payment_ids:
        queue_task(refund_payment, payment_id=str(payment_id))


def refund(payment_id):
    payment = Payment.objects.get(id=payment_id)
    if payment.status != Status.REFUNDING:
        return
    stripe_api.refund(payment)
    Payment.objects.filter(id=payment_id).update(
        status=Status.REFUNDED, refunded_at=timezone.now(), updated_at=timezone.now()
    )
    logger.info("Payment %s refunded", payment_id)


def retry_refunds():
    old = Payment.objects.filter(
        status=Status.REFUNDING, updated_at__lt=timezone.now() - timedelta(minutes=30)
    )
    ids = list(old.values_list("id", flat=True))
    if ids:
        logger.error("%s refunds are late, trying again", len(ids))
    send_refunds(ids)


def sales(event):
    """What the organizer sold. Fees of the payment company are not included."""
    payments = Payment.objects.filter(registration__event=event)
    sold = payments.filter(status=Status.PAID).aggregate(n=Count("id"), sum=Sum("amount"))
    back = payments.filter(status__in=[Status.REFUNDING, Status.REFUNDED]).aggregate(
        n=Count("id"), sum=Sum("amount")
    )
    return {
        "currency": event.currency,
        "tickets_sold": sold["n"],
        "sold_amount": sold["sum"] or 0,
        "refunds": back["n"],
        "refunded_amount": back["sum"] or 0,
    }
