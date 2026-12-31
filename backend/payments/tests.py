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

from events import orders, services as events
from events.models import Event, Order, OrderItem, Registration
from events.tests import EventBase, event_data, make_user
from payments import services
from payments.models import Payment, Refund

# So that these tests also run while the feature is switched off
urlpatterns = [path("api/v1/", include("payments.urls")), path("", include("core.urls"))]

SECRET = "whsec_test"
ON = {
    "FEATURES": {"events": True, "payments": True},
    "STRIPE_SECRET_KEY": "sk_test_x",
    "STRIPE_WEBHOOK_SECRET": SECRET,
    "ROOT_URLCONF": "payments.tests",
    "ORDER_PAGE_URL": "http://testserver/go",
}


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
            ("old_refunds", "payments.stripe_api.stripe.Refund.list"),
        ):
            patcher = patch(target)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)
        self.checkout.return_value.url = "https://checkout.stripe.com/x"
        self.refund.return_value.status = "succeeded"
        self.old_refunds.return_value.data = []

    def create(self, price="50.00", currency="AED", **extra):
        event = super().create(publish=False, currency=currency, **extra)
        kind = event.ticket_types.get()
        url = f"/api/v1/events/{event.id}/ticket-types/{kind.id}/"
        response = self.client.patch(url, {"price": price}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        return events.publish(event)

    def open_page(self, email="guest@b.com"):
        response = self.confirm(email)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["checkout_url"], "https://checkout.stripe.com/x")
        return Payment.objects.filter(order__code=self.code(email)).first()

    def webhook(self, *args, **kwargs):
        body, signature = signed(*args, **kwargs)
        return self.guest.post(
            "/api/v1/payments/webhook/", body, content_type="application/json",
            HTTP_STRIPE_SIGNATURE=signature,
        )

    def buy(self, event, email="guest@b.com", quantity=1):
        kind = str(event.ticket_types.get().id)
        items = [{"ticket_type": kind, "quantity": quantity}]
        self.assertEqual(self.order(event, email, items=items).status_code, 202)
        payment = self.open_page(email)
        self.assertEqual(self.webhook(payment.id).status_code, 200)
        payment.refresh_from_db()
        return payment

    def refunded(self):
        return [call.kwargs["amount"] for call in self.refund.call_args_list]

    def test_tickets_only_after_payment(self):
        event = self.create()
        kind = str(event.ticket_types.get().id)
        free = self.add_type(event, "Child")
        self.assertEqual(self.guest.get(f"/api/v1/e/{event.slug}/").data["ticket_types"][1]["price"], "50.00")
        items = [{"ticket_type": kind, "quantity": 2}, {"ticket_type": free, "quantity": 1}]
        self.order(event, items=items)
        self.assertIn("100.00 AED", mail.outbox[0].body)
        payment = self.open_page()
        self.assertEqual(Registration.objects.count(), 0)
        sent = self.checkout.call_args.kwargs
        self.assertEqual(len(sent["line_items"]), 1)
        line = sent["line_items"][0]
        self.assertEqual(
            (line["quantity"], line["price_data"]["unit_amount"], line["price_data"]["currency"]),
            (2, 5000, "aed"),
        )
        self.assertEqual(payment.amount, 100)
        self.assertGreater(sent["expires_at"], time.time() + 30 * 60)
        self.assertGreater(Order.objects.get().reserved_until, payment.expires_at)
        self.assertEqual(self.webhook(payment.id).status_code, 200)
        self.assertEqual(mail.outbox[1].subject, "Your tickets: Music Night")
        self.assertEqual(Registration.objects.count(), 3)
        # The same message again changes nothing.
        self.webhook(payment.id)
        self.assertEqual((len(mail.outbox), Registration.objects.count(), self.refunded()), (2, 3, []))
        self.assertIsNone(self.confirm().data["checkout_url"])

    def test_page_sends_the_guest_to_stripe(self):
        self.order(self.create())
        response = self.guest.post(f"/go/{self.code()}/", {"action": "confirm"})
        self.assertEqual((response.status_code, response["Location"]), (303, "https://checkout.stripe.com/x"))
        self.assertEqual(self.checkout.call_args.kwargs["success_url"], f"http://testserver/go/{self.code()}/")
        self.assertContains(self.guest.get(f"/go/{self.code()}/"), "If you just paid")

    def test_fake_webhooks_are_refused(self):
        self.order(self.create())
        payment = self.open_page()
        self.assertEqual(self.webhook(payment.id, secret="wrong").status_code, 400)
        self.assertEqual(self.webhook(payment.id, when=int(time.time()) - 3600).status_code, 400)
        no_signature = self.guest.post("/api/v1/payments/webhook/", {}, format="json")
        self.assertEqual(no_signature.status_code, 400)
        with override_settings(STRIPE_WEBHOOK_SECRET=""):
            self.assertEqual(self.webhook(payment.id, secret="").status_code, 503)
        self.webhook(payment.id, payment_status="unpaid")
        self.assertEqual(self.webhook("not-an-id").status_code, 200)
        self.assertEqual((self.status(), Registration.objects.count()), ("paying", 0))

    def test_opening_the_link_twice_reuses_the_page(self):
        self.order(self.create())
        self.open_page()
        self.open_page()
        self.assertEqual(self.checkout.call_count, 1)

    def test_paying_twice_gives_one_payment_back(self):
        self.order(self.create())
        first = self.open_page()
        Payment.objects.update(expires_at=timezone.now())
        second = self.open_page()
        self.assertNotEqual(first.id, second.id)
        self.webhook(first.id)
        self.webhook(second.id)
        refund = Refund.objects.get()
        self.assertEqual((refund.payment_id, refund.status, refund.amount), (second.id, "done", 50))
        self.assertEqual((self.status(), Registration.objects.count()), ("confirmed", 1))
        # Cancelling afterwards returns the first payment, not the second again.
        self.guest.post(f"/api/v1/orders/{self.code()}/cancel/")
        self.assertEqual(set(Refund.objects.values_list("payment_id", flat=True)), {first.id, second.id})

    def test_unpaid_place_goes_to_the_waiting_list(self):
        event = self.create(capacity=1)
        self.order(event)
        late = self.open_page()
        self.order(event, "w@b.com", waitlist=True)
        self.confirm("w@b.com")
        orders.update_places()
        self.assertEqual(self.status("w@b.com"), "waiting")
        Order.objects.filter(email="guest@b.com").update(reserved_until=timezone.now())
        orders.update_places()
        self.assertEqual(self.status("w@b.com"), "paying")
        self.assertEqual(mail.outbox[-1].subject, "A place is free: Music Night")
        # The first guest's money arrives too late, so it goes back.
        self.webhook(late.id)
        self.assertEqual((self.refunded(), self.status()), ([5000], "cancelled"))
        self.assertEqual(mail.outbox[-1].to, ["guest@b.com"])
        self.webhook(self.open_page("w@b.com").id)
        self.assertEqual(self.status("w@b.com"), "confirmed")

    def test_each_cancelled_ticket_is_refunded_until_the_event_starts(self):
        event = self.create()
        payment = self.buy(event, quantity=3)
        codes = list(Registration.objects.values_list("ticket_code", flat=True))
        now = timezone.now()
        Event.objects.update(starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=1))
        self.assertEqual(self.guest.post(f"/api/v1/tickets/{codes[0]}/cancel/").status_code, 409)
        Event.objects.update(starts_at=now + timedelta(minutes=30))
        self.assertEqual(self.guest.post(f"/api/v1/tickets/{codes[0]}/cancel/").status_code, 200)
        self.assertEqual(self.guest.post(f"/api/v1/tickets/{codes[0]}/cancel/").status_code, 404)
        self.assertEqual(self.refunded(), [5000])
        self.assertEqual(self.refund.call_args.kwargs["payment_intent"], f"pi_{payment.id}")
        self.guest.post(f"/api/v1/orders/{self.code()}/cancel/")
        self.assertEqual(self.refunded(), [5000, 10000])
        self.assertEqual(self.status(), "cancelled")

    def test_cancelling_the_event_refunds_everyone_once(self):
        event = self.create()
        self.buy(event, "a@b.com", quantity=2)
        self.buy(event, "b@b.com")
        ticket = Registration.objects.filter(email="a@b.com").first().ticket_code
        self.guest.post(f"/api/v1/tickets/{ticket}/cancel/")
        self.order(event, "open@b.com")
        still_open = self.open_page("open@b.com")
        url = f"/api/v1/events/{event.id}/sales/"
        sales = self.client.get(url).data
        self.assertEqual((sales["received_amount"], sales["net_amount"]), ("150.00", "100.00"))
        self.assertEqual(sales["tickets"], [{"name": "Regular", "price": "50.00", "valid": 2}])
        self.client.post(f"/api/v1/events/{event.id}/cancel/")
        self.assertEqual(self.refunded(), [5000, 5000, 5000])
        self.assertIn("money back", mail.outbox[-1].body)
        # Nobody can get the money a second time.
        for email in ("a@b.com", "b@b.com"):
            self.assertEqual(self.guest.post(f"/api/v1/orders/{self.code(email)}/cancel/").status_code, 409)
        self.webhook(still_open.id)
        self.assertEqual(self.refunded(), [5000] * 4)
        self.assertEqual(self.client.get(url).data["net_amount"], "0.00")

    def test_failed_refund_is_tried_again_but_never_sent_twice(self):
        self.buy(self.create())
        with patch("payments.services.queue_task", return_value=False):
            orders.cancel_order(self.code())
        services.retry_refunds()
        self.assertEqual(self.refunded(), [])
        Refund.objects.update(created_at=timezone.now() - timedelta(hours=1))
        # Stripe did it before, but we never heard the answer.
        refund = Refund.objects.get()
        self.old_refunds.return_value.data = [
            stripe.Refund.construct_from({"status": "succeeded", "metadata": {}}, "x"),
            stripe.Refund.construct_from({"status": "succeeded", "metadata": {"refund_id": str(refund.id)}}, "x"),
        ]
        services.retry_refunds()
        refund.refresh_from_db()
        self.assertEqual((refund.status, self.refunded()), ("done", []))

    def test_places_are_not_kept_forever_without_paying(self):
        self.order(self.create())
        for _ in range(3):
            self.open_page()
            Payment.objects.update(expires_at=timezone.now())
        kept_until = Order.objects.get().reserved_until
        response = self.confirm()
        self.assertEqual((response.status_code, response.data["code"]), (404, "invalid_order"))
        self.assertEqual(Order.objects.get().reserved_until, kept_until)

    def test_stripe_outage_can_be_retried(self):
        self.order(self.create())
        self.checkout.side_effect = stripe.APIConnectionError("down")
        response = self.confirm()
        self.assertEqual((response.status_code, response.json()["code"]), (503, "payment_unavailable"))
        self.checkout.side_effect = None
        self.open_page()

    def test_price_rules(self):
        event = self.create()
        url = f"/api/v1/events/{event.id}/ticket-types/"
        for bad in ("-1", "1", "abc"):
            self.assertEqual(self.client.post(url, {"name": "X", "price": bad}, format="json").status_code, 400, bad)
        self.assertEqual(self.client.patch(f"/api/v1/events/{event.id}/", {"currency": ""}, format="json").status_code, 400)
        no_currency = super().create(publish=False)
        response = self.client.post(f"/api/v1/events/{no_currency.id}/ticket-types/", {"name": "X", "price": "50"}, format="json")
        self.assertEqual(response.data["code"], "invalid_price")
        # A new price does not affect someone who already ordered.
        self.order(event)
        kind = event.ticket_types.get()
        self.assertEqual(self.client.patch(f"{url}{kind.id}/", {"price": "70"}, format="json").status_code, 200)
        self.assertEqual(self.open_page().amount, 50)
        self.assertEqual(self.client.patch(f"/api/v1/events/{event.id}/", {"currency": "USD"}, format="json").status_code, 409)
        with override_settings(FEATURES={"events": True, "payments": False}):
            self.assertEqual(self.order(event, "x@b.com").data["code"], "event_closed")

    def test_only_the_owner_sees_sales(self):
        event = self.create()
        events.add_helper(event, "helper@b.com")
        self.guest.force_authenticate(make_user("helper@b.com"))
        self.assertEqual(self.guest.get(f"/api/v1/events/{event.id}/sales/").status_code, 404)


