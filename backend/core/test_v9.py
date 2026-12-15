"""V9 tests: advanced analytics range, smart ticket, permissions, exports."""
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from payments.models import Payment
from services.models import Service
from tickets.models import Ticket
from users.models import User


def make_user(email, role="user", name="Test"):
    user = User(email=email, username=email.split("@")[0], name=name, role=role)
    user.set_password("Test12345!")
    user.save()
    return user


@override_settings(OLLAMA_HOST="http://127.0.0.1:9")
class V9Tests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = make_user("v9admin@test.local", "admin", "Admin")
        self.tech = make_user("v9tech@test.local", "technician", "Tech One")
        self.user = make_user("v9user@test.local", "user", "Customer")
        self.service = Service.objects.create(
            title="Network Support", description="Net", price="1.00", category="Network")
        self.ticket = Ticket.objects.create(
            user=self.user, service=self.service, title="WiFi network down",
            description="Office wifi router offline, urgent", priority="high")
        Payment.objects.create(user=self.user, service=self.service, amount="1.00",
                               method="nayapay_manual", status="completed")

    def test_analytics_range_and_advanced_fields(self):
        self.client.force_authenticate(self.admin)
        for days in ("7", "30", "90", "all"):
            res = self.client.get(f"/api/dashboard/analytics?days={days}")
            self.assertEqual(res.status_code, 200)
            self.assertIn("sla_compliance_percent", res.data)
            self.assertIn("ai_usage", res.data)
            self.assertIn("tickets_daily", res.data)
            self.assertEqual(float(res.data["revenue_total"]), 1.0)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get("/api/dashboard/analytics").status_code, 403)

    def test_smart_ticket_suggestions(self):
        self.client.force_authenticate(self.user)
        res = self.client.get(f"/api/tickets/{self.ticket.id}/smart/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["suggested_category"], "Network")
        self.assertEqual(res.data["summary_source"], "keyword")
        self.assertEqual(res.data["suggested_assignee"]["name"], "Tech One")
        self.assertIn(res.data["sla_risk"], ("low", "medium", "high", "overdue"))

    def test_permissions_matrix_admin_only(self):
        self.client.force_authenticate(self.admin)
        res = self.client.get("/api/dashboard/permissions")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(any(r["admin"] and not r["user"] for r in res.data["matrix"]))
        self.client.force_authenticate(self.tech)
        self.assertEqual(self.client.get("/api/dashboard/permissions").status_code, 403)

    def test_export_center(self):
        self.client.force_authenticate(self.admin)
        for kind in ("tickets", "payments", "users", "audit", "analytics"):
            res = self.client.get(f"/api/dashboard/exports/{kind}.csv")
            self.assertEqual(res.status_code, 200, kind)
            self.assertIn("text/csv", res["Content-Type"])
        self.assertEqual(
            self.client.get("/api/dashboard/exports/nope.csv").status_code, 404)
        self.client.force_authenticate(self.user)
        self.assertEqual(
            self.client.get("/api/dashboard/exports/users.csv").status_code, 403)
