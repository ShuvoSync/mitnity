import re
from datetime import timedelta
from unittest.mock import patch
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from accounts.models import User
from verification.models import Verification
PASSWORD = "Passw0rd!"
NEW_PASSWORD = "Newpass1!"


@override_settings(CELERY_TASK_ALWAYS_EAGER=True)
class AuthFlowTests(TestCase):
    def setUp(self):
        cache.clear()
        from celery import current_app
        current_app.conf.task_always_eager = True
        self.addCleanup(setattr, current_app.conf, "task_always_eager", False)
        self.client = APIClient()

    def post(self, url, **data):
        return self.client.post(url, data, format="json")

    def last_code(self):
        return re.search(r"\b\d{6}\b", mail.outbox[-1].body).group()

    def wrong_code(self):
        return "000000" if self.last_code() != "000000" else "111111"

    def make_user(self, email="a@b.com", **extra):
        return User.objects.create_user(
            email=email, password=PASSWORD, is_verified=True, **extra
        )

    def login(self, email="a@b.com", password=PASSWORD):
        response = self.post("/api/v1/login/", email=email, password=password)
        if response.status_code == 200:
            self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        return response

    def register(self, **contact):
        return self.post("/api/v1/register/", password=PASSWORD, re_password=PASSWORD, **contact)
    # Registration and login

    def test_register_verify_login(self):
        response = self.register(email="A@B.com")
        self.assertEqual(response.status_code, 201)
        self.assertNotIn(self.last_code(), str(response.data))
        vid = response.data["verification"]["id"]
        response = self.post("/api/v1/auth/account-verify/", verification_id=vid, code=self.last_code())
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIn("access", response.data["token"])
        self.assertEqual(self.login().status_code, 200)
        self.assertEqual(self.client.get("/api/v1/user-details/").data["email"], "a@b.com")
        self.assertEqual(self.client.get("/api/v1/profile/").status_code, 200)

    def test_account_verify_with_id_in_body(self):
        vid = self.register(email="a@b.com").data["verification"]["id"]
        response = self.post("/api/v1/auth/account-verify/", verification_id=vid, code=self.last_code())
        self.assertEqual(response.status_code, 200)

    def test_register_with_phone_local_or_international(self):
        with patch("verification.services.send_verification_sms.delay") as sms:
            response = self.register(phone="01712345678")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["user"]["phone"], "+8801712345678")
        vid = response.data["verification"]["id"]
        self.assertEqual(self.post("/api/v1/auth/account-verify/", verification_id=vid, code=sms.call_args.kwargs["code"]).status_code, 200)
        for phone in ("+8801712345678", "01712345678"):
            self.assertEqual(self.post("/api/v1/login/", phone=phone, password=PASSWORD).status_code, 200)
        self.assertEqual(self.register(phone="+8801712345678").status_code, 400)

    def test_register_rejects_bad_input(self):
        self.make_user()
        self.assertEqual(self.register(email="A@b.com").status_code, 400)
        self.assertEqual(self.register().status_code, 400)
        self.assertEqual(self.register(phone="123").status_code, 400)
        self.assertEqual(self.post("/api/v1/register/", email="c@d.com", password="weak", re_password="weak").status_code, 400)

    def test_register_survives_queue_outage(self):
        with patch("verification.services.send_verification_email.delay", side_effect=OSError):
            response = self.register(email="a@b.com")
        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.data["code_sent"])

    def test_unverified_login_sends_new_code(self):
        self.register(email="a@b.com")
        response = self.login()
        self.assertEqual((response.status_code, response.data["code"]), (403, "unverified"))
        response = self.post("/api/v1/auth/account-verify/", verification_id=response.data['verification_id'], code=self.last_code())
        self.assertEqual(response.status_code, 200)

    def test_login_does_not_reveal_accounts(self):
        self.make_user()
        wrong = self.login(password="Wrong123!")
        missing = self.login(email="no@b.com")
        self.assertEqual((wrong.status_code, wrong.data), (missing.status_code, missing.data))
    # Codes

    def test_attempt_limit_blocks_even_correct_code(self):
        vid = self.register(email="a@b.com").data["verification"]["id"]
        for _ in range(5):
            self.assertEqual(self.post("/api/v1/auth/account-verify/", verification_id=vid, code=self.wrong_code()).status_code, 400)
        response = self.post("/api/v1/auth/account-verify/", verification_id=vid, code=self.last_code())
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.get().is_verified)

    def test_code_expires_and_works_once(self):
        vid = self.register(email="a@b.com").data["verification"]["id"]
        past = timezone.now() - timedelta(seconds=1)
        future = timezone.now() + timedelta(minutes=1)
        Verification.objects.update(expires_at=past)
        self.assertEqual(self.post("/api/v1/auth/account-verify/", verification_id=vid, code=self.last_code()).status_code, 400)
        Verification.objects.update(expires_at=future)
        self.assertEqual(self.post("/api/v1/auth/account-verify/", verification_id=vid, code=self.last_code()).status_code, 200)
        self.assertEqual(self.post("/api/v1/auth/account-verify/", verification_id=vid, code=self.last_code()).status_code, 400)

    def test_resend_cooldown_then_replaces_code(self):
        vid = self.register(email="a@b.com").data["verification"]["id"]
        url = "/api/v1/auth/account-verify/resend/"
        self.assertEqual(self.post(url, verification_id=vid).status_code, 429)
        Verification.objects.update(last_sent_at=timezone.now() - timedelta(minutes=2))
        old_hash = Verification.objects.get().code_hash
        self.assertEqual(self.post(url, verification_id=vid).status_code, 200)
        self.assertNotEqual(old_hash, Verification.objects.get().code_hash)
        self.assertEqual(self.post("/api/v1/auth/account-verify/", verification_id=vid, code=self.last_code()).status_code, 200)

    def test_hourly_limit(self):
        self.make_user()
        codes = [self.post("/api/v1/auth/reset-password/", email="a@b.com").status_code for _ in range(6)]
        self.assertEqual(codes, [200] * 5 + [429])
    # Passwords

    def test_password_reset(self):
        self.make_user()
        old_refresh = self.login().data["refresh"]
        self.client.credentials()
        vid = self.post("/api/v1/auth/reset-password/", email="a@b.com").data["verification_id"]
        # A code from one flow must not work in another
        self.assertEqual(self.post("/api/v1/auth/account-verify/", verification_id=vid, code=self.last_code()).status_code, 400)
        response = self.post("/api/v1/auth/reset-password/verify/", verification_id=vid, code=self.last_code())
        body = {"reset_token": response.data["reset_token"], "new_password": NEW_PASSWORD, "re_new_password": NEW_PASSWORD}
        self.assertEqual(self.post("/api/v1/auth/reset-password/confirm/", **{**body, "reset_token": "fake"}).status_code, 400)
        self.assertEqual(self.post("/api/v1/auth/reset-password/confirm/", **body).status_code, 200)
        self.assertEqual(self.post("/api/v1/auth/reset-password/confirm/", **body).status_code, 400)
        self.assertEqual(self.login().status_code, 401)
        self.assertEqual(self.post("/api/v1/token/refresh/", refresh=old_refresh).status_code, 401)
        self.assertEqual(self.login(password=NEW_PASSWORD).status_code, 200)

    def test_reset_hides_missing_accounts_and_separates_users(self):
        self.make_user()
        real = self.post("/api/v1/auth/reset-password/", email="a@b.com")
        fake = self.post("/api/v1/auth/reset-password/", email="no@b.com")
        self.assertEqual((real.status_code, real.data["message"]), (fake.status_code, fake.data["message"]))
        self.assertNotEqual(real.data["verification_id"], fake.data["verification_id"])
        self.assertEqual(len(mail.outbox), 1)

    def test_change_password(self):
        self.make_user()
        self.login()
        body = {"new_password": NEW_PASSWORD, "re_new_password": NEW_PASSWORD}
        bad = self.client.put("/api/v1/change-password/", {**body, "old_password": "nope"}, format="json")
        self.assertEqual(bad.status_code, 400)
        good = self.client.put("/api/v1/change-password/", {**body, "old_password": PASSWORD}, format="json")
        self.assertEqual(good.status_code, 200)
        self.assertEqual(self.login(password=NEW_PASSWORD).status_code, 200)
    # Account

    def test_email_changes_only_after_verification(self):
        user = self.make_user()
        self.login()
        self.client.patch("/api/v1/user-details/", {"email": "evil@x.com", "is_verified": False}, format="json")
        user.refresh_from_db()
        self.assertEqual(user.email, "a@b.com")
        vid = self.post("/api/v1/auth/email/change/", new_email="new@b.com").data["verification_id"]
        self.assertEqual(mail.outbox[-1].to, ["new@b.com"])
        body = {"verification_id": vid, "code": self.last_code()}
        self.assertEqual(APIClient().post("/api/v1/auth/email/change/verify/", body, format="json").status_code, 400)
        self.assertEqual(self.post("/api/v1/auth/email/change/verify/", **body).status_code, 200)
        user.refresh_from_db()
        self.assertEqual(user.email, "new@b.com")

    def test_logout_blocks_refresh_token(self):
        self.make_user()
        refresh = self.login().data["refresh"]
        self.assertEqual(self.post("/api/v1/logout/", refresh=refresh).status_code, 200)
        self.assertEqual(self.post("/api/v1/token/refresh/", refresh=refresh).status_code, 401)

    def test_quota_is_read_only(self):
        self.make_user()
        self.login()
        self.assertEqual(self.client.get("/api/v1/event-quota/").data["standard_event_limit"], 3)
        response = self.client.patch("/api/v1/event-quota/", {"standard_event_limit": 999}, format="json")
        self.assertEqual(response.status_code, 405)

    def test_notification_prefs_accept_only_known_switches(self):
        self.make_user()
        self.login()
        url = "/api/v1/profile/"
        sent = {"sms": {"urgent": False, "junk": "x" * 1000}, "other": 1}
        response = self.client.patch(url, {"notification_prefs": sent}, format="json")
        prefs = response.data["notification_prefs"]
        self.assertEqual(prefs["sms"], {"event_reminders": False, "urgent": False})
        self.assertEqual(set(prefs), {"email", "sms", "push"})
        bad = self.client.patch(url, {"notification_prefs": [1]}, format="json")
        self.assertEqual(bad.status_code, 400)

    def test_admin_login_needs_a_verified_account(self):
        user = User.objects.create_superuser(email="root@b.com", password=PASSWORD)
        body = {"username": "ROOT@b.com", "password": PASSWORD}
        self.assertEqual(self.client.post("/admin/login/", body).status_code, 302)
        user.is_verified = False
        user.save()
        self.assertEqual(APIClient().post("/admin/login/", body).status_code, 200)

    def test_delete_account(self):
        from events.models import Event
        from events.tests import event_data

        user = self.make_user()
        refresh = self.login().data["refresh"]
        self.client.patch("/api/v1/profile/", {"first_name": "Sara"}, format="json")
        self.post("/api/v1/events/", **event_data())
        self.assertEqual(self.post("/api/v1/account/delete/", password="Wrong123!").status_code, 400)
        Event.objects.update(status="published")
        response = self.post("/api/v1/account/delete/", password=PASSWORD)
        self.assertEqual((response.status_code, response.data["code"]), (409, "active_events"))
        past = timezone.now() - timedelta(days=1)
        Event.objects.update(starts_at=past - timedelta(hours=1), ends_at=past)
        self.assertEqual(self.post("/api/v1/account/delete/", password=PASSWORD).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/user-details/").status_code, 401)
        self.client.credentials()
        self.assertEqual(self.post("/api/v1/token/refresh/", refresh=refresh).status_code, 401)
        self.assertEqual(self.login().status_code, 401)
        user = User.objects.get()
        self.assertEqual((user.email, user.is_active, hasattr(user, "profile")), (None, False, False))
        self.assertEqual(Event.objects.get().owner_id, user.pk)
        self.assertEqual(self.register(email="a@b.com").status_code, 201)

    def test_admin_and_docs_pages_load(self):
        admin = User.objects.create_superuser(email="root@b.com", password=PASSWORD)
        phone_user = User.objects.create_user(phone="01712345678", password=PASSWORD)
        self.client.force_login(admin, backend="accounts.backends.EmailOrPhoneBackend")
        for url in ("", "add/", f"{admin.pk}/change/", f"{phone_user.pk}/change/"):
            self.assertEqual(self.client.get(f"/admin/accounts/user/{url}").status_code, 200, url)
        response = self.client.post("/admin/accounts/user/add/", {"email": "x@b.com", "phone": "", "usable_password": "true", "password1": "Zq9!longpass", "password2": "Zq9!longpass"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(APIClient().get("/api/schema/").status_code, 200)