@override_settings(**ON)
class SameMomentPaymentTests(TransactionTestCase):
    def test_late_payments_for_the_last_place(self):
        """Six expired guests pay at once for one place: one ticket, five refunds."""
        event = events.create_event(make_user(), **event_data(capacity=1, currency="AED"))
        kind = event.ticket_types.get()
        events.save_ticket_type(event, kind, price=50)
        event = events.publish(event)
        past = timezone.now() - timedelta(minutes=1)
        payments = []
        for i in range(6):
            order = Order.objects.create(
                event=event, name="G", email=f"g{i}@b.com", status="paying", reserved_until=past
            )
            OrderItem.objects.create(order=order, ticket_type=kind, quantity=1, unit_price=50)
            payments.append(Payment.objects.create(order=order, amount=50, currency="AED", expires_at=past))

        def pay(payment):
            try:
                body, signature = signed(payment.id)
                services.handle_webhook(body.encode(), signature)
            finally:
                connection.close()

        with patch("payments.services.queue_task"), patch("events.orders.queue_task"):
            with ThreadPoolExecutor(6) as pool:
                list(pool.map(pay, payments * 2))
        self.assertEqual(Registration.objects.filter(status="joined").count(), 1)
        self.assertEqual(Payment.objects.filter(status="paid").count(), 6)
        self.assertEqual(Refund.objects.count(), 5)
