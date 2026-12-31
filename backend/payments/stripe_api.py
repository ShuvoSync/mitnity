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


def create_checkout(payment, *, return_url):
    """Returns the address of Stripe's payment page."""
    order = payment.order
    session = stripe.checkout.Session.create(
        api_key=_key(),
        idempotency_key=f"checkout-{payment.id}",
        mode="payment",
        payment_method_types=["card"],
        line_items=[
            {
                "quantity": item.quantity,
                "price_data": {
                    "currency": payment.currency.lower(),
                    "unit_amount": int(item.unit_price * 100),
                    "product_data": {
                        "name": f"{order.event.title}: {item.ticket_type.name}"
                    },
                },
            }
            for item in order.items.all()
            if item.unit_price  # Stripe is not told about free tickets.
        ],
        customer_email=order.email,
        metadata={"payment_id": str(payment.id)},
        expires_at=int(payment.expires_at.timestamp()),
        success_url=return_url,
        cancel_url=return_url,
    )
    return session.url


def refund(refund):
    """Safe to repeat: first asks Stripe whether this refund already exists."""
    intent = refund.payment.payment_intent
    sent = stripe.Refund.list(api_key=_key(), payment_intent=intent, limit=100)
    for old in sent.data:
        made_for = old.metadata["refund_id"] if "refund_id" in old.metadata else None
        if made_for == str(refund.id) and old.status not in ("failed", "canceled"):
            return
    result = stripe.Refund.create(
        api_key=_key(),
        payment_intent=intent,
        amount=int(refund.amount * 100),
        metadata={"refund_id": str(refund.id)},
    )
    if result.status in ("failed", "canceled"):
        raise RuntimeError(f"Stripe could not make refund {refund.id}")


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
