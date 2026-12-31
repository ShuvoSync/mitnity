"""
The only file that talks to Stripe. To use another payment company, write the
same three functions for it; nothing else needs to change.
"""

import json

import stripe
from django.conf import settings

from payments.exceptions import InvalidWebhookError, PaymentUnavailableError


def _key():
    if not settings.STRIPE_SECRET_KEY:
        raise PaymentUnavailableError()
    return settings.STRIPE_SECRET_KEY


def create_checkout(payment, *, title, email):
    """Returns the address of Stripe's payment page."""
    session = stripe.checkout.Session.create(
        api_key=_key(),
        idempotency_key=f"checkout-{payment.id}",
        mode="payment",
        payment_method_types=["card"],
        line_items=[
            {
                "quantity": 1,
                "price_data": {
                    "currency": payment.currency.lower(),
                    "unit_amount": int(payment.amount * 100),
                    "product_data": {"name": f"Ticket: {title}"},
                },
            }
        ],
        customer_email=email,
        metadata={"payment_id": str(payment.id)},
        expires_at=int(payment.expires_at.timestamp()),
        success_url=settings.PAYMENT_DONE_URL,
        cancel_url=settings.PAYMENT_DONE_URL,
    )
    return session.url


def refund(payment):
    """Give everything back. Safe to repeat: Stripe never refunds twice."""
    try:
        result = stripe.Refund.create(
            api_key=_key(), payment_intent=payment.payment_intent
        )
    except stripe.InvalidRequestError as error:
        if error.code == "charge_already_refunded":
            return
        raise
    if result.status in ("failed", "canceled"):
        raise RuntimeError(f"Stripe could not refund payment {payment.id}")


def read_paid_webhook(body, signature):
    """Returns (payment_id, payment_intent), or None for other messages.

    The signature proves that Stripe sent it. Without this check anyone could
    claim to have paid.
    """
    if not settings.STRIPE_WEBHOOK_SECRET:
        raise PaymentUnavailableError()
    try:
        text = body.decode("utf-8")
        stripe.WebhookSignature.verify_header(
            text, signature, settings.STRIPE_WEBHOOK_SECRET, tolerance=300
        )
        message = json.loads(text)
    except (ValueError, stripe.SignatureVerificationError):
        raise InvalidWebhookError()
    if message.get("type") != "checkout.session.completed":
        return None
    session = message["data"]["object"]
    payment_id = (session.get("metadata") or {}).get("payment_id")
    if session.get("payment_status") != "paid" or not payment_id:
        return None
    return payment_id, session["payment_intent"]
