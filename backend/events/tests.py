import io
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch
from celery import current_app
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient
from accounts.models import EventQuota, User
from events import orders, services, tasks
from events.exceptions import EventFullError, EventLimitError
from events.models import Event, Order, Registration, TicketType


def make_user(email="owner@b.com", **extra):
    return User.objects.create_user(
        email=email, password="Passw0rd!", **{"is_verified": True, **extra}
    )


def event_data(**extra):
    start = timezone.now() + timedelta(days=7)
    return {"title": "Music Night", "starts_at": start, "ends_at": start + timedelta(hours=3), **extra}


class EventBase(TestCase):
    def setUp(self):
        cache.clear()
        throttle = patch("rest_framework.throttling.ScopedRateThrottle.allow_request", return_value=True)
        self.throttle = throttle.start()
        self.addCleanup(patch.stopall)
        current_app.conf.task_always_eager = True
        self.addCleanup(setattr, current_app.conf, "task_always_eager", False)
        self.owner = make_user()
        self.client = APIClient()
        self.client.force_authenticate(self.owner)
        self.guest = APIClient()

    def create(self, publish=True, **extra):
        response = self.client.post("/api/v1/events/", event_data(**extra), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        event = Event.objects.get(id=response.data["id"])
        return services.publish(event) if publish else event

    def order(self, event, email="guest@b.com", name="Sara", waitlist=False, **data):
        """Fill in the form. Only sends an email."""
        url = f"/api/v1/e/{event.slug}/{'waitlist' if waitlist else 'join'}/"
        return self.guest.post(url, {"name": name, "email": email, **data}, format="json")

    def code(self, email="guest@b.com"):
        return Order.objects.filter(email=email).latest("created_at").code

    def confirm(self, email="guest@b.com", **data):
        """Use the link in the email."""
        return self.guest.post(f"/api/v1/orders/{self.code(email)}/confirm/", data, format="json")

    def join(self, event, email="guest@b.com", name="Sara", **data):
        response = self.order(event, email, name, **data)
        return self.confirm(email) if response.status_code == 202 else response

    def add_type(self, event, name, **data):
        response = self.client.post(f"/api/v1/events/{event.id}/ticket-types/", {"name": name, **data}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["id"]

    def status(self, email="guest@b.com"):
        return Order.objects.filter(email=email).latest("created_at").status

    def check_in(self, event, code):
        return self.client.post(f"/api/v1/events/{event.id}/check-in/", {"ticket_code": code}, format="json")


class EventTests(EventBase):
    def test_full_flow(self):
        event = self.create(publish=False, venue="Dhaka's Hall")
        self.assertEqual(self.guest.get(f"/api/v1/e/{event.slug}/").status_code, 404)
        self.assertEqual(self.client.post(f"/api/v1/events/{event.id}/publish/").status_code, 200)
        self.assertEqual(self.guest.get(f"/api/v1/e/{event.slug}/").data["title"], "Music Night")
        response = self.order(event)
        self.assertEqual(response.status_code, 202)
        # Typing an email address takes no place and gives no ticket.
        self.assertEqual(Registration.objects.count(), 0)
        self.assertNotIn(self.code(), str(response.data))
        self.assertIn(self.code(), mail.outbox[0].body)
        self.assertEqual(self.confirm().data["status"], "confirmed")
        code = Registration.objects.get().ticket_code
        message = mail.outbox[1]
        self.assertIn(code, message.body)
        self.assertIn("Dhaka's Hall", message.body)
        picture = message.attachments[0]
        self.assertEqual((picture.get_filename(), picture["Content-ID"]), ("ticket-1.png", "<ticket-1>"))
        self.assertTrue(picture.get_payload(decode=True).startswith(b"\x89PNG"))
        self.assertEqual(self.guest.get(f"/api/v1/tickets/{code}/").data["name"], "Sara")
        guests = self.client.get(f"/api/v1/events/{event.id}/guests/")
        self.assertEqual(guests.data["count"], 1)
        self.assertNotIn(code, str(guests.data))
        self.assertEqual(self.check_in(event, code).status_code, 200)
        again = self.check_in(event, code)
        self.assertEqual((again.status_code, again.data["code"]), (409, "already_checked_in"))

    def test_other_users_cannot_touch_the_event(self):
        event = self.create()
        self.join(event)
        code = Registration.objects.get().ticket_code
        other = APIClient()
        other.force_authenticate(make_user("other@b.com"))
        url = f"/api/v1/events/{event.id}/"
        self.assertEqual(other.get("/api/v1/events/").data["count"], 0)
        results = [
            other.get(url),
            other.patch(url, {"title": "x"}, format="json"),
            other.delete(url),
            other.post(f"{url}publish/"),
            other.post(f"{url}cancel/"),
            other.get(f"{url}guests/"),
            other.post(f"{url}check-in/", {"ticket_code": code}, format="json"),
        ]
        self.assertEqual({r.status_code for r in results}, {404})
        self.assertEqual(self.guest.get("/api/v1/events/").status_code, 401)
        unverified = APIClient()
        unverified.force_authenticate(make_user("new@b.com", is_verified=False))
        self.assertEqual(unverified.post("/api/v1/events/", event_data(), format="json").status_code, 403)

    def test_ticket_only_works_at_its_own_event(self):
        first, second = self.create(), self.create()
        self.join(first)
        response = self.check_in(second, Registration.objects.get().ticket_code)
        self.assertEqual((response.status_code, response.data["code"]), (404, "invalid_ticket"))

    def test_limit_counts_only_active_events(self):
        drafts = [self.create(publish=False) for _ in range(3)]
        response = self.client.post("/api/v1/events/", event_data(), format="json")
        self.assertEqual((response.status_code, response.data["code"]), (403, "event_limit"))
        self.assertEqual(self.client.delete(f"/api/v1/events/{drafts[0].id}/").status_code, 204)
        event = self.create()
        self.assertEqual(self.client.delete(f"/api/v1/events/{event.id}/").status_code, 409)
        # A cancelled and an ended event do not count any more.
        self.client.post(f"/api/v1/events/{event.id}/cancel/")
        ended = self.create()
        past = timezone.now() - timedelta(days=1)
        Event.objects.filter(id=ended.id).update(starts_at=past - timedelta(hours=1), ends_at=past)
        self.create()
        # An ended event cannot be moved to the future to get around the limit.
        response = self.client.patch(f"/api/v1/events/{ended.id}/", event_data(), format="json")
        self.assertEqual(response.status_code, 409)

    def test_validation_and_protected_fields(self):
        start = timezone.now()
        for bad in (
            {"ends_at": start},
            {"starts_at": start - timedelta(days=1)},
            {"timezone": "Mars/Base"},
            {"capacity": 0},
            {"title": ""},
            {"category": "nonsense"},
            {"online_url": "javascript:alert(1)"},
        ):
            response = self.client.post("/api/v1/events/", event_data(**bad), format="json")
            self.assertEqual(response.status_code, 400, bad)
        event = self.create(publish=False, title="Line\nBreak", status="published")
        self.assertEqual((event.title, event.status), ("Line Break", "draft"))

    def test_capacity_and_asking_twice(self):
        event = self.create(capacity=1)
        first, repeat = self.order(event), self.order(event, email="GUEST@b.com")
        self.assertEqual((first.status_code, first.data), (repeat.status_code, repeat.data))
        self.assertEqual((Order.objects.count(), len(mail.outbox)), (1, 1))
        # Not confirmed yet, so someone else can still take the place.
        self.assertEqual(self.join(event, "fast@b.com").data["status"], "confirmed")
        late = self.confirm()
        self.assertEqual((late.status_code, late.data["code"]), (409, "event_full"))
        self.assertEqual(self.order(event, email="x@b.com").data["code"], "event_full")
        self.assertEqual(self.confirm("fast@b.com").status_code, 200)
        self.assertEqual(Registration.objects.count(), 1)

    def test_old_requests_are_deleted(self):
        event = self.create()
        self.order(event)
        Order.objects.update(requested_at=timezone.now() - timedelta(hours=25))
        self.assertEqual(self.confirm().status_code, 404)
        orders.update_places()
        self.assertEqual(Order.objects.count(), 0)

    def test_cannot_lower_capacity_below_guests(self):
        event = self.create()
        self.join(event, "a@b.com")
        self.join(event, "b@b.com")
        url = f"/api/v1/events/{event.id}/"
        self.assertEqual(self.client.patch(url, {"capacity": 1}, format="json").status_code, 409)
        self.assertEqual(self.client.patch(url, {"capacity": 2}, format="json").status_code, 200)

    def test_guest_cancels_and_joins_again_with_new_ticket(self):
        event = self.create(capacity=1)
        self.join(event)
        old = Registration.objects.get().ticket_code
        self.assertEqual(self.guest.post(f"/api/v1/tickets/{old}/cancel/").status_code, 200)
        self.assertEqual(self.check_in(event, old).status_code, 404)
        self.assertEqual(self.confirm().status_code, 404)
        self.assertEqual(self.join(event).data["status"], "confirmed")
        new = Registration.objects.get(status="joined").ticket_code
        self.assertNotEqual(old, new)
        self.assertIn(new, mail.outbox[-1].body)

    def test_cancelling_event_tells_guests_and_closes_it(self):
        event = self.create()
        self.join(event)
        self.assertEqual(self.client.post(f"/api/v1/events/{event.id}/cancel/").status_code, 200)
        self.assertEqual(mail.outbox[-1].subject, "Cancelled: Music Night")
        self.assertEqual(self.order(event, "x@b.com").data["code"], "event_closed")
        self.assertEqual(self.check_in(event, Registration.objects.get().ticket_code).status_code, 409)

    def test_join_can_be_retried_when_email_queue_is_down(self):
        event = self.create()
        with patch("events.orders.queue_task", return_value=False):
            self.assertEqual(self.order(event).status_code, 503)
        self.assertEqual(self.order(event).status_code, 202)
        self.assertEqual(len(mail.outbox), 1)

    def test_join_is_rate_limited(self):
        event = self.create()
        patch.stopall()
        codes = [self.order(event, f"g{i}@b.com").status_code for i in range(11)]
        self.assertEqual(codes, [202] * 10 + [429])

    def test_cover_image_is_checked(self):
        def upload(name, content):
            return self.client.post("/api/v1/events/", event_data(cover_image=SimpleUploadedFile(name, content)), format="multipart")
        self.assertEqual(upload("x.png", b"<script>").status_code, 400)
        gif = io.BytesIO()
        Image.new("RGB", (5, 5)).save(gif, "GIF")
        self.assertEqual(upload("x.png", gif.getvalue()).status_code, 400)
        png = io.BytesIO()
        Image.new("RGB", (5, 5)).save(png, "PNG")
        with patch("django.core.files.storage.FileSystemStorage._save", side_effect=lambda name, content: name):
            response = upload("../my name.png", png.getvalue())
        self.assertEqual(response.status_code, 201, response.data)
        self.assertNotIn("my", response.data["cover_image"].rsplit("/", 1)[-1])


class EmailLookTests(EventBase):
    """Every event email, made from the real templates."""

    def html(self, task, order, **with_order):
        Order.objects.filter(pk=order.pk).update(**with_order)
        task(order_id=str(order.pk))
        message = mail.outbox[-1].message()  # also proves that it can be sent
        return mail.outbox[-1].alternatives[0][0], message

    def test_all_emails(self):
        event = self.create(title="<b>Party</b>", city="Dubai")
        self.join(event, name="Sara <i>")
        order = Order.objects.get()
        soon = {"reserved_until": timezone.now() + timedelta(hours=2)}
        for task, status, words in (
            (tasks.send_confirm_email, "new", "You do not have a place yet"),
            (tasks.send_waitlist_email, "waiting", "Leave the waiting list"),
            (tasks.send_offer_email, "paying", "We keep it for you until"),
            (tasks.send_tickets_email, "confirmed", "You are going"),
            (tasks.send_reminder_email, "confirmed", "it starts soon"),
            (tasks.send_change_email, "confirmed", "Your tickets are still valid"),
            (tasks.send_cancellation_email, "confirmed", "no longer valid"),
            (tasks.send_refund_email, "cancelled", "back in full"),
        ):
            html, _ = self.html(task, order, status=status, **(soon if status == "paying" else {}))
            self.assertIn(words, html)
            self.assertIn("&lt;b&gt;Party", html)
            self.assertNotIn("<b>Party", html)
            self.assertNotIn("<i>", html)
            self.assertNotIn("{%", html)

    def test_times_are_in_the_time_zone_of_the_event(self):
        start = (timezone.now() + timedelta(days=7)).replace(hour=16, minute=0)  # 8 pm in Dubai
        event = self.create(timezone="Asia/Dubai", starts_at=start, ends_at=start + timedelta(hours=2))
        self.order(event)
        message = mail.outbox[-1]
        self.assertIn("20:00 (Asia/Dubai)", message.body)
        self.assertIn("8:00 pm</strong> (Asia/Dubai)", message.alternatives[0][0])
        self.assertContains(self.guest.get(f"/go/{self.code()}/"), "20:00 (Asia/Dubai)")
        until = start - timedelta(hours=1)
        html, _ = self.html(tasks.send_offer_email, Order.objects.get(), status="paying", reserved_until=until)
        self.assertIn("7:00 pm</strong> (Asia/Dubai)", html)

    def test_every_qr_code_is_inside_the_email(self):
        event = self.create()
        kind = str(event.ticket_types.get().id)
        self.join(event, items=[{"ticket_type": kind, "quantity": 3}])
        html, message = self.html(tasks.send_tickets_email, Order.objects.get())
        self.assertEqual(message.get_content_type(), "multipart/related")
        sent = [part["Content-ID"].strip("<>") for part in message.walk() if part["Content-ID"]]
        self.assertEqual(sent, ["ticket-1", "ticket-2", "ticket-3"])
        self.assertEqual(re.findall(r'src="cid:([^"]+)"', html), sent)


class TicketTypeTests(EventBase):
    def test_group_order_with_two_types(self):
        event = self.create(capacity=10)
        vip = self.add_type(event, "VIP", places=2)
        regular = str(event.ticket_types.get(name="Regular").id)
        self.assertEqual(self.order(event).data["code"], "choose_ticket_type")
        items = [{"ticket_type": regular, "quantity": 3}, {"ticket_type": vip, "quantity": 2}]
        done = self.join(event, items=items)
        self.assertEqual((done.data["status"], len(done.data["tickets"])), ("confirmed", 5))
        self.assertEqual(len(mail.outbox[-1].attachments), 5)
        page = self.guest.get(f"/api/v1/e/{event.slug}/").data["ticket_types"]
        self.assertEqual({k["name"]: k["sold_out"] for k in page}, {"Regular": False, "VIP": True})
        full = self.order(event, "x@b.com", items=[{"ticket_type": vip, "quantity": 1}])
        self.assertEqual(full.data["code"], "event_full")
        # Each ticket is checked in and cancelled on its own.
        codes = [ticket["ticket_code"] for ticket in done.data["tickets"]]
        self.assertEqual(self.check_in(event, codes[0]).status_code, 200)
        self.assertEqual(self.guest.post(f"/api/v1/tickets/{codes[1]}/cancel/").status_code, 200)
        self.assertEqual(self.status(), "confirmed")
        # The whole order cannot be cancelled once someone is inside.
        self.assertEqual(self.guest.post(f"/api/v1/orders/{self.code()}/cancel/").data["code"], "already_checked_in")

    def test_one_email_can_have_ten_tickets(self):
        event = self.create()
        kind = str(event.ticket_types.get().id)
        many = lambda n: [{"ticket_type": kind, "quantity": n}]
        self.assertEqual(self.order(event, items=many(11)).status_code, 400)
        self.assertEqual(self.order(event, items=many(6) * 2).data["code"], "too_many_tickets")
        self.assertEqual(self.join(event, items=many(8)).status_code, 200)
        self.assertEqual(self.join(event, items=many(3)).data["code"], "too_many_tickets")
        self.assertEqual(self.join(event, items=many(2)).status_code, 200)

    def test_types_of_other_events_and_closed_sales_are_refused(self):
        event, other = self.create(), self.create()
        foreign = str(other.ticket_types.get().id)
        items = [{"ticket_type": foreign, "quantity": 1}]
        self.assertEqual(self.order(event, items=items).data["code"], "event_closed")
        self.assertEqual(self.client.get(f"/api/v1/events/{event.id}/ticket-types/{foreign}/").status_code, 404)
        self.order(event)
        TicketType.objects.update(sales_end=timezone.now())
        self.assertEqual(self.order(event, "x@b.com").data["code"], "event_closed")
        self.assertEqual(self.confirm().data["code"], "event_closed")
        TicketType.objects.update(sales_end=None, sales_start=timezone.now() + timedelta(days=1))
        self.assertFalse(self.guest.get(f"/api/v1/e/{event.slug}/").data["ticket_types"][0]["on_sale"])

    def test_organizer_edits_types(self):
        event = self.create()
        url = f"/api/v1/events/{event.id}/ticket-types/"
        self.join(event)
        used = f"{url}{event.ticket_types.get().id}/"
        self.assertEqual(self.client.delete(used).status_code, 409)
        vip = f"{url}{self.add_type(event, 'VIP')}/"
        self.assertEqual(self.client.delete(used).status_code, 409)
        self.assertEqual(self.client.delete(vip).status_code, 204)
        self.assertEqual(self.client.post(url, {"name": "Regular"}, format="json").status_code, 409)
        self.assertEqual(self.client.patch(used, {"places": 0}, format="json").status_code, 409)
        self.assertEqual(self.client.patch(used, {"places": 1}, format="json").status_code, 200)
        now = timezone.now()
        wrong = {"sales_start": now, "sales_end": now - timedelta(days=1)}
        self.assertEqual(self.client.patch(used, wrong, format="json").status_code, 400)
        # Paid types need the payments feature.
        with self.settings(FEATURES={"events": True, "payments": False}):
            self.assertEqual(self.client.post(url, {"name": "Paid", "price": "50"}, format="json").status_code, 400)
        other = APIClient()
        other.force_authenticate(make_user("other@b.com"))
        for response in (other.get(url), other.post(url, {"name": "X"}, format="json"), other.delete(used), other.get(f"/api/v1/events/{event.id}/orders/")):
            self.assertEqual(response.status_code, 404)


class DiscoverTests(EventBase):
    def titles(self, query=""):
        response = self.guest.get(f"/api/v1/discover/{query}")
        self.assertEqual(response.status_code, 200, response.data)
        return [event["title"] for event in response.data["results"]]

    def test_only_public_published_future_events(self):
        self.create(title="Secret")
        self.create(title="Draft", publish=False, visibility="public")
        shown = self.create(title="Shown", visibility="public", online_url="https://meet.example/abc")
        self.assertEqual(self.titles(), ["Shown"])
        self.assertNotIn("meet.example", str(self.guest.get("/api/v1/discover/").data))
        self.assertNotIn("meet.example", str(self.guest.get(f"/api/v1/e/{shown.slug}/").data))
        past = timezone.now() - timedelta(days=1)
        Event.objects.update(starts_at=past - timedelta(hours=1), ends_at=past)
        self.assertEqual(self.titles(), [])

    def test_search_and_filters(self):
        public = {"visibility": "public"}
        self.create(title="Jazz Night", category="music", city="Dubai", **public)
        self.create(title="Code Day", category="tech", city="Dhaka", format="online", **public)
        for query, expected in {
            "?search=night+dubai": ["Jazz Night"],
            "?search=night+dhaka": [],
            "?category=tech": ["Code Day"],
            "?city=dubai": ["Jazz Night"],
            "?format=online&free=true": ["Code Day"],
            "?free=false": [],
            "?starts_after=2099-01-01T00:00:00Z": [],
            "?starts_before=2099-01-01T00:00:00%2B04:00&category=music": ["Jazz Night"],
        }.items():
            self.assertEqual(self.titles(query), expected, query)
        for bad in ("tomorrow", "2027-99-99T00:00:00Z"):
            self.assertEqual(self.guest.get(f"/api/v1/discover/?starts_after={bad}").status_code, 400)

    def test_online_link_is_only_for_ticket_holders(self):
        event = self.create(format="online", online_url="https://meet.example/abc")
        self.order(event)
        self.assertNotIn("meet.example", mail.outbox[-1].body)
        self.confirm()
        self.assertIn("meet.example", mail.outbox[-1].body)
        code = Registration.objects.get().ticket_code
        self.assertIn("meet.example", self.guest.get(f"/api/v1/tickets/{code}/").data["online_url"])
        self.guest.post(f"/api/v1/tickets/{code}/cancel/")
        self.assertEqual(self.guest.get(f"/api/v1/tickets/{code}/").data["online_url"], "")


class MyOrdersTests(EventBase):
    url = "/api/v1/my/orders/"

    def account(self, email="guest@b.com", **extra):
        client = APIClient()
        client.force_authenticate(make_user(email, **extra))
        return client

    def test_shows_only_orders_of_my_proven_email(self):
        event = self.create()
        kind = str(event.ticket_types.get().id)
        self.join(event, items=[{"ticket_type": kind, "quantity": 2}])
        self.join(event, "other@b.com")
        found = self.account().get(self.url).data
        self.assertEqual((found["count"], found["results"][0]["ticket_count"]), (1, 2))
        self.assertEqual(found["results"][0]["code"], self.code())
        self.assertNotIn(self.code("other@b.com"), str(found))
        self.guest.post(f"/api/v1/tickets/{Registration.objects.filter(email='guest@b.com').first().ticket_code}/cancel/")
        client = APIClient()
        client.force_authenticate(User.objects.get(email="guest@b.com"))
        self.assertEqual(client.get(self.url).data["results"][0]["ticket_count"], 1)
        self.guest.post(f"/api/v1/orders/{self.code()}/cancel/")
        self.assertEqual(client.get(self.url).data["count"], 0)

    def test_unconfirmed_orders_and_unproven_accounts(self):
        event = self.create()
        self.order(event)
        self.assertEqual(self.account().get(self.url).data["count"], 0)
        self.confirm()
        User.objects.filter(email="guest@b.com").update(is_verified=False)
        unproven = APIClient()
        unproven.force_authenticate(User.objects.get(email="guest@b.com"))
        self.assertEqual(unproven.get(self.url).status_code, 403)
        self.assertEqual(self.guest.get(self.url).status_code, 401)
        phone = APIClient()
        phone.force_authenticate(make_user(email=None, phone="01712345678"))
        self.assertEqual(phone.get(self.url).data["count"], 0)


class OrderPageTests(EventBase):
    def test_opening_the_page_changes_nothing_but_the_button_does(self):
        event = self.create(title="<b>Party</b>", capacity=1)
        self.order(event)
        url = f"/go/{self.code()}/"
        page = self.guest.get(url)
        self.assertContains(page, "Get my tickets")
        self.assertContains(page, "&lt;b&gt;Party")
        self.assertEqual(self.status(), "new")
        self.assertRedirects(self.guest.post(url, {"action": "confirm"}), url, 303)
        self.assertContains(self.guest.get(url), Registration.objects.get().ticket_code)
        self.guest.post(url, {"action": "cancel"})
        self.assertEqual(self.status(), "cancelled")
        self.assertContains(self.guest.get(url), "This order is cancelled")
        self.assertContains(self.guest.get("/go/wrong/"), "not valid", status_code=404)

    def test_only_the_buttons_are_limited(self):
        patch.stopall()
        url = "/go/wrong/"
        self.assertEqual({self.guest.get(url).status_code for _ in range(12)}, {404})
        codes = [self.guest.post(url, {"action": "confirm"}).status_code for _ in range(11)]
        self.assertEqual(codes, [404] * 10 + [429])

    def test_page_offers_the_waiting_list_when_full(self):
        event = self.create(capacity=1)
        self.order(event)
        self.join(event, "fast@b.com")
        url = f"/go/{self.code()}/"
        full = self.guest.post(url, {"action": "confirm"})
        self.assertContains(full, "Join the waiting list", status_code=409)
        self.guest.post(url, {"action": "waitlist"})
        self.assertEqual(self.status(), "waiting")


class DoorTests(EventBase):
    def door(self, email="helper@b.com", **extra):
        client = APIClient()
        client.force_authenticate(make_user(email, **extra))
        return client

    def test_helper_can_check_in_but_not_manage(self):
        event = self.create()
        self.join(event)
        url = f"/api/v1/events/{event.id}/"
        helper = self.door()
        self.assertEqual(helper.get(f"{url}guests/").status_code, 404)
        added = self.client.post(f"{url}helpers/", {"email": "Helper@B.com"}, format="json")
        self.assertEqual(added.status_code, 201, added.data)
        self.assertEqual(helper.get("/api/v1/events/helping/").data["results"][0]["id"], str(event.id))
        guest = helper.get(f"{url}guests/").data["results"][0]
        done = helper.post(f"{url}check-in/", {"guest_id": guest["id"]}, format="json")
        self.assertEqual(done.status_code, 200, done.data)
        refused = [
            helper.get(url),
            helper.patch(url, {"title": "x"}, format="json"),
            helper.post(f"{url}cancel/"),
            helper.get(f"{url}guests/export/"),
            helper.get(f"{url}helpers/"),
            helper.post(f"{url}helpers/", {"email": "x@b.com"}, format="json"),
            helper.delete(f"{url}helpers/{added.data['id']}/"),
        ]
        self.assertEqual({r.status_code for r in refused}, {404})
        self.assertEqual(self.client.delete(f"{url}helpers/{added.data['id']}/").status_code, 204)
        self.assertEqual(helper.get(f"{url}guests/").status_code, 404)

    def test_unverified_or_other_event_helper_is_refused(self):
        first, second = self.create(), self.create()
        services.add_helper(first, "helper@b.com")
        self.assertEqual(self.door().get(f"/api/v1/events/{second.id}/guests/").status_code, 404)
        User.objects.filter(email="helper@b.com").delete()
        client = self.door(is_verified=False)
        self.assertEqual(client.get(f"/api/v1/events/{first.id}/guests/").status_code, 403)

    def test_check_in_needs_exactly_one_kind_of_id(self):
        event = self.create()
        for body in ({}, {"ticket_code": "x", "guest_id": str(event.id)}):
            response = self.client.post(f"/api/v1/events/{event.id}/check-in/", body, format="json")
            self.assertEqual(response.status_code, 400)

    def test_guest_search_and_export(self):
        event = self.create()
        self.join(event, "sara@b.com", "Sara")
        self.join(event, "omar@b.com", "=HYPERLINK(1)")
        url = f"/api/v1/events/{event.id}/guests/"
        self.assertEqual(self.client.get(f"{url}?search=SAR").data["count"], 1)
        self.assertEqual(self.client.get(f"{url}?checked_in=true").data["count"], 0)
        self.assertEqual(self.client.get(f"{url}?status=joined&checked_in=false").data["count"], 2)
        export = self.client.get(f"{url}export/")
        text = export.content.decode("utf-8-sig")
        self.assertIn("sara@b.com", text)
        self.assertIn("'=HYPERLINK(1)", text)
        self.assertNotIn(Registration.objects.first().ticket_code, text)

    def test_reminder_is_sent_once_one_day_before(self):
        event = self.create()
        self.join(event)
        orders.send_reminders()
        self.assertEqual(len(mail.outbox), 2)
        start = timezone.now() + timedelta(hours=20)
        Event.objects.update(starts_at=start, ends_at=start + timedelta(hours=2))
        Order.objects.update(confirmed_at=timezone.now() - timedelta(days=3))
        self.join(event, "late@b.com")
        orders.send_reminders()
        orders.send_reminders()
        self.assertEqual([m.subject for m in mail.outbox[4:]], ["Reminder: Music Night"])
        self.assertEqual(mail.outbox[-1].to, ["guest@b.com"])

    def test_guests_hear_about_important_changes_only(self):
        event = self.create(venue="Hall A")
        self.join(event)
        url = f"/api/v1/events/{event.id}/"
        self.client.patch(url, {"description": "New", "venue": "Hall A"}, format="json")
        self.assertEqual(len(mail.outbox), 2)
        self.client.patch(url, {"venue": "Hall B"}, format="json")
        self.assertEqual(mail.outbox[-1].subject, "New details: Music Night")
        self.assertIn("Hall B", mail.outbox[-1].body)


class WaitlistTests(EventBase):
    def wait(self, event, email, **data):
        response = self.order(event, email, waitlist=True, **data)
        return self.confirm(email) if response.status_code == 202 else response

    def test_next_in_line_gets_the_free_place(self):
        event = self.create(capacity=1)
        self.assertEqual(self.wait(event, "w1@b.com").data["code"], "event_not_full")
        self.join(event)
        for email in ("w1@b.com", "w2@b.com"):
            self.assertEqual(self.wait(event, email).data["status"], "waiting")
        self.guest.post(f"/api/v1/orders/{self.code()}/cancel/")
        self.assertEqual((self.status("w1@b.com"), self.status("w2@b.com")), ("confirmed", "waiting"))
        self.assertEqual((mail.outbox[-1].to, mail.outbox[-1].subject), (["w1@b.com"], "Your tickets: Music Night"))
        listed = self.client.get(f"/api/v1/events/{event.id}/orders/?status=waiting").data
        self.assertEqual([o["email"] for o in listed["results"]], ["w2@b.com"])
        self.assertNotIn(self.code("w2@b.com"), str(listed))

    def test_unproven_email_is_not_on_the_list(self):
        event = self.create(capacity=1)
        self.join(event)
        self.order(event, "fake@b.com", waitlist=True)
        self.guest.post(f"/api/v1/orders/{self.code()}/cancel/")
        self.assertEqual(self.status("fake@b.com"), "new")

    def test_more_capacity_helps_the_list_and_nobody_can_jump_it(self):
        event = self.create(capacity=1)
        self.join(event)
        self.wait(event, "w1@b.com")
        Event.objects.update(capacity=2)
        self.assertEqual(self.order(event, "new@b.com").data["code"], "event_full")
        self.client.patch(f"/api/v1/events/{event.id}/", {"capacity": 3}, format="json")
        self.assertEqual(self.status("w1@b.com"), "confirmed")
        self.assertEqual(self.join(event, "new@b.com").status_code, 200)

    def test_group_that_does_not_fit_does_not_block_others(self):
        event = self.create(capacity=2)
        kind = str(event.ticket_types.get().id)
        two = [{"ticket_type": kind, "quantity": 2}]
        self.join(event, items=two)
        self.wait(event, "group@b.com", items=two)
        self.wait(event, "single@b.com")
        code = Registration.objects.first().ticket_code
        self.guest.post(f"/api/v1/tickets/{code}/cancel/")
        self.assertEqual((self.status("group@b.com"), self.status("single@b.com")), ("waiting", "confirmed"))

    def test_tickets_are_sent_later_when_the_queue_was_down(self):
        event = self.create(capacity=1)
        self.join(event)
        self.wait(event, "w1@b.com")
        with patch("events.orders.queue_task", return_value=False):
            orders.cancel_order(self.code())
        sent = len(mail.outbox)
        orders.update_places()
        orders.update_places()
        self.assertEqual(len(mail.outbox), sent + 1)
        self.assertEqual(mail.outbox[-1].to, ["w1@b.com"])


class SameMomentTests(TransactionTestCase):
    """Real parallel requests, to prove that limits hold."""

    def run_parallel(self, function, count=6):
        def call(i):
            try:
                return function(i) and "ok"
            except (EventFullError, EventLimitError):
                return "refused"
            finally:
                connection.close()
        with ThreadPoolExecutor(count) as pool:
            return sorted(pool.map(call, range(count)))

    def test_last_place_is_given_once(self):
        event = services.publish(services.create_event(make_user(), **event_data(capacity=1)))
        with patch("events.orders.queue_task", return_value=True):
            codes = [orders.place_order(event, name="G", email=f"g{i}@b.com").code for i in range(6)]
            results = self.run_parallel(lambda i: orders.confirm_order(codes[i]))
        self.assertEqual(results, ["ok"] + ["refused"] * 5)
        self.assertEqual(Registration.objects.count(), 1)

    def test_using_the_link_many_times_gives_one_ticket(self):
        event = services.publish(services.create_event(make_user(), **event_data()))
        with patch("events.orders.queue_task", return_value=True):
            code = orders.place_order(event, name="G", email="g@b.com").code
            self.run_parallel(lambda i: orders.confirm_order(code))
        self.assertEqual(Registration.objects.count(), 1)

    def test_event_limit_holds(self):
        owner = make_user()
        results = self.run_parallel(lambda i: services.create_event(owner, **event_data()))
        self.assertEqual(results, ["ok"] * 3 + ["refused"] * 3)
        self.assertEqual(EventQuota.objects.get().total_standard_created, 3)
