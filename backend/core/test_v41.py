"""V4.1 tests: AI general/KB modes, profile edit/avatar/email change."""
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from ai_assistant.models import AiChatHistory
from knowledgebase.models import KnowledgeArticle
from users.models import User

# 1x1 transparent PNG
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c63000100000500010d0a2db40000000049454e44ae426082")


def make_user(email, role="user", name="Test"):
    u = User(email=email, username=email.split("@")[0], name=name, role=role)
    u.set_password("Test12345!")
    u.save()
    return u


@override_settings(OLLAMA_HOST="http://127.0.0.1:9",
                   EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class V41AiModeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = make_user("ai41@test.local", name="Client")
        self.client.force_authenticate(user=self.user)
        KnowledgeArticle.objects.create(
            title="WiFi is slow — what to check first",
            body="Restart your router and check connected devices.",
            tags="wifi network")

    def test_general_question_answered_from_general_knowledge(self):
        seen = {}

        def fake_generate(prompt):
            seen["prompt"] = prompt
            return ("Short answer\nCloud computing is renting computing over "
                    "the internet.\n\nKey points\n1. On demand.\n\n"
                    "Example\nStoring files online.")

        with patch("ai_assistant.views.ollama_generate", side_effect=fake_generate):
            res = self.client.post("/api/ai/chat/",
                                   {"message": "what is cloud computing"},
                                   format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["mode"], "general")
        self.assertEqual(res.data["source"], "ollama-phi3-general")
        self.assertEqual(res.data["articles"], [])
        self.assertIn("general knowledge", seen["prompt"])
        self.assertNotIn("ONLY the knowledge-base", seen["prompt"])
        entry = AiChatHistory.objects.get(pk=res.data["history_id"])
        self.assertEqual(entry.mode, "general")

    def test_kb_question_stays_grounded_with_sources(self):
        seen = {}

        def fake_generate(prompt):
            seen["prompt"] = prompt
            return "Likely cause\nRouter.\n\nChecks to try\n1. Restart it.\n\nWhen to open a ticket\nIf it persists."

        with patch("ai_assistant.views.ollama_generate", side_effect=fake_generate):
            res = self.client.post(
                "/api/ai/chat/",
                {"message": "My WiFi is slow, what should I check first?"},
                format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["mode"], "kb")
        self.assertEqual(res.data["source"], "ollama-phi3")
        self.assertTrue(res.data["articles"])
        self.assertIn("ONLY the knowledge-base", seen["prompt"])

    def test_forced_general_mode_skips_kb(self):
        with patch("ai_assistant.views.ollama_generate",
                   return_value="Short answer\nX.\n\nKey points\n1. Y.\n\nExample\nZ."):
            res = self.client.post(
                "/api/ai/chat/",
                {"message": "My WiFi is slow", "mode": "general"},
                format="json")
        self.assertEqual(res.data["mode"], "general")
        self.assertEqual(res.data["articles"], [])

    def test_offline_general_question_is_honest(self):
        # Ollama pointed at a dead port by override_settings: no invention.
        res = self.client.post("/api/ai/chat/",
                               {"message": "what is cloud computing"},
                               format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["source"], "fallback-offline")
        self.assertIn("AI offline", res.data["answer"])
        self.assertEqual(res.data["articles"], [])


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class V41ProfileTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = make_user("prof@test.local", name="Client")
        self.other = make_user("other@test.local", name="Other")
        self.client.force_authenticate(user=self.user)

    def test_profile_update_fields(self):
        res = self.client.patch("/api/auth/me", {
            "name": "New Name", "phone": "+92 300 0000000",
            "company": "Acme", "address": "Bahawalpur",
            "bio": "IT manager"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["company"], "Acme")
        self.assertEqual(res.data["bio"], "IT manager")
        self.assertEqual(res.data["role"], "user")

    def test_avatar_upload_and_remove(self):
        upload = SimpleUploadedFile("me.png", PNG, content_type="image/png")
        res = self.client.patch("/api/auth/me", {"avatar": upload},
                                format="multipart")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["avatar_url"].startswith("data:image/png;base64,"))
        res = self.client.patch("/api/auth/me", {"avatar_remove": "true"},
                                format="multipart")
        self.assertEqual(res.status_code, 200)
        self.assertIsNone(res.data["avatar_url"])

    def test_avatar_invalid_type_rejected(self):
        upload = SimpleUploadedFile("evil.exe", b"MZ123",
                                    content_type="application/octet-stream")
        res = self.client.patch("/api/auth/me", {"avatar": upload},
                                format="multipart")
        self.assertEqual(res.status_code, 400)

    def test_email_change_needs_current_password(self):
        res = self.client.patch("/api/auth/me",
                                {"email": "new@test.local"}, format="json")
        self.assertEqual(res.status_code, 400)
        res = self.client.patch("/api/auth/me", {
            "email": "new@test.local", "current_password": "Wrong123!"},
            format="json")
        self.assertEqual(res.status_code, 400)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "prof@test.local")

    def test_email_change_unique_and_success(self):
        res = self.client.patch("/api/auth/me", {
            "email": "other@test.local", "current_password": "Test12345!"},
            format="json")
        self.assertEqual(res.status_code, 400)
        res = self.client.patch("/api/auth/me", {
            "email": "new@test.local", "current_password": "Test12345!"},
            format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["email"], "new@test.local")
