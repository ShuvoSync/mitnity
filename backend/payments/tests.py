import hashlib
import hmac
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch

import stripe
from django.core import mail
from django.db import connection
from django.test import TransactionTestCase, override_settings
from django.urls import include, path
from django.utils import timezone

from events import services as events
from events.models import Event, Registration
from events.tests import EventBase, event_data, make_user
from payments import services
from payments.models import Payment

# So that these tests also run while the feature is switched off
urlpatterns = [path("", include("payments.urls")), path("", include("core.urls"))]

SECRET = "whsec_test"
ON = {
    "FEATURES": {"events": True, "payments": True},
    "STRIPE_SECRET_KEY": "sk_test_x",
    "STRIPE_WEBHOOK_SECRET": SECRET,
    "ROOT_URLCONF": "payments.tests",
}
PAID = {"price": "50.00", "currency": "AED"}


def signed(payment_id, secret=SECRET, when=None, **session):
    """A message made and signed the way Stripe does it."""
    session = {
        "metadata": {"payment_id": str(payment_id)},
        "payment_status": "paid",
        "payment_intent": f"pi_{payment_id}",
        **session,
    }
    body = json.dumps({"type": "checkout.session.completed", "data": {"object": session}})
    when = when or int(time.time())
    proof = hmac.new(secret.encode(), f"{when}.{body}".encode(), hashlib.sha256)
    return body, f"t={when},v1={proof.hexdigest()}"


