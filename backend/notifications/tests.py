from django.contrib.auth import get_user_model
from django.test import TestCase

from .utils import derive_link, notify


class NotificationLinkTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="n@test.com", email="n@test.com", name="N", password="Pass12345!")

    def test_explicit_link_preserved(self):
        n = notify(self.user, "X liked your post.", "network", email=False,
                   link="/community?post=7")
        self.assertEqual(n.link, "/community?post=7")
        n = notify(self.user, "X commented on your post: hi", "network",
                   email=False, link="/community?post=7&comments=1")
        self.assertEqual(n.link, "/community?post=7&comments=1")

    def test_derived_links_never_dead_end(self):
        cases = [
            ("Ticket #12 'WiFi' created.", "ticket", "/tickets/12"),
            ("SLA overdue: Ticket #3 passed.", "ticket", "/tickets/3"),
            ("Appointment confirmed.", "appointment", "/appointments"),
            ("Payment PAY1 refunded.", "payment", "/payments"),
            ("X sent you a connection request.", "network", "/network"),
            ("X endorsed your skill: Django.", "network", "/network"),
            ("X applied for 'Intern'.", "job", "/jobs"),
            ("X sent you a message: hi", "chat", "/chat"),
            ("New proposal on your request.", "marketplace", "/marketplace"),
            ("Something happened.", "general", "/dashboard"),
        ]
        for message, type_, expected in cases:
            self.assertEqual(derive_link(message, type_), expected, message)
            n = notify(self.user, message, type_, email=False)
            self.assertEqual(n.link, expected, message)
