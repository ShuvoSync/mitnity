from unittest.mock import patch
from celery import current_app
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient
from core.urls import feature_urls


class FeatureSwitchTests(SimpleTestCase):
    def test_switch_controls_urls(self):
        with override_settings(FEATURES={"events": False, "payments": False}):
            self.assertEqual(feature_urls(), [])
        with override_settings(FEATURES={"events": True, "payments": False}):
            self.assertEqual(len(feature_urls()), 1)


class QueueTests(SimpleTestCase):
    def test_celery_can_reach_redis(self):
        """If this fails, no email, SMS or refund is sent. Many other tests fail
        too then, so look here first."""
        with current_app.connection_for_write() as queue:
            queue.ensure_connection(max_retries=1, timeout=5)
            self.assertTrue(queue.connected)


class HealthTests(TestCase):
    def test_health(self):
        self.assertEqual(self.client.get("/health/").status_code, 200)
        with patch("core.health.connection.cursor", side_effect=OSError("secret info")):
            response = self.client.get("/health/")
        self.assertEqual((response.status_code, response.json()), (503, {"status": "error"}))


class ErrorTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_crash_is_traceable_but_hides_details(self):
        client = APIClient(raise_request_exception=False)
        with patch("events.views.PublicEventView.get_object", side_effect=RuntimeError("secret info")):
            with self.assertLogs("events.views", "ERROR") as logs:
                response = client.get("/api/v1/e/anything/")
        body = response.json()
        self.assertEqual(response.status_code, 500)
        self.assertEqual(body["request_id"], response["X-Request-ID"])
        self.assertNotIn("secret info", response.content.decode())
        self.assertIn("secret info", logs.output[0])

    def test_login_is_rate_limited_and_header_cannot_bypass_it(self):
        client = APIClient()
        codes = [
            client.post(
                "/api/v1/login/",
                {"email": "a@b.com", "password": "x"},
                format="json",
                HTTP_X_FORWARDED_FOR=f"1.1.1.{i}",
            ).status_code
            for i in range(11)
        ]
        self.assertEqual(codes, [401] * 10 + [429])
