"""V4 tests: email notifications, semantic search, AI streaming, WebSocket."""
import json
from unittest.mock import patch

from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.core import mail
from django.test import TestCase, TransactionTestCase, override_settings
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from chat.models import ChatRoom
from config.asgi import application
from knowledgebase.models import KnowledgeArticle
from notifications.utils import notify
from services.models import Service
from users.models import User


def make_user(email, role="user", name="Test"):
    u = User(email=email, username=email.split("@")[0], name=name, role=role)
    u.set_password("Test12345!"); u.save(); return u


@override_settings(OLLAMA_HOST="http://127.0.0.1:9",
                   EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class V4Tests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = make_user("u4@test.local", name="Client")
        self.service = Service.objects.create(title="Support", description="d",
                                              price="10.00", category="Support")
        KnowledgeArticle.objects.create(
            title="WiFi is slow", body="Restart router", tags="wifi",
            embedding=[1.0, 0.0, 0.0])
        KnowledgeArticle.objects.create(
            title="Phishing safety", body="Do not click links", tags="security",
            embedding=[0.0, 1.0, 0.0])

    def test_email_notification_and_toggle(self):
        notify(self.user, "Ticket #1 status changed to resolved.", "ticket")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("resolved", mail.outbox[0].body)
        self.user.email_notifications = False; self.user.save()
        notify(self.user, "Another update.", "ticket")
        self.assertEqual(len(mail.outbox), 1)  # toggle respected

    def test_semantic_search_ranking(self):
        from ai_assistant.views import search_kb_scored
        with patch("ai_assistant.views.ollama_embed", return_value=[0.9, 0.1, 0.0]):
            scored, method = search_kb_scored("wireless internet slow")
        self.assertEqual(method, "semantic")
        self.assertEqual(scored[0][0].title, "WiFi is slow")
        self.assertGreater(scored[0][1], 50)

    def test_ai_stream_fallback(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.post("/api/ai/chat/stream/",
                               {"message": "My wifi is slow"}, format="json")
        self.assertEqual(res.status_code, 200)
        body = b"".join(res.streaming_content).decode()
        self.assertIn('"type": "token"', body)
        self.assertIn('"type": "done"', body)
        self.assertIn("fallback-kb", body)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class V4WebSocketTests(TransactionTestCase):
    def test_websocket_message_typing_read(self):
        user = make_user("ws@test.local", name="Client")
        tech = make_user("wstech@test.local", "technician", "Tech")
        room = ChatRoom.objects.create(user=user, title="General Support")
        t_user = str(RefreshToken.for_user(user).access_token)
        t_tech = str(RefreshToken.for_user(tech).access_token)

        async def run():
            c1 = WebsocketCommunicator(application, f"/ws/chat/{room.id}/?token={t_user}")
            ok, _ = await c1.connect(); assert ok
            c2 = WebsocketCommunicator(application, f"/ws/chat/{room.id}/?token={t_tech}")
            ok, _ = await c2.connect(); assert ok
            # exact connect events: presence + read for each side
            for c in (c1, c1, c1, c1, c2, c2):
                await c.receive_json_from(timeout=2)
            await c1.send_json_to({"type": "typing"})
            ev = await c2.receive_json_from(timeout=2)
            assert ev["type"] == "typing", ev
            await c1.send_json_to({"type": "message", "text": "Hello technician"})
            got = []
            for _ in range(3):
                ev = await c2.receive_json_from(timeout=2)
                got.append(ev)
                if ev["type"] == "message" and "Hello" in ev["message"]["message"]:
                    break
            assert any(e["type"] == "message" for e in got), got
            await c2.send_json_to({"type": "read"})
            ev = await c1.receive_json_from(timeout=2)
            while ev["type"] not in ("read",):
                ev = await c1.receive_json_from(timeout=2)
            assert ev["user_id"] == tech.id
            await c1.disconnect(); await c2.disconnect()
        async_to_sync(run)()
