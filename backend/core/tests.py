"""Automated tests (v3): auth/password, ticket permissions/rating/notes,
proposals, AI fallback/history/feedback, chat ack/unread, appointments,
payments invoice, admin guards, KB CRUD, CSV exports, throttling config.

Run: python manage.py test
Uses the configured database's test copy (PostgreSQL in normal setup).
Ollama is pointed at a dead port so AI tests exercise the honest fallback.
"""
from datetime import date, timedelta

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.test import APIClient

from appointments.models import Appointment
from chat.models import ChatMessage, ChatRoom
from knowledgebase.models import KnowledgeArticle
from payments.models import Payment
from services.models import Proposal, Service, ServiceRequest
from tickets.models import Ticket
from users.models import User


def make_user(email, role="user", name="Test User"):
    user = User(email=email, username=email.split("@")[0], name=name, role=role)
    user.set_password("Test12345!")
    user.save()
    return user


@override_settings(OLLAMA_HOST="http://127.0.0.1:9", EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class V3Tests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = make_user("admin@test.local", "admin", "Admin")
        self.tech = make_user("tech@test.local", "technician", "Tech")
        self.user = make_user("user@test.local", "user", "Client")
        self.other = make_user("other@test.local", "user", "Other")
        self.service = Service.objects.create(
            title="Managed IT Support", description="Support", price="149.00",
            category="Support")
        KnowledgeArticle.objects.create(
            title="WiFi is slow — what to check first",
            body="Restart your router, move closer to the access point, and "
                 "check how many devices are connected.",
            category="Network", tags="wifi,network")

    def auth(self, user):
        self.client.force_authenticate(user=user)

    # --- auth / password -------------------------------------------------
    def test_login_and_profile_phone(self):
        res = self.client.post("/api/auth/login",
                               {"email": "user@test.local", "password": "Test12345!"},
                               format="json")
        self.assertEqual(res.status_code, 200)
        self.auth(self.user)
        res = self.client.patch("/api/auth/me", {"phone": "+92 300 1234567"},
                                format="json")
        self.assertEqual(res.data["phone"], "+92 300 1234567")

    def test_change_password(self):
        self.auth(self.user)
        bad = self.client.post("/api/auth/change-password",
                               {"current_password": "wrong",
                                "new_password": "NewPass123!"}, format="json")
        self.assertEqual(bad.status_code, 400)
        ok = self.client.post("/api/auth/change-password",
                              {"current_password": "Test12345!",
                               "new_password": "NewPass123!"}, format="json")
        self.assertEqual(ok.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPass123!"))

    def test_forgot_reset_password_no_enumeration(self):
        res = self.client.post("/api/auth/forgot-password",
                               {"email": "nobody@test.local"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)
        res = self.client.post("/api/auth/forgot-password",
                               {"email": "user@test.local"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/reset-password?uid=", mail.outbox[0].body)
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        res = self.client.post("/api/auth/reset-password",
                               {"uid": uid, "token": token,
                                "new_password": "ResetPass123!"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("ResetPass123!"))
        # Token cannot be reused after password change.
        res = self.client.post("/api/auth/reset-password",
                               {"uid": uid, "token": token,
                                "new_password": "ResetPass456!"}, format="json")
        self.assertEqual(res.status_code, 400)

    # --- tickets ----------------------------------------------------------
    def test_ticket_permissions_rating_internal_notes(self):
        ticket = Ticket.objects.create(
            user=self.user, title="Wi-Fi down", description="No wifi",
            status="resolved", assigned_to=self.tech)
        self.auth(self.other)
        self.assertEqual(self.client.get(f"/api/tickets/{ticket.pk}/").status_code, 404)
        self.auth(self.tech)
        note = self.client.post(f"/api/tickets/{ticket.pk}/internal-notes/",
                                {"body": "Secret staff note"}, format="json")
        self.assertEqual(note.status_code, 201)
        staff_view = self.client.get(f"/api/tickets/{ticket.pk}/")
        self.assertEqual(len(staff_view.data["internal_notes"]), 1)
        self.auth(self.user)
        owner_view = self.client.get(f"/api/tickets/{ticket.pk}/")
        self.assertEqual(owner_view.data["internal_notes"], [])
        forbidden = self.client.get(f"/api/tickets/{ticket.pk}/internal-notes/")
        self.assertEqual(forbidden.status_code, 403)
        rated = self.client.post(f"/api/tickets/{ticket.pk}/rate/",
                                 {"score": 5, "comment": "Great"}, format="json")
        self.assertEqual(rated.status_code, 201)
        self.assertEqual(rated.data["score"], 5)

    def test_rating_requires_resolved(self):
        ticket = Ticket.objects.create(user=self.user, title="Open one",
                                       description="x", status="open")
        self.auth(self.user)
        res = self.client.post(f"/api/tickets/{ticket.pk}/rate/",
                               {"score": 4}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_ticket_csv_export_staff_only(self):
        Ticket.objects.create(user=self.user, title="Export me", description="x")
        self.auth(self.user)
        self.assertEqual(self.client.get("/api/tickets/export-csv/").status_code, 403)
        self.auth(self.admin)
        res = self.client.get("/api/tickets/export-csv/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Export me", res.content)

    # --- proposals ---------------------------------------------------------
    def test_proposal_accept_rejects_others(self):
        req = ServiceRequest.objects.create(
            user=self.user, service=self.service, description="Need help")
        p1 = Proposal.objects.create(service_request=req, technician=self.tech,
                                     price="100.00", estimated_days=2)
        tech2 = make_user("tech2@test.local", "technician", "Tech Two")
        p2 = Proposal.objects.create(service_request=req, technician=tech2,
                                     price="120.00", estimated_days=3)
        self.auth(self.user)
        res = self.client.post(f"/api/proposals/{p1.pk}/accept/")
        self.assertEqual(res.status_code, 200)
        p2.refresh_from_db(); req.refresh_from_db()
        self.assertEqual(p2.status, "rejected")
        self.assertEqual(req.status, "in_progress")

    # --- AI ----------------------------------------------------------------
    def test_ai_fallback_history_feedback(self):
        self.auth(self.user)
        res = self.client.post("/api/ai/chat/",
                               {"message": "My Wi-Fi is slow, what should I check first?"},
                               format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["source"], "fallback-kb")
        self.assertIn("Likely cause", res.data["answer"])
        self.assertNotIn("phishing", " ".join(res.data["articles"]).lower())
        history_id = res.data["history_id"]
        fb = self.client.post(f"/api/ai/history/{history_id}/feedback/",
                              {"feedback": "helpful"}, format="json")
        self.assertEqual(fb.data["feedback"], "helpful")
        hist = self.client.get("/api/ai/history/")
        self.assertEqual(hist.data[0]["feedback"], "helpful")

    # --- chat ---------------------------------------------------------------
    def test_chat_ack_and_unread(self):
        self.auth(self.user)
        room = self.client.post("/api/chat/rooms/general/", {}, format="json")
        self.assertEqual(room.status_code, 200)
        room_id = room.data["id"]
        system = [m for m in room.data["messages"] if m["is_system"]]
        self.assertEqual(len(system), 1)
        self.assertEqual(system[0]["sender_name"], "System")
        self.client.post(f"/api/chat/rooms/{room_id}/send/",
                         {"message": "Hello, Wi-Fi help please"}, format="json")
        # No duplicate ack while waiting for staff.
        self.assertEqual(ChatMessage.objects.filter(room_id=room_id,
                                                    is_system=True).count(), 1)
        self.auth(self.tech)
        rooms = self.client.get("/api/chat/rooms/")
        row = [r for r in rooms.data["results"] if r["id"] == room_id][0]
        self.assertGreaterEqual(row["unread_count"], 1)
        self.assertEqual(row["customer_name"], "Client")
        self.assertIn("Wi-Fi help", row["last_message"])
        self.client.get(f"/api/chat/rooms/{room_id}/")
        rooms = self.client.get("/api/chat/rooms/")
        row = [r for r in rooms.data["results"] if r["id"] == room_id][0]
        self.assertEqual(row["unread_count"], 0)

    # --- appointments / payments -------------------------------------------
    def test_appointment_reschedule_double_book(self):
        day = date.today() + timedelta(days=3)
        mine = Appointment.objects.create(
            user=self.user, consultant="Bilal Ahmed", date=day,
            time_slot="10:00", status="confirmed")
        Appointment.objects.create(
            user=self.other, consultant="Bilal Ahmed", date=day,
            time_slot="11:00", status="confirmed")
        self.auth(self.user)
        clash = self.client.post(f"/api/appointments/{mine.pk}/reschedule/",
                                 {"date": str(day), "time_slot": "11:00"},
                                 format="json")
        self.assertEqual(clash.status_code, 400)
        ok = self.client.post(f"/api/appointments/{mine.pk}/reschedule/",
                              {"date": str(day), "time_slot": "13:00"},
                              format="json")
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.data["time_slot"], "13:00")
        cancelled = self.client.post(f"/api/appointments/{mine.pk}/cancel/")
        self.assertEqual(cancelled.data["status"], "cancelled")

    def test_payment_filter_and_invoice(self):
        # Historical card-method record stays readable/invoiceable in v5.
        pay = Payment.objects.create(user=self.user, service=self.service,
                                     amount="149.00", status="completed",
                                     method="demo_card")
        Payment.objects.create(user=self.user, service=self.service,
                               amount="99.00", status="pending")
        self.auth(self.user)
        rows = self.client.get("/api/payments/?status=completed")
        self.assertEqual(len(rows.data["results"]), 1)
        inv = self.client.get(f"/api/payments/{pay.pk}/invoice/")
        self.assertEqual(inv.status_code, 200)
        self.assertTrue(inv.data["demo"])
        self.assertEqual(inv.data["reference"], pay.reference)
        self.auth(self.other)
        self.assertEqual(self.client.get(f"/api/payments/{pay.pk}/invoice/").status_code, 404)

    def test_manual_nayapay_payment_verification(self):
        self.auth(self.user)
        info = self.client.get("/api/payments/nayapay-info/")
        self.assertEqual(info.status_code, 200)
        self.assertTrue(info.data["account_number"])
        # v5: demo/card checkout removed — only manual NayaPay is accepted.
        demo = self.client.post("/api/payments/", {
            "amount": "1.00", "method": "demo_card"}, format="json")
        self.assertEqual(demo.status_code, 400)
        res = self.client.post("/api/payments/", {
            "service": self.service.pk, "amount": "149.00",
            "method": "nayapay_manual", "transaction_id": "NP-TXN-001",
            "proof": SimpleUploadedFile("proof.png", b"fake-png", content_type="image/png")},
            format="multipart")
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(res.data["status"], "pending_verification")
        pay_id = res.data["id"]
        dup = self.client.post("/api/payments/", {
            "amount": "149.00", "method": "nayapay_manual",
            "transaction_id": "NP-TXN-001"}, format="json")
        self.assertEqual(dup.status_code, 400)
        bad = self.client.post("/api/payments/", {
            "amount": "149.00", "method": "nayapay_manual",
            "transaction_id": "NP-TXN-002",
            "proof": SimpleUploadedFile("proof.exe", b"x", content_type="application/octet-stream")},
            format="multipart")
        self.assertEqual(bad.status_code, 400)
        # Non-admin cannot verify; other customer cannot see it.
        self.assertEqual(self.client.post(f"/api/payments/{pay_id}/verify/",
                         {"decision": "approve"}, format="json").status_code, 403)
        self.auth(self.other)
        self.assertEqual(self.client.get(f"/api/payments/{pay_id}/invoice/").status_code, 404)
        # Admin approves.
        self.auth(self.admin)
        ok = self.client.post(f"/api/payments/{pay_id}/verify/",
                              {"decision": "approve", "admin_note": "Received"},
                              format="json")
        self.assertEqual(ok.data["status"], "completed")
        self.assertEqual(ok.data["verified_by"], self.admin.pk)
        inv = self.client.get(f"/api/payments/{pay_id}/invoice/")
        self.assertEqual(inv.data["transaction_id"], "NP-TXN-001")
        self.assertFalse(inv.data["demo"])
        # Second payment rejected by admin.
        self.auth(self.user)
        res2 = self.client.post("/api/payments/", {
            "amount": "50.00", "method": "nayapay_manual",
            "transaction_id": "NP-TXN-003"}, format="json")
        self.auth(self.admin)
        rej = self.client.post(f"/api/payments/{res2.data['id']}/verify/",
                               {"decision": "reject", "admin_note": "Not received"},
                               format="json")
        self.assertEqual(rej.data["status"], "rejected")

    # --- admin ---------------------------------------------------------------
    def test_admin_user_guards_and_search(self):
        self.auth(self.admin)
        rows = self.client.get("/api/auth/users/?search=Client")
        self.assertEqual(len(rows.data["results"]), 1)
        self_deactivate = self.client.patch(
            f"/api/auth/users/{self.admin.pk}/", {"is_active": False}, format="json")
        self.assertEqual(self_deactivate.status_code, 400)
        demote = self.client.patch(f"/api/auth/users/{self.admin.pk}/",
                                   {"role": "user"}, format="json")
        self.assertEqual(demote.status_code, 400)
        ok = self.client.patch(f"/api/auth/users/{self.other.pk}/",
                               {"is_active": False}, format="json")
        self.assertEqual(ok.status_code, 200)
        self.assertFalse(ok.data["is_active"])

    def test_kb_crud_admin_only(self):
        self.auth(self.user)
        denied = self.client.post("/api/knowledge/",
                                  {"title": "Nope", "body": "x"}, format="json")
        self.assertEqual(denied.status_code, 403)
        self.auth(self.admin)
        created = self.client.post(
            "/api/knowledge/",
            {"title": "VPN setup guide", "body": "Install the VPN client.",
             "category": "Network", "tags": "vpn"}, format="json")
        self.assertEqual(created.status_code, 201)
        article_id = created.data["id"]
        edited = self.client.patch(f"/api/knowledge/{article_id}/",
                                   {"title": "VPN setup guide v2"}, format="json")
        self.assertEqual(edited.data["title"], "VPN setup guide v2")
        self.assertEqual(self.client.delete(f"/api/knowledge/{article_id}/").status_code, 204)

    def test_audit_analytics_csv(self):
        Ticket.objects.create(user=self.user, title="Audit me", description="x")
        self.auth(self.admin)
        audit = self.client.get("/api/audit/?action=ticket")
        self.assertEqual(audit.status_code, 200)
        csv_res = self.client.get("/api/audit/export.csv")
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn(b"created_at,actor,action", csv_res.content)
        analytics = self.client.get("/api/dashboard/analytics/export.csv")
        self.assertEqual(analytics.status_code, 200)
        self.assertIn(b"tickets_by_status", analytics.content)

    def test_throttling_config_present(self):
        rates = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]
        self.assertIn("login", rates)
        self.assertIn("ai", rates)
        self.assertIn("password_reset", rates)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                   GOOGLE_CLIENT_ID="")
class V19AuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_email_code_flow_creates_user_and_is_one_time(self):
        res = self.client.post("/api/auth/email-code/request",
                               {"email": "new@gmail.com"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        import re as _re
        code = _re.search(r"\b(\d{6})\b", mail.outbox[0].body).group(1)
        bad = self.client.post("/api/auth/email-code/verify",
                               {"email": "new@gmail.com", "code": "000000"
                                if code != "000000" else "111111"}, format="json")
        self.assertEqual(bad.status_code, 400)
        ok = self.client.post("/api/auth/email-code/verify",
                              {"email": "new@gmail.com", "code": code}, format="json")
        self.assertEqual(ok.status_code, 200)
        self.assertIn("access", ok.data["tokens"])
        self.assertEqual(ok.data["user"]["email"], "new@gmail.com")
        again = self.client.post("/api/auth/email-code/verify",
                                 {"email": "new@gmail.com", "code": code}, format="json")
        self.assertEqual(again.status_code, 400)

    def test_token_refresh_issues_new_access(self):
        # v54 audit: refresh token was stored but no endpoint existed,
        # so users were logged out when the 8h access token expired.
        from django.contrib.auth import get_user_model
        get_user_model().objects.create_user(
            username="refreshuser", email="refresh@nextstep.tech",
            password="Refresh123!", name="Refresh User")
        login = self.client.post("/api/auth/login",
                                 {"email": "refresh@nextstep.tech",
                                  "password": "Refresh123!"}, format="json")
        self.assertEqual(login.status_code, 200)
        res = self.client.post("/api/auth/refresh",
                               {"refresh": login.data["tokens"]["refresh"]},
                               format="json")
        self.assertEqual(res.status_code, 200)
        self.assertIn("access", res.data)
        bad = self.client.post("/api/auth/refresh",
                               {"refresh": "not-a-token"}, format="json")
        self.assertEqual(bad.status_code, 401)

    def test_google_not_configured(self):
        res = self.client.post("/api/auth/google",
                               {"credential": "x"}, format="json")
        self.assertEqual(res.status_code, 503)

    @override_settings(GOOGLE_CLIENT_ID="test-client-id")
    def test_google_invalid_credential(self):
        from unittest.mock import patch
        with patch("users.views.urllib.request.urlopen",
                   side_effect=Exception("bad")):
            res = self.client.post("/api/auth/google",
                                   {"credential": "bad"}, format="json")
        self.assertEqual(res.status_code, 400)


@override_settings(BREVO_API_KEY="test-key",
                   BREVO_SENDER_EMAIL="sender@gmail.com")
class V20BrevoEmailTests(TestCase):
    def test_email_code_sends_via_brevo_https(self):
        import json as _json
        from unittest.mock import MagicMock, patch
        client = APIClient()
        resp = MagicMock()
        resp.read.return_value = b'{"messageId":"x"}'
        ctx = MagicMock()
        ctx.__enter__.return_value = resp
        with patch("core.emailing.urllib.request.urlopen",
                   return_value=ctx) as mock_open:
            res = client.post("/api/auth/email-code/request",
                              {"email": "code@gmail.com"}, format="json")
        self.assertEqual(res.status_code, 200)
        req = mock_open.call_args[0][0]
        self.assertEqual(req.full_url, "https://api.brevo.com/v3/smtp/email")
        self.assertEqual(req.headers.get("Api-key"), "test-key")
        payload = _json.loads(req.data.decode())
        self.assertEqual(payload["sender"]["email"], "sender@gmail.com")
        self.assertEqual(payload["to"], [{"email": "code@gmail.com"}])
        self.assertRegex(payload["textContent"], r"\b\d{6}\b")

    def test_brevo_failure_returns_503(self):
        from unittest.mock import patch
        client = APIClient()
        with patch("core.emailing.urllib.request.urlopen",
                   side_effect=Exception("down")):
            res = client.post("/api/auth/email-code/request",
                              {"email": "code2@gmail.com"}, format="json")
        self.assertEqual(res.status_code, 503)
