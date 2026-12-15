"""V7 tests: saved services, public health, notification unread filter."""
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from notifications.models import Notification
from services.models import SavedService, Service
from users.models import User


def make_user(email, role="user"):
    user = User(email=email, username=email.split("@")[0], name="Test", role=role)
    user.set_password("Test12345!")
    user.save()
    return user


@override_settings(OLLAMA_HOST="http://127.0.0.1:9")
class V7Tests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = make_user("v7user@test.local")
        self.other = make_user("v7other@test.local")
        self.service = Service.objects.create(
            title="Cloud Setup", description="Cloud", price="1.00", category="Cloud")

    def test_saved_service_toggle_and_list(self):
        self.client.force_authenticate(self.user)
        res = self.client.post(f"/api/services/{self.service.id}/save/")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["is_saved"])
        res = self.client.get("/api/services/saved/")
        rows = res.data.get("results", res.data)
        self.assertEqual([r["id"] for r in rows], [self.service.id])
        self.assertTrue(rows[0]["is_saved"])
        # Other user sees nothing saved.
        self.client.force_authenticate(self.other)
        res = self.client.get("/api/services/saved/")
        self.assertEqual(res.data.get("results", res.data), [])
        # Toggle off.
        self.client.force_authenticate(self.user)
        res = self.client.post(f"/api/services/{self.service.id}/save/")
        self.assertFalse(res.data["is_saved"])
        self.assertEqual(SavedService.objects.count(), 0)

    def test_saved_requires_login(self):
        res = self.client.post(f"/api/services/{self.service.id}/save/")
        self.assertIn(res.status_code, (401, 403))
        res = self.client.get("/api/services/saved/")
        self.assertIn(res.status_code, (401, 403))

    def test_health_public(self):
        res = self.client.get("/api/health/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["api"], "operational")
        self.assertEqual(res.data["database"]["status"], "operational")
        self.assertIn("support_hours", res.data)

    def test_notifications_unread_filter(self):
        Notification.objects.create(user=self.user, message="Read one", is_read=True)
        Notification.objects.create(user=self.user, message="Unread one", is_read=False)
        self.client.force_authenticate(self.user)
        res = self.client.get("/api/notifications/?unread=true")
        rows = res.data.get("results", res.data)
        self.assertEqual([r["message"] for r in rows], ["Unread one"])
