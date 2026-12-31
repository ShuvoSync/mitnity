import io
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
from events import services
from events.exceptions import EventFullError, EventLimitError
from events.models import Event, Registration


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
        current_app.conf.task_always_eager = True
        self.addCleanup(setattr, current_app.conf, "task_always_eager", False)
        self.owner = make_user()
        self.client = APIClient()
        self.client.force_authenticate(self.owner)
        self.guest = APIClient()

    def create(self, publish=True, **extra):
        response = self.client.post("/events/", event_data(**extra), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        event = Event.objects.get(id=response.data["id"])
        return services.publish(event) if publish else event

    def join(self, event, email="guest@b.com", name="Sara"):
        return self.guest.post(f"/e/{event.slug}/join/", {"name": name, "email": email}, format="json")

    def check_in(self, event, code):
        return self.client.post(f"/events/{event.id}/check-in/", {"ticket_code": code}, format="json")


class EventTests(EventBase):
    def test_full_flow(self):
        event = self.create(publish=False, venue="Dhaka's Hall")
        self.assertEqual(self.guest.get(f"/e/{event.slug}/").status_code, 404)
        self.assertEqual(self.client.post(f"/events/{event.id}/publish/").status_code, 200)
        self.assertEqual(self.guest.get(f"/e/{event.slug}/").data["title"], "Music Night")
        response = self.join(event)
        self.assertEqual(response.status_code, 202)
        code = Registration.objects.get().ticket_code
        self.assertNotIn(code, str(response.data))
        message = mail.outbox[0]
        self.assertIn(code, message.body)
        self.assertIn("Dhaka's Hall", message.body)
        self.assertEqual(message.attachments[0][0], "ticket.png")
        self.assertTrue(message.attachments[0][1].startswith(b"\x89PNG"))
        self.assertEqual(self.guest.get(f"/tickets/{code}/").data["name"], "Sara")
        guests = self.client.get(f"/events/{event.id}/guests/")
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
        url = f"/events/{event.id}/"
        self.assertEqual(other.get("/events/").data["count"], 0)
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
        self.assertEqual(self.guest.get("/events/").status_code, 401)
        unverified = APIClient()
        unverified.force_authenticate(make_user("new@b.com", is_verified=False))
        self.assertEqual(unverified.post("/events/", event_data(), format="json").status_code, 403)

    def test_ticket_only_works_at_its_own_event(self):
        first, second = self.create(), self.create()
        self.join(first)
        response = self.check_in(second, Registration.objects.get().ticket_code)
        self.assertEqual((response.status_code, response.data["code"]), (404, "invalid_ticket"))

    def test_event_limit_and_deleting_a_draft(self):
        drafts = [self.create(publish=False) for _ in range(3)]
        response = self.client.post("/events/", event_data(), format="json")
        self.assertEqual((response.status_code, response.data["code"]), (403, "event_limit"))
        self.assertEqual(self.client.delete(f"/events/{drafts[0].id}/").status_code, 204)
        event = self.create()
        self.assertEqual(self.client.delete(f"/events/{event.id}/").status_code, 409)

    def test_validation_and_protected_fields(self):
        start = timezone.now()
        for bad in (
            {"ends_at": start},
            {"starts_at": start - timedelta(days=1)},
            {"timezone": "Mars/Base"},
            {"capacity": 0},
            {"title": ""},
        ):
            response = self.client.post("/events/", event_data(**bad), format="json")
            self.assertEqual(response.status_code, 400, bad)
        event = self.create(publish=False, title="Line\nBreak", status="published")
        self.assertEqual((event.title, event.status), ("Line Break", "draft"))

    def test_capacity_and_joining_twice(self):
        event = self.create(capacity=1)
        first, repeat = self.join(event), self.join(event, email="GUEST@b.com")
        self.assertEqual((first.status_code, first.data), (repeat.status_code, repeat.data))
        self.assertEqual((Registration.objects.count(), len(mail.outbox)), (1, 1))
        full = self.join(event, email="late@b.com")
        self.assertEqual((full.status_code, full.data["code"]), (409, "event_full"))
        self.join(self.create(), email="x@b.com")

    def test_cannot_lower_capacity_below_guests(self):
        event = self.create()
        self.join(event, "a@b.com")
        self.join(event, "b@b.com")
        url = f"/events/{event.id}/"
        self.assertEqual(self.client.patch(url, {"capacity": 1}, format="json").status_code, 409)
        self.assertEqual(self.client.patch(url, {"capacity": 2}, format="json").status_code, 200)

    def test_guest_cancels_and_joins_again_with_new_ticket(self):
        event = self.create(capacity=1)
        self.join(event)
        old = Registration.objects.get().ticket_code
        self.assertEqual(self.guest.post(f"/tickets/{old}/cancel/").status_code, 200)
        self.assertEqual(self.check_in(event, old).status_code, 404)
        self.assertEqual(self.join(event).status_code, 202)
        new = Registration.objects.get().ticket_code
        self.assertNotEqual(old, new)
        self.assertIn(new, mail.outbox[-1].body)

    def test_cancelling_event_tells_guests_and_closes_it(self):
        event = self.create()
        self.join(event)
        self.assertEqual(self.client.post(f"/events/{event.id}/cancel/").status_code, 200)
        self.assertEqual(mail.outbox[-1].subject, "Cancelled: Music Night")
        self.assertEqual(self.join(event, "x@b.com").data["code"], "event_closed")
        self.assertEqual(self.check_in(event, Registration.objects.get().ticket_code).status_code, 409)

    def test_join_can_be_retried_when_email_queue_is_down(self):
        event = self.create()
        with patch("events.services.send_ticket_email.delay", side_effect=OSError):
            self.assertEqual(self.join(event).status_code, 503)
        self.assertEqual(self.join(event).status_code, 202)
        self.assertEqual(len(mail.outbox), 1)

    def test_join_is_rate_limited(self):
        event = self.create()
        codes = [self.join(event, f"g{i}@b.com").status_code for i in range(11)]
        self.assertEqual(codes, [202] * 10 + [429])

    def test_cover_image_is_checked(self):
        def upload(name, content):
            return self.client.post("/events/", event_data(cover_image=SimpleUploadedFile(name, content)), format="multipart")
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


class DoorTests(EventBase):
    def door(self, email="helper@b.com", **extra):
        client = APIClient()
        client.force_authenticate(make_user(email, **extra))
        return client

    def test_helper_can_check_in_but_not_manage(self):
        event = self.create()
        self.join(event)
        url = f"/events/{event.id}/"
        helper = self.door()
        self.assertEqual(helper.get(f"{url}guests/").status_code, 404)
        added = self.client.post(f"{url}helpers/", {"email": "Helper@B.com"}, format="json")
        self.assertEqual(added.status_code, 201, added.data)
        self.assertEqual(helper.get("/events/helping/").data["results"][0]["id"], str(event.id))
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
        self.assertEqual(self.door().get(f"/events/{second.id}/guests/").status_code, 404)
        User.objects.filter(email="helper@b.com").delete()
        client = self.door(is_verified=False)
        self.assertEqual(client.get(f"/events/{first.id}/guests/").status_code, 403)

    def test_check_in_needs_exactly_one_kind_of_id(self):
        event = self.create()
        for body in ({}, {"ticket_code": "x", "guest_id": str(event.id)}):
            response = self.client.post(f"/events/{event.id}/check-in/", body, format="json")
            self.assertEqual(response.status_code, 400)

    def test_guest_search_and_export(self):
        event = self.create()
        self.join(event, "sara@b.com", "Sara")
        self.join(event, "omar@b.com", "=HYPERLINK(1)")
        url = f"/events/{event.id}/guests/"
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
        services.send_reminders()
        self.assertEqual(len(mail.outbox), 1)
        start = timezone.now() + timedelta(hours=20)
        Event.objects.update(starts_at=start, ends_at=start + timedelta(hours=2))
        Registration.objects.update(ticket_sent_at=timezone.now() - timedelta(days=3))
        self.join(event, "late@b.com")
        services.send_reminders()
        services.send_reminders()
        self.assertEqual([m.subject for m in mail.outbox[2:]], ["Reminder: Music Night"])
        self.assertEqual(mail.outbox[-1].to, ["guest@b.com"])

    def test_guests_hear_about_important_changes_only(self):
        event = self.create(venue="Hall A")
        self.join(event)
        url = f"/events/{event.id}/"
        self.client.patch(url, {"description": "New", "venue": "Hall A"}, format="json")
        self.assertEqual(len(mail.outbox), 1)
        self.client.patch(url, {"venue": "Hall B"}, format="json")
        self.assertEqual(mail.outbox[-1].subject, "New details: Music Night")
        self.assertIn("Hall B", mail.outbox[-1].body)


class WaitlistTests(EventBase):
    def wait(self, event, email):
        return self.guest.post(f"/e/{event.slug}/waitlist/", {"name": "W", "email": email}, format="json")

    def status(self, email):
        return Registration.objects.get(email=email).status

    def test_next_in_line_gets_the_free_place(self):
        event = self.create(capacity=1)
        self.assertEqual(self.wait(event, "w1@b.com").data["code"], "event_not_full")
        self.join(event)
        for email in ("w1@b.com", "w2@b.com"):
            self.assertEqual(self.wait(event, email).status_code, 202)
        # Someone who has a ticket gets the same answer and keeps the ticket.
        self.assertEqual(self.wait(event, "guest@b.com").status_code, 202)
        self.assertEqual(self.status("guest@b.com"), "joined")
        code = Registration.objects.get(email="guest@b.com").ticket_code
        self.guest.post(f"/tickets/{code}/cancel/")
        self.assertEqual((self.status("w1@b.com"), self.status("w2@b.com")), ("joined", "waiting"))
        self.assertEqual((mail.outbox[-1].to, mail.outbox[-1].subject), (["w1@b.com"], "Your ticket: Music Night"))

    def test_more_capacity_helps_the_list_and_nobody_can_jump_it(self):
        event = self.create(capacity=1)
        self.join(event)
        self.wait(event, "w1@b.com")
        Event.objects.update(capacity=2)
        self.assertEqual(self.join(event, "new@b.com").data["code"], "event_full")
        self.client.patch(f"/events/{event.id}/", {"capacity": 3}, format="json")
        self.assertEqual(self.status("w1@b.com"), "joined")
        self.assertEqual(self.join(event, "new@b.com").status_code, 202)

    def test_waiting_guest_cannot_check_in_and_can_leave(self):
        event = self.create(capacity=1)
        self.join(event)
        self.wait(event, "w1@b.com")
        code = Registration.objects.get(email="w1@b.com").ticket_code
        self.assertIn(code, mail.outbox[-1].body)
        self.assertEqual(self.check_in(event, code).status_code, 404)
        self.assertEqual(self.guest.post(f"/tickets/{code}/cancel/").status_code, 200)
        self.assertEqual(self.status("w1@b.com"), "cancelled")

    def test_ticket_is_sent_later_when_the_queue_was_down(self):
        event = self.create(capacity=1)
        self.join(event)
        self.wait(event, "w1@b.com")
        with patch("events.services.queue_task", return_value=False):
            services.cancel_registration(Registration.objects.get(email="guest@b.com").ticket_code)
        sent = len(mail.outbox)
        services.update_places()
        services.update_places()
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
        with patch("events.services.queue_task", return_value=True):
            results = self.run_parallel(lambda i: services.join(event, name="G", email=f"g{i}@b.com"))
        self.assertEqual(results, ["ok"] + ["refused"] * 5)

    def test_event_limit_holds(self):
        owner = make_user()
        results = self.run_parallel(lambda i: services.create_event(owner, **event_data()))
        self.assertEqual(results, ["ok"] * 3 + ["refused"] * 3)
        self.assertEqual(EventQuota.objects.get().total_standard_created, 3)