@override_settings(**ON)
class PaymentTests(EventBase):
    def setUp(self):
        super().setUp()
        for name, target in (
            ("checkout", "payments.stripe_api.stripe.checkout.Session.create"),
            ("refund", "payments.stripe_api.stripe.Refund.create"),
        ):
            patcher = patch(target)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)
        self.checkout.return_value.url = "https://checkout.stripe.com/x"
        self.refund.return_value.status = "succeeded"

    def guest_row(self, email="guest@b.com"):
        return Registration.objects.get(email=email)

    def open_page(self, email="guest@b.com"):
        response = self.guest.get(f"/pay/{self.guest_row(email).ticket_code}/")
        self.assertEqual(response.status_code, 302, response.content)
        return Payment.objects.filter(registration__email=email).first()

    def webhook(self, *args, **kwargs):
        body, signature = signed(*args, **kwargs)
        return self.guest.post(
            "/payments/webhook/", body, content_type="application/json",
            HTTP_STRIPE_SIGNATURE=signature,
        )

    def buy(self, event, email="guest@b.com"):
        self.assertEqual(self.join(event, email).status_code, 202)
        payment = self.open_page(email)
        self.assertEqual(self.webhook(payment.id).status_code, 200)
        payment.refresh_from_db()
        return payment

    def test_ticket_only_after_payment(self):
        event = self.create(**PAID)
        self.assertEqual(self.guest.get(f"/e/{event.slug}/").data["price"], "50.00")
        self.join(event)
        code = self.guest_row().ticket_code
        self.assertIn(f"/pay/{code}/", mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].attachments, [])
        self.assertEqual(self.check_in(event, code).status_code, 404)
        payment = self.open_page()
        sent = self.checkout.call_args.kwargs
        price = sent["line_items"][0]["price_data"]
        self.assertEqual((price["unit_amount"], price["currency"]), (5000, "aed"))
        self.assertGreater(sent["expires_at"], time.time() + 30 * 60)
        self.assertGreater(self.guest_row().reserved_until, payment.expires_at)
        self.assertEqual(self.webhook(payment.id).status_code, 200)
        self.assertEqual(mail.outbox[1].subject, "Your ticket: Music Night")
        self.assertEqual(self.check_in(event, code).status_code, 200)
        # The same message again changes nothing.
        self.webhook(payment.id)
        self.assertEqual((len(mail.outbox), self.refund.call_count), (2, 0))
        self.assertEqual(self.guest.get(f"/pay/{code}/").status_code, 404)

    def test_fake_webhooks_are_refused(self):
        self.join(self.create(**PAID))
        payment = self.open_page()
        self.assertEqual(self.webhook(payment.id, secret="wrong").status_code, 400)
        self.assertEqual(self.webhook(payment.id, when=int(time.time()) - 3600).status_code, 400)
        no_signature = self.guest.post("/payments/webhook/", {}, format="json")
        self.assertEqual(no_signature.status_code, 400)
        with override_settings(STRIPE_WEBHOOK_SECRET=""):
            self.assertEqual(self.webhook(payment.id, secret="").status_code, 503)
        self.webhook(payment.id, payment_status="unpaid")
        self.assertEqual(self.webhook("not-an-id").status_code, 200)
        self.assertEqual(self.guest_row().status, "pending")

    def test_opening_the_link_twice_reuses_the_page(self):
        self.join(self.create(**PAID))
        self.open_page()
        self.open_page()
        self.assertEqual(self.checkout.call_count, 1)

    def test_paying_twice_gives_one_payment_back(self):
        event = self.create(**PAID)
        self.join(event)
        first = self.open_page()
        Payment.objects.update(expires_at=timezone.now())
        second = self.open_page()
        self.assertNotEqual(first.id, second.id)
        self.webhook(first.id)
        self.webhook(second.id)
        states = set(Payment.objects.values_list("id", "status"))
        self.assertEqual(states, {(first.id, "paid"), (second.id, "refunded")})
        self.assertEqual(self.guest_row().status, "joined")

    def test_unpaid_place_goes_to_the_waiting_list(self):
        event = self.create(capacity=1, **PAID)
        self.join(event)
        late = self.open_page()
        self.guest.post(f"/e/{event.slug}/waitlist/", {"name": "W", "email": "w@b.com"}, format="json")
        events.update_places()
        self.assertEqual(self.guest_row("w@b.com").status, "waiting")
        Registration.objects.filter(email="guest@b.com").update(reserved_until=timezone.now())
        events.update_places()
        self.assertEqual(self.guest_row("w@b.com").status, "pending")
        self.assertEqual(mail.outbox[-1].subject, "Pay for your ticket: Music Night")
        # The first guest's money arrives too late, so it goes back.
        self.webhook(late.id)
        late.refresh_from_db()
        self.assertEqual((late.status, self.guest_row().status), ("refunded", "cancelled"))
        self.assertEqual(mail.outbox[-1].to, ["guest@b.com"])
        self.webhook(self.open_page("w@b.com").id)
        self.assertEqual(self.guest_row("w@b.com").status, "joined")

    def test_cancelled_ticket_is_refunded_until_the_event_starts(self):
        event = self.create(**PAID)
        payment = self.buy(event)
        code = self.guest_row().ticket_code
        now = timezone.now()
        Event.objects.update(starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=1))
        self.assertEqual(self.guest.post(f"/tickets/{code}/cancel/").status_code, 409)
        Event.objects.update(starts_at=now + timedelta(minutes=30))
        self.assertEqual(self.guest.post(f"/tickets/{code}/cancel/").status_code, 200)
        self.refund.assert_called_once_with(api_key="sk_test_x", payment_intent=f"pi_{payment.id}")
        payment.refresh_from_db()
        self.assertEqual(payment.status, "refunded")

    def test_cancelling_the_event_refunds_everyone(self):
        event = self.create(**PAID)
        self.buy(event, "a@b.com")
        self.buy(event, "b@b.com")
        self.join(event, "open@b.com")
        still_open = self.open_page("open@b.com")
        sales = self.client.get(f"/events/{event.id}/sales/").data
        self.assertEqual((sales["tickets_sold"], sales["sold_amount"]), (2, "100.00"))
        self.client.post(f"/events/{event.id}/cancel/")
        self.assertEqual(self.refund.call_count, 2)
        self.assertIn("money back", mail.outbox[-1].body)
        self.webhook(still_open.id)
        self.assertEqual(self.refund.call_count, 3)
        self.assertEqual(self.client.get(f"/events/{event.id}/sales/").data["refunded_amount"], "150.00")

    def test_failed_refund_is_tried_again(self):
        payment = self.buy(self.create(**PAID))
        with patch("payments.services.queue_task", return_value=False):
            events.cancel_registration(self.guest_row().ticket_code)
        services.retry_refunds()
        self.assertEqual(self.refund.call_count, 0)
        Payment.objects.update(updated_at=timezone.now() - timedelta(hours=1))
        self.refund.side_effect = stripe.InvalidRequestError("x", None, code="charge_already_refunded")
        services.retry_refunds()
        payment.refresh_from_db()
        self.assertEqual(payment.status, "refunded")

    def test_stripe_outage_can_be_retried(self):
        self.join(self.create(**PAID))
        self.checkout.side_effect = stripe.APIConnectionError("down")
        response = self.guest.get(f"/pay/{self.guest_row().ticket_code}/")
        self.assertEqual((response.status_code, response.json()["code"]), (503, "payment_unavailable"))
        self.checkout.side_effect = None
        self.open_page()

    def test_price_rules(self):
        for bad in ({"price": "50"}, {"price": "-1", "currency": "AED"}, {"price": "1", "currency": "AED"}, {"price": "50", "currency": "JPY"}):
            self.assertEqual(self.client.post("/events/", event_data(**bad), format="json").status_code, 400, bad)
        event = self.create(**PAID)
        url = f"/events/{event.id}/"
        self.assertEqual(self.client.patch(url, {"price": "60"}, format="json").status_code, 200)
        self.assertEqual(self.client.patch(url, {"currency": ""}, format="json").status_code, 400)
        self.join(event)
        self.assertEqual(self.client.patch(url, {"price": "70"}, format="json").status_code, 409)
        with override_settings(FEATURES={"events": True, "payments": False}):
            self.assertEqual(self.client.post("/events/", event_data(**PAID), format="json").status_code, 400)
            self.assertEqual(self.join(event, "x@b.com").data["code"], "event_closed")

    def test_only_the_owner_sees_sales(self):
        event = self.create(**PAID)
        events.add_helper(event, "helper@b.com")
        self.guest.force_authenticate(make_user("helper@b.com"))
        self.assertEqual(self.guest.get(f"/events/{event.id}/sales/").status_code, 404)


@override_settings(**ON)
class SameMomentPaymentTests(TransactionTestCase):
    def test_late_payments_for_the_last_place(self):
        """Six expired guests pay at once for one place: one ticket, five refunds."""
        event = events.publish(
            events.create_event(make_user(), **event_data(capacity=1, price=50, currency="AED"))
        )
        past = timezone.now() - timedelta(minutes=1)
        payments = [
            Payment.objects.create(
                registration=Registration.objects.create(
                    event=event, name="G", email=f"g{i}@b.com", status="pending", reserved_until=past
                ),
                amount=50, currency="AED", expires_at=past,
            )
            for i in range(6)
        ]

        def pay(payment):
            try:
                body, signature = signed(payment.id)
                services.handle_webhook(body.encode(), signature)
            finally:
                connection.close()

        with patch("payments.services.queue_task"), patch("events.services.queue_task"):
            with ThreadPoolExecutor(6) as pool:
                list(pool.map(pay, payments * 2))
        self.assertEqual(Registration.objects.filter(status="joined").count(), 1)
        self.assertEqual(Payment.objects.filter(status="paid").count(), 1)
        self.assertEqual(Payment.objects.filter(status="refunding").count(), 5)
